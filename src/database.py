import sqlite3
from contextlib import contextmanager
from src.config import get_database_path

TABLES = {"orders", "customers", "order_items", "products", "payments", "reviews"}


@contextmanager
def get_connection():
    """Yield a SQLite connection and always close it after use."""
    db_path = get_database_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_database() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS support_tickets (
                ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT,
                customer_id TEXT,
                subject TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Normal',
                status TEXT NOT NULL DEFAULT 'Open',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tickets_status ON support_tickets(status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tickets_order ON support_tickets(order_id)"
        )


def database_ready() -> bool:
    with get_connection() as conn:
        existing = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
    return {"orders", "customers", "order_items", "products", "payments"}.issubset(
        existing
    )


def table_exists(table_name: str) -> bool:
    if table_name not in TABLES and table_name != "support_tickets":
        raise ValueError("Unsupported table name")
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        ).fetchone()
    return row is not None
