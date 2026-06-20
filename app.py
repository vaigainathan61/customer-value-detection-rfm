# from flask import Flask, render_template, request, redirect
# from flask_login import LoginManager, login_user, login_required, logout_user, current_user
# from werkzeug.security import generate_password_hash, check_password_hash
# from flask import Flask, render_template, request, redirect, session
# from data_utils import detect_columns, clean_data

# import json
# import pandas as pd
# import os

# from models import db, User
# from data_utils import clean_data

# from ml_engine import rfm
# from flask import send_file
# import os
# from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
# from reportlab.lib.styles import getSampleStyleSheet
# from reportlab.lib import colors
# from reportlab.platypus.tables import TableStyle

# app = Flask(__name__)
# app.secret_key = "secret_key"

# app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
# app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# db.init_app(app)

# login_manager = LoginManager()
# login_manager.init_app(app)
# login_manager.login_view = "/"

# @login_manager.user_loader
# def load_user(user_id):
#     return db.session.get(User, int(user_id))


# # ---------------- LOGIN ----------------
# @app.route("/", methods=["GET", "POST"])
# def login():
#     if request.method == "POST":
#         user = User.query.filter_by(email=request.form["email"]).first()
#         if user and check_password_hash(user.password, request.form["password"]):
#             login_user(user)
#             return redirect("/upload")
#     return render_template("login.html")

# # ---------------- REGISTER ----------------
# @app.route("/register", methods=["GET", "POST"])
# def register():
#     if request.method == "POST":
#         role = "admin" if User.query.count() == 0 else "user"
#         user = User(
#             name=request.form["name"],
#             email=request.form["email"],
#             phone=request.form["phone"],
#             password=generate_password_hash(request.form["password"]),
#             role=role
#         )
#         db.session.add(user)
#         db.session.commit()
#         return redirect("/")
#     return render_template("register.html")

# # ---------------- LOGOUT ----------------
# @app.route("/logout")
# @login_required
# def logout():
#     logout_user()
#     return redirect("/")


# @app.route("/upload", methods=["GET", "POST"])
# @login_required
# def upload():
#     if request.method == "POST":
#         try:
#             file = request.files.get("file")

#             if not file or file.filename == "":
#                 return "Please upload a CSV file."

#             os.makedirs("uploads", exist_ok=True)
#             path = os.path.join("uploads", file.filename)
#             file.save(path)

#             df = pd.read_csv(path, encoding="ISO-8859-1")

#             cols = detect_columns(df)
#             df = clean_data(df, cols)

#             summary = rfm(
#                 df,
#                 cols["customer"],
#                 cols["date"],
#                 "Revenue"
#             )

#             summary.to_csv("uploads/latest_summary.csv", index=False)

#             return redirect("/predict")

#         except Exception as e:
#             print("ERROR:", e)
#             return f"Error processing file: {str(e)}"

#     return render_template("upload.html")

# @app.route("/predict")
# @login_required
# def predict():

#     summary = pd.read_csv("uploads/latest_summary.csv")

#     segment_counts = summary["Customer Type"].value_counts().to_dict()
#     revenue_by_segment = summary.groupby("Customer Type")["Monetary"].sum().to_dict()

#     total_customers = len(summary)
#     total_revenue = round(summary["Monetary"].sum(), 2)
#     avg_revenue = round(summary["Monetary"].mean(), 2)

#     return render_template(
#         "predict.html",
#         segment_counts=segment_counts,
#         revenue_by_segment=revenue_by_segment,
#         total_customers=total_customers,
#         total_revenue=total_revenue,
#         avg_revenue=avg_revenue
#     )

# @app.route("/dashboard")
# @login_required
# def dashboard():

#     if "summary" not in session:
#         return redirect("/upload")

#     summary = pd.read_json(session["summary"])

#     segment_counts = summary["Customer Type"].value_counts().to_dict()

#     return render_template(
#         "dashboard.html",
#         segment_counts=segment_counts
#     )
# @app.route("/segment/<segment_name>")
# @login_required
# def segment_view(segment_name):

#     summary = pd.read_csv("uploads/latest_summary.csv")

#     filtered = summary[summary["Customer Type"] == segment_name]

#     segment_counts = filtered["Customer Type"].value_counts().to_dict()
#     revenue_by_segment = filtered.groupby("Customer Type")["Monetary"].sum().to_dict()

