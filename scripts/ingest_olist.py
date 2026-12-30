
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from nexus_analyst.database.connection import engine


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"

TABLES = {
    "olist_customers_dataset.csv": "customers",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "product_category_name_translation.csv": "category_translation",
}

DATE_COLUMNS = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_reviews": [
        "review_creation_date",
        "review_answer_timestamp",
    ],
}


def prepare_dataframe(df: pd.DataFrame, table_name: str):
    # Normalize column names
    df.columns = [
        col.strip().lower()
        for col in df.columns
    ]

    # Convert date columns
    for column in DATE_COLUMNS.get(table_name, []):
        if column in df.columns:
            df[column] = pd.to_datetime(
                df[column],
                errors="coerce"
            )

    # Normalize empty strings
    df = df.replace(r"^\s*$", pd.NA, regex=True)

    return df


def ingest_table(filename: str, table_name: str):
    file_path = RAW_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Missing dataset file: {file_path}"
        )

    print(f"\nLoading {filename}...")

    df = pd.read_csv(
        file_path,
        low_memory=False
    )

    df = prepare_dataframe(df, table_name)

    row_count = len(df)

    df.to_sql(
        name=table_name,
        con=engine,
        schema="staging",
        if_exists="replace",
        index=False,
        chunksize=1000,
        method="multi",
    )

    print(
        f"Loaded {row_count:,} rows "
        f"into staging.{table_name}"
    )

    return row_count

def drop_analytics_views():
    """Remove analytics views before replacing staging tables."""

    views = [
        "analytics.monthly_revenue",
        "analytics.category_revenue",
        "analytics.order_status_summary",
        "analytics.customer_state_summary",
    ]

    with engine.begin() as connection:
        for view in views:
            connection.execute(
                text(f"DROP VIEW IF EXISTS {view}")
            )

    print("Existing analytics views removed successfully.")

def main():
    print("Starting Nexus Analyst ETL pipeline")

    drop_analytics_views()
    
    with engine.begin() as connection:
        connection.execute(
            text("CREATE SCHEMA IF NOT EXISTS staging")
        )

        connection.execute(
            text("CREATE SCHEMA IF NOT EXISTS analytics")
        )

    total_rows = 0

    for filename, table_name in TABLES.items():
        total_rows += ingest_table(
            filename,
            table_name
        )

    print("\nETL completed successfully.")
    print(f"Total rows loaded: {total_rows:,}")

    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'staging'
                ORDER BY table_name
            """)
        )

        print("\nStaging tables:")
        for row in result:
            print(f"- {row[0]}")


if __name__ == "__main__":
    main()
