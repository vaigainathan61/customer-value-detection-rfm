import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

def rfm(df, name_col, date_col, amount_col):

    today = df[date_col].max()

    rfm = df.groupby(name_col).agg({
        date_col: lambda x: (today - x.max()).days,
        name_col: 'count',
        amount_col: 'sum'
    })

    rfm.columns = ["Recency", "Frequency", "Monetary"]

    if len(rfm) < 2:
        rfm["Customer Type"] = "Single Customer"
        return rfm.reset_index()

    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(rfm)

    n_clusters = min(4, len(rfm))

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    rfm["Cluster"] = kmeans.fit_predict(scaled_data)

    labels = ["Premium", "Loyal", "At-Risk", "New"]

    rfm["Customer Type"] = rfm["Cluster"].apply(
        lambda x: labels[x] if x < len(labels) else "Other"
    )

    return rfm.reset_index()
