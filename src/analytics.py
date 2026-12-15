
import sqlite3
import pandas as pd

from src.database import DB_PATH


def load_invoice_data():
    """
    Load invoice records from SQLite into a Pandas DataFrame.
    """

    with sqlite3.connect(DB_PATH) as connection:

        df = pd.read_sql_query(
            "SELECT * FROM invoices ORDER BY id DESC",
            connection
        )

    if df.empty:
        return df

    # Convert financial and quantity columns into numeric values
    numeric_columns = [
        "quantity",
        "unit_price",
        "vat",
        "total"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Convert invoice dates into Pandas datetime values
    df["invoice_date"] = pd.to_datetime(
        df["invoice_date"],
        errors="coerce"
    )

    return df


def calculate_invoice_metrics(df):
    """
    Calculate key invoice business metrics.
    """

    if df.empty:
        return {
            "invoice_count": 0,
            "total_spending": 0,
            "total_vat": 0,
            "average_invoice_value": 0
        }

    return {
        "invoice_count": len(df),
        "total_spending": df["total"].sum(),
        "total_vat": df["vat"].sum(),
        "average_invoice_value": df["total"].mean()
    }


def get_monthly_spending(df):
    """
    Calculate total invoice spending by month.
    """

    if df.empty:
        return pd.DataFrame(
            columns=["month", "total"]
        )

    monthly = (
        df.dropna(subset=["invoice_date"])
        .groupby(
            df.dropna(subset=["invoice_date"])["invoice_date"]
            .dt.to_period("M")
        )["total"]
        .sum()
        .reset_index()
    )

    monthly.columns = ["month", "total"]

    monthly["month"] = (
        monthly["month"].astype(str)
    )

    return monthly


def get_supplier_spending(df):
    """
    Calculate total invoice spending by supplier.
    """

    if df.empty:
        return pd.DataFrame(
            columns=["supplier", "total"]
        )

    supplier_data = (
        df.groupby("supplier", dropna=False)["total"]
        .sum()
        .reset_index()
        .sort_values("total", ascending=False)
    )

    return supplier_data
