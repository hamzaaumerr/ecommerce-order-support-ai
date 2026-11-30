"""Import the Olist CSV files from data/raw into the local SQLite database.

Expected filenames are the original Olist dataset filenames. Run from the
repository root: python scripts/prepare_data.py
"""

from pathlib import Path
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import RAW_DATA_DIR, DEFAULT_DB_PATH
from src.database import get_connection, initialize_database

FILES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
}

REQUIRED = ["orders", "customers", "order_items", "products", "payments"]


def main():
    missing = [
        FILES[name] for name in REQUIRED if not (RAW_DATA_DIR / FILES[name]).exists()
    ]
    if missing:
        raise FileNotFoundError(
            "Missing required CSV file(s) in data/raw/: " + ", ".join(missing)
        )

    initialize_database()
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
        for table, filename in FILES.items():
            path = RAW_DATA_DIR / filename
            if not path.exists():
                if table == "reviews":
                    print("Optional reviews CSV not found; skipping reviews.")
                    continue
                raise FileNotFoundError(path)

            print(f"Importing {filename} ...")
            df = pd.read_csv(path)
            df.columns = [str(column).strip() for column in df.columns]
            df.to_sql(table, conn, if_exists="replace", index=False, chunksize=5000)
            print(f"  Imported {len(df):,} rows into {table}.")

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_orders_order_id ON orders(order_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders(customer_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_items_order_id ON order_items(order_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_payments_order_id ON payments(order_id)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_reviews_order_id ON reviews(order_id)"
        )

    print(f"\nDatabase created: {DEFAULT_DB_PATH}")
    print("Import completed.")


if __name__ == "__main__":
    main()
