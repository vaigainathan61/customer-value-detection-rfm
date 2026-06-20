from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3, os, json, uuid
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import plotly.graph_objects as go
import plotly.express as px
from plotly.utils import PlotlyJSONEncoder
import warnings
warnings.filterwarnings('ignore')

app = Flask(__name__)
app.secret_key = 'rfm_secret_key_2024'
app.jinja_env.filters['fromjson'] = json.loads
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100 MB

# Auto-create uploads folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ── DB ────────────────────────────────────────────────────────────────────────
def get_db():
    db = sqlite3.connect('rfm_users.db')
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with get_db() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            company TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        db.execute('''CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            filename TEXT,
            rows INTEGER,
            cols INTEGER,
            segments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )''')
        db.commit()

init_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ── RFM ANALYSIS ──────────────────────────────────────────────────────────────
def clean_and_analyze(df):
    result = {"steps": [], "warnings": [], "original_rows": len(df), "original_cols": len(df.columns)}

    # Step 1: Clean
    before = len(df)
    df = df.dropna(how='all')
    df = df.drop_duplicates()
    result["steps"].append(f"Removed {before - len(df)} duplicate/empty rows")

    # Step 2: Detect columns
    col_map = {}
    for col in df.columns:
        cl = col.lower().strip()
        if any(k in cl for k in ['customer', 'client', 'user', 'id', 'cust']):
            col_map['customer_id'] = col
        elif any(k in cl for k in ['date', 'time', 'order_date', 'purchase']):
            col_map['date'] = col
        elif any(k in cl for k in ['amount', 'revenue', 'sales', 'price', 'total', 'value', 'spend']):
            col_map['amount'] = col
        elif any(k in cl for k in ['order', 'invoice', 'transaction', 'txn']):
            col_map['order_id'] = col

    # Fallback: use numeric columns
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    date_cols = []
    for col in df.columns:
        try:
            pd.to_datetime(df[col].dropna().head(5))
            date_cols.append(col)
        except:
            pass

    if 'customer_id' not in col_map:
        # Use first text column or index
        obj_cols = df.select_dtypes(include=['object']).columns.tolist()
        if obj_cols:
            col_map['customer_id'] = obj_cols[0]
        else:
            df['CustomerID'] = df.index.astype(str)
            col_map['customer_id'] = 'CustomerID'

    if 'date' not in col_map and date_cols:
        col_map['date'] = date_cols[0]

    if 'amount' not in col_map and num_cols:
        col_map['amount'] = num_cols[-1]

    result["col_map"] = col_map
    result["steps"].append(f"Auto-detected columns: {col_map}")

    # Step 3: Prepare RFM
    cid = col_map.get('customer_id')
    amt = col_map.get('amount')
    dt  = col_map.get('date')

    if not cid or not amt:
        # Generate synthetic RFM from available numeric data
        result["warnings"].append("Could not detect standard RFM columns — generating from numeric data")
        numeric = df.select_dtypes(include=[np.number])
        if numeric.empty:
            raise ValueError("No numeric columns found in dataset")
        df['_cid'] = df.index.astype(str)
        df['_amt'] = numeric.iloc[:, -1].fillna(0)
        df['_date'] = pd.date_range(end=datetime.today(), periods=len(df), freq='D')
        cid, amt, dt = '_cid', '_amt', '_date'

    df[amt] = pd.to_numeric(df[amt], errors='coerce').fillna(0)
    df = df[df[amt] > 0]

    if dt and dt in df.columns:
        df[dt] = pd.to_datetime(df[dt], errors='coerce')
        df = df.dropna(subset=[dt])
        snapshot = df[dt].max() + timedelta(days=1)
        rfm = df.groupby(cid).agg(
            Recency=(dt, lambda x: (snapshot - x.max()).days),
            Frequency=(cid, 'count'),
            Monetary=(amt, 'sum')
        ).reset_index()
    else:
        # No date column — use row number as proxy for recency
        df['_row'] = range(len(df))
        rfm = df.groupby(cid).agg(
            Recency=('_row', lambda x: len(df) - x.max()),
            Frequency=(cid, 'count'),
            Monetary=(amt, 'sum')
        ).reset_index()

    rfm.columns = ['CustomerID', 'Recency', 'Frequency', 'Monetary']
    rfm = rfm[rfm['Monetary'] > 0]
    result["steps"].append(f"Built RFM table with {len(rfm)} unique customers")

    # Step 4: Score RFM (1-5)
    def score_col(col, ascending=True):
        try:
            labels = [1,2,3,4,5] if ascending else [5,4,3,2,1]
            return pd.qcut(col, q=5, labels=labels, duplicates='drop')
        except:
            return pd.cut(col, bins=5, labels=[1,2,3,4,5] if ascending else [5,4,3,2,1])

    rfm['R_Score'] = score_col(rfm['Recency'], ascending=False)
    rfm['F_Score'] = score_col(rfm['Frequency'], ascending=True)
    rfm['M_Score'] = score_col(rfm['Monetary'], ascending=True)
    rfm[['R_Score','F_Score','M_Score']] = rfm[['R_Score','F_Score','M_Score']].apply(pd.to_numeric, errors='coerce').fillna(3)

    rfm['RFM_Score'] = rfm['R_Score'] + rfm['F_Score'] + rfm['M_Score']

    # Step 5: KMeans clustering
    scaler = StandardScaler()
    X = scaler.fit_transform(rfm[['Recency','Frequency','Monetary']])
    k = min(5, len(rfm))
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    rfm['Cluster'] = km.fit_predict(X)

    # Step 6: Segment labels
    def label_segment(row):
        score = row['RFM_Score']
        if score >= 13: return 'Champions'
        elif score >= 11: return 'Loyal Customers'
        elif score >= 9:  return 'Potential Loyalists'
        elif score >= 7:  return 'At Risk'
        elif score >= 5:  return 'Need Attention'
        else:             return 'Lost Customers'

    rfm['Segment'] = rfm.apply(label_segment, axis=1)

    # Step 7: PCA for 2D
    if len(rfm) >= 2:
        pca = PCA(n_components=2)
        coords = pca.fit_transform(X)
        rfm['PCA1'] = coords[:,0]
        rfm['PCA2'] = coords[:,1]
    else:
        rfm['PCA1'] = 0; rfm['PCA2'] = 0

    result["rfm"] = rfm
    result["cleaned_rows"] = len(df)
    return result