#     return render_template(
#         "segment.html",
#         segment_name=segment_name,
#         data=filtered.to_dict("records"),
#         segment_counts=segment_counts,
#         revenue_by_segment=revenue_by_segment
#     )




# @app.route("/download/<segment_name>")
# @login_required
# def download_segment(segment_name):

#     summary = pd.read_csv("uploads/latest_summary.csv")

#     filtered = summary[summary["Customer Type"] == segment_name]

#     if filtered.empty:
#         return "No data found for this segment."

#     file_path = f"uploads/{segment_name}_report.pdf"

#     # Create PDF
#     doc = SimpleDocTemplate(file_path)
#     elements = []

#     styles = getSampleStyleSheet()
#     elements.append(Paragraph(f"{segment_name} Customers Report", styles["Heading1"]))
#     elements.append(Spacer(1, 12))

#     data = [filtered.columns.tolist()] + filtered.values.tolist()
#     table = Table(data)

#     table.setStyle(TableStyle([
#         ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
#         ('GRID', (0, 0), (-1, -1), 1, colors.black)
#     ]))

#     elements.append(table)
#     doc.build(elements)

#     # 🔥 Return file to browser
#     return send_file(
#         file_path,
#         as_attachment=True
#     )


# # ---------------- PDF EXPORT ----------------
# @app.route("/export_pdf")
# @login_required
# def export_pdf():
#     summary = pd.read_csv("uploads/latest_summary.csv")

#     file_path = "uploads/report.pdf"
#     doc = SimpleDocTemplate(file_path)
#     elements = []

#     styles = getSampleStyleSheet()
#     elements.append(Paragraph("Customer Segmentation Report", styles["Heading1"]))
#     elements.append(Spacer(1, 12))

#     data = [summary.columns.tolist()] + summary.values.tolist()
#     table = Table(data)

#     table.setStyle(TableStyle([
#         ('BACKGROUND', (0,0), (-1,0), colors.grey),
#         ('GRID', (0,0), (-1,-1), 1, colors.black)
#     ]))

#     elements.append(table)
#     doc.build(elements)

#     return redirect("/upload")

# if __name__ == "__main__":
#     with app.app_context():
#         db.create_all()
#     app.run(debug=True)

# from flask import Flask, render_template, request, redirect, session, send_file
# from flask_login import LoginManager, login_user, login_required, logout_user, current_user
# from werkzeug.security import generate_password_hash, check_password_hash
# from flask_mail import Mail, Message
# import pandas as pd
# import os

# from models import db, User
# from data_utils import detect_columns, clean_data
# from ml_engine import rfm

# from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
# from reportlab.lib.styles import getSampleStyleSheet
# from reportlab.lib import colors
# from reportlab.platypus.tables import TableStyle


# app = Flask(__name__)
# app.secret_key = "secret_key"

# # ---------------- DATABASE ----------------
# app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
# app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# # ---------------- MAIL CONFIG ----------------
# app.config['MAIL_SERVER'] = 'smtp.gmail.com'
# app.config['MAIL_PORT'] = 587
# app.config['MAIL_USE_TLS'] = True
# app.config['MAIL_USERNAME'] = 'vaigaimohit@gmail.com'   # 🔥 change
# app.config['MAIL_PASSWORD'] = 'arjo vbyp wzxa oelz'      # 🔥 Gmail App Password
# app.config['MAIL_DEFAULT_SENDER'] = 'vaigaimohit@gmail.com'

# mail = Mail(app)

# db.init_app(app)

# login_manager = LoginManager()
# login_manager.init_app(app)
# login_manager.login_view = "/"

# @login_manager.user_loader
# def load_user(user_id):
#     return db.session.get(User, int(user_id))


# # ---------------- EMAIL FUNCTION ----------------
# def send_report_email(to_email, subject, body, attachment_path=None):
#     msg = Message(subject, recipients=[to_email])
#     msg.body = body

#     if attachment_path and os.path.exists(attachment_path):
#         with app.open_resource(attachment_path) as fp:
#             msg.attach(
#                 filename=os.path.basename(attachment_path),
#                 content_type="application/pdf",
#                 data=fp.read()
#             )

#     mail.send(msg)


# # ---------------- LOGIN ----------------
# @app.route("/", methods=["GET", "POST"])
# def login():
#     if request.method == "POST":
#         user = User.query.filter_by(email=request.form["email"]).first()
#         if user and check_password_hash(user.password, request.form["password"]):
#             login_user(user)
#             return redirect("/upload")
#     return render_template("login.html")


