from pathlib import Path
import os
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sqlalchemy import URL, create_engine, text
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent.parent
SCREENSHOTS_DIR = ROOT / "screenshots"
REPORTS_DIR = ROOT / "reports" / "analytics"


def create_database_engine():
    """Create a connection using the project's local .env configuration."""
    load_dotenv(ROOT / ".env")

    database = os.getenv("DB_NAME", "retail_dw")
    host = os.getenv("DB_HOST", "localhost")

    # Match the local-database safety checks used by the ETL script.
    if database != "retail_dw":
        raise RuntimeError(
            "Safety check failed: DB_NAME must be 'retail_dw'."
        )
    if host not in ("localhost", "127.0.0.1", "::1"):
        raise RuntimeError(
            "Safety check failed: analytics is configured for local PostgreSQL only."
        )

    db_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=host,
        port=int(os.getenv("DB_PORT", "5432")),
        database=database,
    )

    return create_engine(db_url, connect_args={"connect_timeout": 5})


def run_query(engine, query, label):
    """Run one SELECT query and return its results as a DataFrame."""
    print(f"Running: {label}")
    frame = pd.read_sql_query(text(query), engine)

    # PostgreSQL NUMERIC values may arrive as Decimal objects.
    # Convert numeric object columns for reliable Plotly chart rendering.
    for column in frame.columns:
        if frame[column].dtype == object:
            converted = pd.to_numeric(frame[column], errors="coerce")
            if converted.notna().sum() == frame[column].notna().sum():
                if converted.notna().any():
                    frame[column] = converted

    return frame


# ---------------------------------------------------------------------
# ANALYTICAL QUERIES
# ---------------------------------------------------------------------

QUERIES = {
    "monthly_sales": """
        SELECT
            DATE_TRUNC('month', fs.sale_date)::date AS sales_month,
            SUM(fs.net_sales)::numeric(14, 2) AS revenue,
            SUM(fs.quantity) AS net_units_sold,
            COUNT(DISTINCT (fs.sale_date, fs.receipt_no)) AS receipt_count,
            COUNT(*) AS sales_line_count
        FROM dw.fact_sales AS fs
        GROUP BY DATE_TRUNC('month', fs.sale_date)
        ORDER BY sales_month;
    """,

    "sales_by_store": """
        SELECT
            st.store_code,
            st.store_name,
            st.region,