def build_charts(rfm):
    charts = {}
    COLORS = {
        'Champions':          '#00f5a0',
        'Loyal Customers':    '#00d4ff',
        'Potential Loyalists':'#7b61ff',
        'At Risk':            '#ffbe00',
        'Need Attention':     '#ff6b6b',
        'Lost Customers':     '#ff4757'
    }

    seg_counts = rfm['Segment'].value_counts().reset_index()
    seg_counts.columns = ['Segment','Count']

    # 1. Donut
    fig1 = go.Figure(go.Pie(
        labels=seg_counts['Segment'], values=seg_counts['Count'],
        hole=0.55, marker_colors=[COLORS.get(s,'#aaa') for s in seg_counts['Segment']],
        textinfo='label+percent', textfont_size=13
    ))
    fig1.update_layout(title='Customer Segments Distribution', paper_bgcolor='rgba(0,0,0,0)',
                       plot_bgcolor='rgba(0,0,0,0)', font_color='#fff', showlegend=False)
    charts['donut'] = json.dumps(fig1, cls=PlotlyJSONEncoder)

    # 2. Bar - avg monetary per segment
    seg_val = rfm.groupby('Segment')['Monetary'].mean().reset_index()
    fig2 = px.bar(seg_val, x='Segment', y='Monetary',
                  color='Segment', color_discrete_map=COLORS,
                  title='Avg Revenue per Segment')
    fig2.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                       font_color='#fff', showlegend=False)
    charts['bar_revenue'] = json.dumps(fig2, cls=PlotlyJSONEncoder)

    # 3. Scatter - R vs M
    fig3 = px.scatter(rfm, x='Recency', y='Monetary', color='Segment',
                      color_discrete_map=COLORS, size='Frequency',
                      title='Recency vs Monetary Value', hover_data=['CustomerID'])
    fig3.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color='#fff')
    charts['scatter'] = json.dumps(fig3, cls=PlotlyJSONEncoder)

    # 4. Heatmap RFM scores
    fig4 = go.Figure(go.Heatmap(
        z=[rfm['R_Score'].tolist(), rfm['F_Score'].tolist(), rfm['M_Score'].tolist()],
        y=['Recency Score','Frequency Score','Monetary Score'],
        colorscale='Viridis', showscale=True
    ))
    fig4.update_layout(title='RFM Score Heatmap', paper_bgcolor='rgba(0,0,0,0)',
                       plot_bgcolor='rgba(0,0,0,0)', font_color='#fff')
    charts['heatmap'] = json.dumps(fig4, cls=PlotlyJSONEncoder)

    # 5. PCA cluster scatter
    fig5 = px.scatter(rfm, x='PCA1', y='PCA2', color='Segment',
                      color_discrete_map=COLORS, title='Customer Clusters (PCA)',
                      hover_data=['CustomerID','RFM_Score'])
    fig5.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color='#fff')
    charts['pca'] = json.dumps(fig5, cls=PlotlyJSONEncoder)

    # 6. Frequency histogram
    fig6 = px.histogram(rfm, x='Frequency', color='Segment', color_discrete_map=COLORS,
                        title='Purchase Frequency Distribution', nbins=20)
    fig6.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color='#fff')
    charts['hist_freq'] = json.dumps(fig6, cls=PlotlyJSONEncoder)

    # 7. Treemap
    fig7 = px.treemap(seg_counts, path=['Segment'], values='Count',
                      color='Segment', color_discrete_map=COLORS,
                      title='Segment Treemap')
    fig7.update_layout(paper_bgcolor='rgba(0,0,0,0)', font_color='#fff')
    charts['treemap'] = json.dumps(fig7, cls=PlotlyJSONEncoder)

    # 8. Box plot Monetary
    fig8 = px.box(rfm, x='Segment', y='Monetary', color='Segment',
                  color_discrete_map=COLORS, title='Monetary Distribution by Segment')
    fig8.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                       font_color='#fff', showlegend=False)
    charts['box'] = json.dumps(fig8, cls=PlotlyJSONEncoder)

    return charts