# # ---------------- REGISTER ----------------
# @app.route("/register", methods=["GET", "POST"])
# def register():
#     if request.method == "POST":
#         role = "admin" if User.query.count() == 0 else "user"
#         user = User(
#             name=request.form["name"],
#             email=request.form["email"],
#             phone=request.form["phone"],
#             password=generate_password_hash(request.form["password"]),
#             role=role
#         )
#         db.session.add(user)
#         db.session.commit()
#         return redirect("/")
#     return render_template("register.html")


# # ---------------- LOGOUT ----------------
# @app.route("/logout")
# @login_required
# def logout():
#     logout_user()
#     return redirect("/")


# # ---------------- UPLOAD ----------------
# @app.route("/upload", methods=["GET", "POST"])
# @login_required
# def upload():
#     if request.method == "POST":
#         try:
#             file = request.files.get("file")

#             if not file or file.filename == "":
#                 return "Please upload a CSV file."

#             os.makedirs("uploads", exist_ok=True)
#             path = os.path.join("uploads", file.filename)
#             file.save(path)

#             df = pd.read_csv(path, encoding="ISO-8859-1")

#             cols = detect_columns(df)
#             df = clean_data(df, cols)

#             summary = rfm(
#                 df,
#                 cols["customer"],
#                 cols["date"],
#                 "Revenue"
#             )

#             summary_path = "uploads/latest_summary.csv"
#             summary.to_csv(summary_path, index=False)

#             return redirect("/predict")

#         except Exception as e:
#             return f"Error processing file: {str(e)}"

#     return render_template("upload.html")


# # ---------------- PREDICT ----------------
# @app.route("/predict")
# @login_required
# def predict():

#     summary = pd.read_csv("uploads/latest_summary.csv")

#     segment_counts = summary["Customer Type"].value_counts().to_dict()
#     revenue_by_segment = summary.groupby("Customer Type")["Monetary"].sum().to_dict()

#     total_customers = len(summary)
#     total_revenue = round(summary["Monetary"].sum(), 2)
#     avg_revenue = round(summary["Monetary"].mean(), 2)

#     # 🔥 Generate PDF automatically
#     file_path = "uploads/report.pdf"
#     doc = SimpleDocTemplate(file_path)
#     elements = []

#     styles = getSampleStyleSheet()
#     elements.append(Paragraph("Customer Segmentation Report", styles["Heading1"]))
#     elements.append(Spacer(1, 12))

#     data = [summary.columns.tolist()] + summary.values.tolist()
#     table = Table(data)

#     table.setStyle(TableStyle([
#         ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
#         ('GRID', (0, 0), (-1, -1), 1, colors.black)
#     ]))

#     elements.append(table)
#     doc.build(elements)

#     # 🔥 SEND EMAIL AFTER REPORT GENERATED
#     send_report_email(
#         to_email=current_user.email,
#         subject="Your Customer Segmentation Report",
#         body="Hi,\n\nYour segmentation analysis is ready. Please find the attached report.\n\nThank you!",
#         attachment_path=file_path
#     )

#     return render_template(
#         "predict.html",
#         segment_counts=segment_counts,
#         revenue_by_segment=revenue_by_segment,
#         total_customers=total_customers,
#         total_revenue=total_revenue,
#         avg_revenue=avg_revenue
#     )
# # ---------------- DASHBOARD ----------------
# @app.route("/dashboard")
# @login_required
# def dashboard():

#     summary = pd.read_csv("uploads/latest_summary.csv")
#     segment_counts = summary["Customer Type"].value_counts().to_dict()

#     return render_template(
#         "dashboard.html",
#         segment_counts=segment_counts
#     )


# # ---------------- SEGMENT VIEW ----------------
# @app.route("/segment/<segment_name>")
# @login_required
# def segment_view(segment_name):

#     summary = pd.read_csv("uploads/latest_summary.csv")
#     filtered = summary[summary["Customer Type"] == segment_name]

#     if filtered.empty:
#         return "No data found for this segment."

#     segment_counts = filtered["Customer Type"].value_counts().to_dict()
#     revenue_by_segment = filtered.groupby("Customer Type")["Monetary"].sum().to_dict()

