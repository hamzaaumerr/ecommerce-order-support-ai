import pandas as pd
from src.database import get_connection


def get_dashboard_metrics():
    with get_connection() as conn:
        row = conn.execute("""
            SELECT
                COUNT(*) AS total_orders,
                SUM(CASE WHEN order_status='delivered' THEN 1 ELSE 0 END) AS delivered_orders,
                SUM(CASE
                    WHEN order_status='delivered'
                     AND order_delivered_customer_date IS NOT NULL
                     AND order_estimated_delivery_date IS NOT NULL
                     AND order_delivered_customer_date > order_estimated_delivery_date
                    THEN 1 ELSE 0 END) AS late_deliveries
            FROM orders
        """).fetchone()
        review = conn.execute(
            "SELECT AVG(review_score) AS avg_score FROM reviews"
        ).fetchone()

    return {
        "total_orders": row["total_orders"] or 0,
        "delivered_orders": row["delivered_orders"] or 0,
        "late_deliveries": row["late_deliveries"] or 0,
        "average_review": (
            round(review["avg_score"], 2) if review["avg_score"] is not None else None
        ),
    }


def get_orders_by_status():
    with get_connection() as conn:
        df = pd.read_sql_query(
            """
            SELECT order_status AS status, COUNT(*) AS orders
            FROM orders
            GROUP BY order_status
            ORDER BY orders DESC
        """,
            conn,
        )
    return df


def get_monthly_orders():
    with get_connection() as conn:
        df = pd.read_sql_query(
            """
            SELECT substr(order_purchase_timestamp, 1, 7) AS month,
                   COUNT(*) AS orders
            FROM orders
            WHERE order_purchase_timestamp IS NOT NULL
            GROUP BY month
            ORDER BY month
        """,
            conn,
        )
    return df


def get_delivery_performance():
    with get_connection() as conn:
        df = pd.read_sql_query(
            """
            SELECT
                CASE
                    WHEN order_delivered_customer_date IS NULL
                      OR order_estimated_delivery_date IS NULL THEN 'Date unavailable'
                    WHEN order_delivered_customer_date <= order_estimated_delivery_date
                      THEN 'On time'
                    ELSE 'Late'
                END AS delivery_result,
                COUNT(*) AS orders
            FROM orders
            WHERE order_status='delivered'
            GROUP BY delivery_result
        """,
            conn,
        )
    return df