# ── ROUTES ───────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name    = request.form['name']
        email   = request.form['email']
        pw      = request.form['password']
        company = request.form.get('company','')
        hashed  = generate_password_hash(pw)
        try:
            with get_db() as db:
                db.execute('INSERT INTO users(name,email,password,company) VALUES(?,?,?,?)',
                           (name, email, hashed, company))
                db.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already registered.', 'error')
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        pw    = request.form['password']
        with get_db() as db:
            user = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        if user and check_password_hash(user['password'], pw):
            session['user_id']   = user['id']
            session['user_name'] = user['name']
            session['user_email']= user['email']
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    with get_db() as db:
        analyses = db.execute('SELECT * FROM analyses WHERE user_id=? ORDER BY created_at DESC LIMIT 10',
                              (session['user_id'],)).fetchall()
    return render_template('dashboard.html', analyses=analyses)

@app.route('/upload', methods=['GET','POST'])
def upload():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected.', 'error')
            return redirect(request.url)
        f = request.files['file']
        if f.filename == '':
            flash('No file selected.', 'error')
            return redirect(request.url)
        if f and allowed_file(f.filename):
            fname = secure_filename(f.filename)
            uid   = str(uuid.uuid4())[:8]
            save_name = f"{uid}_{fname}"
            path = os.path.join(app.config['UPLOAD_FOLDER'], save_name)
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            f.save(path)
            session['current_file'] = save_name
            session['original_name'] = fname
            return redirect(url_for('analyze'))
        flash('Invalid file type. Use CSV or Excel.', 'error')
    return render_template('upload.html')

@app.route('/analyze')
def analyze():
    if 'user_id' not in session or 'current_file' not in session:
        return redirect(url_for('upload'))
    path = os.path.join(app.config['UPLOAD_FOLDER'], session['current_file'])
    try:
        if path.endswith('.csv'):
            df = pd.read_csv(path, encoding='latin1')
        else:
            df = pd.read_excel(path)
        result = clean_and_analyze(df)
        rfm    = result['rfm']
        charts = build_charts(rfm)
        seg_summary = rfm.groupby('Segment').agg(
            Count=('CustomerID','count'),
            Avg_Recency=('Recency','mean'),
            Avg_Frequency=('Frequency','mean'),
            Avg_Monetary=('Monetary','mean'),
            Total_Revenue=('Monetary','sum')
        ).reset_index().round(2).to_dict('records')

        top_customers = rfm.nlargest(10,'Monetary')[['CustomerID','Recency','Frequency','Monetary','Segment','RFM_Score']].round(2).to_dict('records')

        seg_counts = rfm['Segment'].value_counts().to_dict()
        with get_db() as db:
            db.execute('INSERT INTO analyses(user_id,filename,rows,cols,segments) VALUES(?,?,?,?,?)',
                (session['user_id'], session['original_name'],
                 result['cleaned_rows'], len(df.columns),
                 json.dumps(seg_counts)))
            db.commit()

        return render_template('results.html',
            charts=charts, seg_summary=seg_summary,
            top_customers=top_customers,
            stats={
                'total_customers': len(rfm),
                'total_revenue': round(rfm['Monetary'].sum(), 2),
                'avg_frequency': round(rfm['Frequency'].mean(), 2),
                'avg_recency': round(rfm['Recency'].mean(), 2),
                'filename': session['original_name'],
                'original_rows': result['original_rows'],
                'cleaned_rows': result['cleaned_rows'],
                'steps': result['steps'],
                'warnings': result.get('warnings', [])
            },
            rfm_table=rfm[['CustomerID','Recency','Frequency','Monetary','R_Score','F_Score','M_Score','RFM_Score','Segment']].head(50).round(2).to_dict('records')
        )
    except Exception as e:
        flash(f'Analysis error: {str(e)}', 'error')
        return redirect(url_for('upload'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