#     return render_template(
#         "segment.html",
#         segment_name=segment_name,
#         data=filtered.to_dict("records"),
#         segment_counts=segment_counts,
#         revenue_by_segment=revenue_by_segment
#     )


# # ---------------- DOWNLOAD SEGMENT ----------------
# @app.route("/download/<segment_name>")
# @login_required
# def download_segment(segment_name):

#     summary = pd.read_csv("uploads/latest_summary.csv")
#     filtered = summary[summary["Customer Type"] == segment_name]

#     if filtered.empty:
#         return "No data found for this segment."

#     file_path = f"uploads/{segment_name}_report.pdf"

#     doc = SimpleDocTemplate(file_path)
#     elements = []

#     styles = getSampleStyleSheet()
#     elements.append(Paragraph(f"{segment_name} Customers Report", styles["Heading1"]))
#     elements.append(Spacer(1, 12))

#     data = [filtered.columns.tolist()] + filtered.values.tolist()
#     table = Table(data)

#     table.setStyle(TableStyle([
#         ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
#         ('GRID', (0, 0), (-1, -1), 1, colors.black)
#     ]))

#     elements.append(table)
#     doc.build(elements)

#     return send_file(file_path, as_attachment=True)


# if __name__ == "__main__":
#     with app.app_context():
#         db.create_all()
#     app.run(debug=True)


# from flask import Flask, render_template, request, redirect, session, send_file
# from flask_login import LoginManager, login_user, login_required, logout_user, current_user
# from werkzeug.security import generate_password_hash, check_password_hash
# from flask_mail import Mail, Message
# import pandas as pd
# import os

# from models import db, User
# from data_utils import detect_columns, clean_data
# from ml_engine import rfm

# from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
# from reportlab.lib.styles import getSampleStyleSheet
# from reportlab.lib import colors
# from reportlab.platypus.tables import TableStyle


# app = Flask(__name__)
# app.secret_key = "secret_key"

# # ---------------- DATABASE ----------------
# app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
# app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# # ---------------- MAIL CONFIG ----------------
# app.config['MAIL_SERVER'] = 'smtp.gmail.com'
# app.config['MAIL_PORT'] = 587
# app.config['MAIL_USE_TLS'] = True
# app.config['MAIL_USERNAME'] = 'vaigaimohit@gmail.com'   # 🔥 change
# app.config['MAIL_PASSWORD'] = 'arjo vbyp wzxa oelz'      # 🔥 Gmail App Password
# app.config['MAIL_DEFAULT_SENDER'] = 'vaigaimohit@gmail.com'

# mail = Mail(app)

# db.init_app(app)

# login_manager = LoginManager()
# login_manager.init_app(app)
# login_manager.login_view = "/"

# @login_manager.user_loader
# def load_user(user_id):
#     return db.session.get(User, int(user_id))


# # ---------------- EMAIL FUNCTION ----------------
# def send_report_email(to_email, subject, body, attachment_path=None):
#     msg = Message(subject, recipients=[to_email])
#     msg.body = body

#     if attachment_path and os.path.exists(attachment_path):
#         with app.open_resource(attachment_path) as fp:
#             msg.attach(
#                 filename=os.path.basename(attachment_path),
#                 content_type="application/pdf",
#                 data=fp.read()
#             )

#     mail.send(msg)


# # ---------------- LOGIN ----------------
# @app.route("/", methods=["GET", "POST"])
# def login():
#     if request.method == "POST":
#         user = User.query.filter_by(email=request.form["email"]).first()
#         if user and check_password_hash(user.password, request.form["password"]):
#             login_user(user)
#             return redirect("/upload")
#     return render_template("login.html")


# # ---------------- REGISTER ----------------
# @app.route("/register", methods=["GET", "POST"])
# def register():
#     if request.method == "POST":
#         role = "admin" if User.query.count() == 0 else "user"
#         user = User(
#             name=request.form["name"],
#             email=request.form["email"],
#             phone=request.form["phone"],
#             password=generate_password_hash(request.form["password"]),
#             role=role
#         )
#         db.session.add(user)
#         db.session.commit()
#         return redirect("/")
#     return render_template("register.html")


# # ---------------- LOGOUT ----------------
# @app.route("/logout")
# @login_required
# def logout():
#     logout_user()
#     return redirect("/")


