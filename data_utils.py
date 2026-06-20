import pandas as pd
import warnings
warnings.filterwarnings("ignore", category=UserWarning)


# 🔍 Find column based on keywords
def find_column(columns, keywords):
    for col in columns:
        for key in keywords:
            if key.lower() in col.lower():
                return col
    return None


def detect_columns(df):
    columns = list(df.columns)

    # Detect customer column
    customer_col = find_column(columns, [
        "customerid", "customer id", "customer", "client", "userid", "user"
    ])

    # Detect date column
    date_col = find_column(columns, [
        "date", "invoice", "orderdate", "purchase"
    ])

    # Detect direct revenue column
    revenue_col = find_column(columns, [
        "amount", "sales", "revenue", "total", "price"
    ])

    # Detect quantity column
    quantity_col = find_column(columns, [
        "quantity", "qty", "count"
    ])

    # Detect unit price column
    unit_price_col = find_column(columns, [
        "unitprice", "unit price", "price"
    ])

    if not customer_col:
        raise ValueError("Customer column not found")

    if not date_col:
        raise ValueError("Date column not found")

    return {
        "customer": customer_col,
        "date": date_col,
        "revenue": revenue_col,
        "quantity": quantity_col,
        "unit_price": unit_price_col
    }


def clean_data(df, cols):

    df = df.copy()

    customer_col = cols["customer"]
    date_col = cols["date"]
    revenue_col = cols["revenue"]
    quantity_col = cols["quantity"]
    unit_price_col = cols["unit_price"]

    # Remove rows without customer
    df = df.dropna(subset=[customer_col])

    # ------------------------------
    # UNIVERSAL DATE PARSER
    # ------------------------------
    # Safe universal date parsing (no warnings)
    try:
        df.loc[:, date_col] = pd.to_datetime(
        df[date_col],
        format="%Y-%m-%d",
        errors="raise"
        )
    except:
        df.loc[:, date_col] = pd.to_datetime(
        df[date_col],
        errors="coerce"
        )

        

    # ------------------------------
    # Revenue Handling
    # ------------------------------

    if revenue_col:
        df.loc[:, revenue_col] = pd.to_numeric(df[revenue_col], errors="coerce")
        df.loc[:, "Revenue"] = df[revenue_col]

    elif quantity_col and unit_price_col:
        df.loc[:, quantity_col] = pd.to_numeric(df[quantity_col], errors="coerce")
        df.loc[:, unit_price_col] = pd.to_numeric(df[unit_price_col], errors="coerce")

        df = df[df[quantity_col] > 0]
        df.loc[:, "Revenue"] = df[quantity_col] * df[unit_price_col]

    else:
        raise ValueError("Revenue information not found")

    # Drop invalid rows
    df = df.dropna(subset=[date_col, "Revenue"])

    return df