# # ---------------- UPLOAD ----------------
# @app.route("/upload", methods=["GET", "POST"])
# @login_required
# def upload():
#     if request.method == "POST":
#         try:
#             file = request.files.get("file")

#             if not file or file.filename == "":
#                 return "Please upload a CSV file."

#             os.makedirs("uploads", exist_ok=True)
#             path = os.path.join("uploads", file.filename)
#             file.save(path)

#             df = pd.read_csv(path, encoding="ISO-8859-1")

#             cols = detect_columns(df)
#             df = clean_data(df, cols)

#             summary = rfm(
#                 df,
#                 cols["customer"],
#                 cols["date"],
#                 "Revenue"
#             )

#             summary_path = "uploads/latest_summary.csv"
#             summary.to_csv(summary_path, index=False)

#             return redirect("/predict")

#         except Exception as e:
#             return f"Error processing file: {str(e)}"

#     return render_template("upload.html")


# # ---------------- PREDICT ----------------
# @app.route("/predict")
# @login_required
# def predict():

#     summary = pd.read_csv("uploads/latest_summary.csv")

#     segment_counts = summary["Customer Type"].value_counts().to_dict()
#     revenue_by_segment = summary.groupby("Customer Type")["Monetary"].sum().to_dict()

#     total_customers = len(summary)
#     total_revenue = round(summary["Monetary"].sum(), 2)
#     avg_revenue = round(summary["Monetary"].mean(), 2)
   
#     # 🔥 Generate PDF automatically
#     file_path = "uploads/report.pdf"
#     doc = SimpleDocTemplate(file_path)
#     elements = []

#     styles = getSampleStyleSheet()
#     elements.append(Paragraph("Customer Segmentation Report", styles["Heading1"]))
#     elements.append(Spacer(1, 12))

#     data = [summary.columns.tolist()] + summary.values.tolist()
#     table = Table(data)

#     table.setStyle(TableStyle([
#         ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
#         ('GRID', (0, 0), (-1, -1), 1, colors.black)
#     ]))

#     elements.append(table)
#     doc.build(elements)

#     # 🔥 SEND EMAIL AFTER REPORT GENERATED
#     send_report_email(
#         to_email=current_user.email,
#         subject="Your Customer Segmentation Report",
#         body="Hi,\n\nYour segmentation analysis is ready. Please find the attached report.\n\nThank you!",
#         attachment_path=file_path
#     )

#     return render_template(
#         "predict.html",
#         segment_counts=segment_counts,
#         revenue_by_segment=revenue_by_segment,
#         total_customers=total_customers,
#         total_revenue=total_revenue,
#         avg_revenue=avg_revenue
#     )
# # ---------------- DASHBOARD ----------------
# @app.route("/dashboard")
# @login_required
# def dashboard():

#     summary = pd.read_csv("uploads/latest_summary.csv")
#     segment_counts = summary["Customer Type"].value_counts().to_dict()

#     return render_template(
#         "dashboard.html",
#         segment_counts=segment_counts
#     )


# # ---------------- SEGMENT VIEW ----------------
# @app.route("/segment/<segment_name>")
# @login_required
# def segment_view(segment_name):

#     summary = pd.read_csv("uploads/latest_summary.csv")
#     filtered = summary[summary["Customer Type"] == segment_name]

#     if filtered.empty:
#         return "No data found for this segment."

#     segment_counts = filtered["Customer Type"].value_counts().to_dict()
#     revenue_by_segment = filtered.groupby("Customer Type")["Monetary"].sum().to_dict()

#     return render_template(
#         "segment.html",
#         segment_name=segment_name,
#         data=filtered.to_dict("records"),
#         segment_counts=segment_counts,
#         revenue_by_segment=revenue_by_segment
#     )


# # ---------------- DOWNLOAD SEGMENT ----------------
# @app.route("/download/<segment_name>")
# @login_required
# def download_segment(segment_name):

#     summary = pd.read_csv("uploads/latest_summary.csv")
#     filtered = summary[summary["Customer Type"] == segment_name]

#     if filtered.empty:
#         return "No data found for this segment."

#     file_path = f"uploads/{segment_name}_report.pdf"

#     doc = SimpleDocTemplate(file_path)
#     elements = []

#     styles = getSampleStyleSheet()
#     elements.append(Paragraph(f"{segment_name} Customers Report", styles["Heading1"]))
#     elements.append(Spacer(1, 12))

#     data = [filtered.columns.tolist()] + filtered.values.tolist()
#     table = Table(data)

#     table.setStyle(TableStyle([
#         ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
#         ('GRID', (0, 0), (-1, -1), 1, colors.black)
#     ]))

#     elements.append(table)
#     doc.build(elements)

#     return send_file(file_path, as_attachment=True)


# if __name__ == "__main__":
#     with app.app_context():
#         db.create_all()
#     app.run(debug=True)


from flask import Flask, render_template, request, redirect, session, send_file
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message
import pandas as pd
import os

from models import db, User
from data_utils import detect_columns, clean_data
from ml_engine import rfm

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.platypus.tables import TableStyle
from sqlalchemy.exc import IntegrityError


app = Flask(__name__)
app.secret_key = "secret_key"

# ---------------- DATABASE ----------------
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# ---------------- MAIL CONFIG ----------------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'vaigaimohit@gmail.com'   # 🔥 change
app.config['MAIL_PASSWORD'] = 'arjo vbyp wzxa oelz'      # 🔥 Gmail App Password
app.config['MAIL_DEFAULT_SENDER'] = 'vaigaimohit@gmail.com'

mail = Mail(app)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "/"

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------------- EMAIL FUNCTION ----------------
def send_report_email(to_email, subject, body, attachment_path=None):
    msg = Message(subject, recipients=[to_email])
    msg.body = body

    if attachment_path and os.path.exists(attachment_path):
        with app.open_resource(attachment_path) as fp:
            msg.attach(
                filename=os.path.basename(attachment_path),
                content_type="application/pdf",
                data=fp.read()
            )

    mail.send(msg)


# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form["email"]).first()
        if user and check_password_hash(user.password, request.form["password"]):
            login_user(user)
            return redirect("/upload")
    return render_template("login.html")




# from sqlalchemy import and_

# @app.route("/register", methods=["GET", "POST"])
# def register():
#     if request.method == "POST":
#         name = request.form["name"]
#         email = request.form["email"]
#         phone = request.form["phone"]
#         password = generate_password_hash(request.form["password"])

#         # 🔎 Check if same email already exists
#         existing_email = User.query.filter_by(email=email).first()

#         # 🔎 Check if same name + email already exists
#         existing_user = User.query.filter(
#             and_(User.name == name, User.email == email)
#         ).first()

#         if existing_email:
#             return render_template(
#                 "register.html",
#                 error="This email is already registered. Please login."
#             )

#         if existing_user:
#             return render_template(
#                 "register.html",
#                 error="User with this name and email already exists."
#             )

#         try:
#             new_user = User(
#                 name=name,
#                 email=email,
#                 phone=phone,
#                 password=password,
#                 role="user"
#             )

#             db.session.add(new_user)
#             db.session.commit()

#             return redirect("/")

#         except IntegrityError:
#             db.session.rollback()
#             return render_template(
#                 "register.html",
#                 error="Something went wrong. Try again."
#             )

#     return render_template("register.html")


from sqlalchemy import and_
from flask import render_template, request, redirect, url_for
from sqlalchemy.exc import IntegrityError

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = generate_password_hash(request.form["password"])

        # 🔎 Check if same email already exists
        existing_email = User.query.filter_by(email=email).first()

        # 🔎 Check if same name + email already exists
        existing_user = User.query.filter(
            and_(User.name == name, User.email == email)
        ).first()

        if existing_email:
            return render_template(
                "register.html",
                error="This email is already registered. Please login."
            )

        if existing_user:
            return render_template(
                "register.html",
                error="User with this name and email already exists."
            )

        try:
            new_user = User(
                name=name,
                email=email,
                phone=phone,
                password=password,
                role="user"
            )

            db.session.add(new_user)
            db.session.commit()

            return redirect(url_for("login"))   # 👈 redirect to login after register

        except IntegrityError:
            db.session.rollback()
            return render_template(
                "register.html",
                error="Something went wrong. Try again."
            )

    return render_template("register.html")


# ---------------- LOGOUT ----------------
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect("/")


# ---------------- UPLOAD ---------------- 
@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        try:
            file = request.files.get("file")

            if not file or file.filename == "":
                return render_template("upload.html", error="❌ No File Uploaded")

            os.makedirs("uploads", exist_ok=True)
            path = os.path.join("uploads", file.filename)
            file.save(path)

            df = pd.read_csv(path, encoding="ISO-8859-1")

            cols = detect_columns(df)
            df = clean_data(df, cols)

            summary = rfm(
                df,
                cols["customer"],
                cols["date"],
                "Revenue"
            )

            summary_path = "uploads/latest_summary.csv"
            summary.to_csv(summary_path, index=False)

            return redirect("/predict")

        except Exception as e:
            return render_template("upload.html", error=f"⚠ {str(e)}")

    return render_template("upload.html")


# ---------------- PREDICT ----------------
@app.route("/predict")
@login_required
def predict():

    summary = pd.read_csv("uploads/latest_summary.csv")

    segment_counts = summary["Customer Type"].value_counts().to_dict()
    revenue_by_segment = summary.groupby("Customer Type")["Monetary"].sum().to_dict()

    total_customers = len(summary)
    total_revenue = round(summary["Monetary"].sum(), 2)
    avg_revenue = round(summary["Monetary"].mean(), 2)

    # 🔥 CREATE EXCEL WITH MULTIPLE SHEETS
    excel_path = "uploads/segmentation_report.xlsx"
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        for segment in summary["Customer Type"].unique():
            segment_df = summary[summary["Customer Type"] == segment]
            segment_df.to_excel(writer, sheet_name=segment, index=False)
   
    # 🔥 Generate PDF automatically
    file_path = "uploads/report.pdf"
    doc = SimpleDocTemplate(file_path)
    elements = []

    styles = getSampleStyleSheet()
    elements.append(Paragraph("Customer Segmentation Report", styles["Heading1"]))
    elements.append(Spacer(1, 12))

    data = [summary.columns.tolist()] + summary.values.tolist()
    table = Table(data)

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))

    elements.append(table)
    doc.build(elements)

    # 🔥 SEND EMAIL AFTER REPORT GENERATED
    send_report_email(
        to_email=current_user.email,
        subject="Your Customer Segmentation Report",
        body="Hi,\n\nYour segmentation analysis is ready. Please find the attached report.\n\nThank you!",
        attachment_path=file_path
    )

    return render_template(
        "predict.html",
        segment_counts=segment_counts,
        revenue_by_segment=revenue_by_segment,
        total_customers=total_customers,
        total_revenue=total_revenue,
        avg_revenue=avg_revenue
    )
# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
@login_required
def dashboard():

    summary = pd.read_csv("uploads/latest_summary.csv")
    segment_counts = summary["Customer Type"].value_counts().to_dict()

    return render_template(
        "dashboard.html",
        segment_counts=segment_counts
    )


@app.route("/segment/<segment_name>")
@login_required
def segment_view(segment_name):

    summary = pd.read_csv("uploads/latest_summary.csv")
    filtered = summary[summary["Customer Type"] == segment_name]

    if filtered.empty:
        return "No data found for this segment."

    total_customers = len(filtered)
    total_revenue = round(filtered["Monetary"].sum(), 2)
    avg_revenue = round(filtered["Monetary"].mean(), 2)

    top_3 = filtered.sort_values(by="Monetary", ascending=False).head(3)

    # 🔥 ADD THIS BACK
    segment_counts = filtered["Customer Type"].value_counts().to_dict()
  

    return render_template(
        "segment.html",
        segment_name=segment_name,
        data=filtered.to_dict("records"),
        total_customers=total_customers,
        total_revenue=total_revenue,
        avg_revenue=avg_revenue,
        top_3=top_3.to_dict("records"),
        segment_counts=segment_counts   # 🔥 IMPORTANT
    )
# ---------------- DOWNLOAD SEGMENT ----------------
@app.route("/download/<segment_name>")
@login_required
def download_segment(segment_name):

    summary = pd.read_csv("uploads/latest_summary.csv")
    filtered = summary[summary["Customer Type"] == segment_name]

    if filtered.empty:
        return "No data found for this segment."

    file_path = f"uploads/{segment_name}_report.pdf"

    doc = SimpleDocTemplate(file_path)
    elements = []

    styles = getSampleStyleSheet()
    elements.append(Paragraph(f"{segment_name} Customers Report", styles["Heading1"]))
    elements.append(Spacer(1, 12))

    data = [filtered.columns.tolist()] + filtered.values.tolist()
    table = Table(data)

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))

    elements.append(table)
    doc.build(elements)

    return send_file(file_path, as_attachment=True)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)


