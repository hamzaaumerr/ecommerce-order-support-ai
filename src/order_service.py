from src.database import get_connection


def get_order(order_id: str):
    order_id = order_id.strip()
    if not order_id:
        return None

    with get_connection() as conn:
        order = conn.execute(
            """
            SELECT
                o.order_id, o.customer_id, o.order_status,
                o.order_purchase_timestamp, o.order_approved_at,
                o.order_delivered_carrier_date, o.order_delivered_customer_date,
                o.order_estimated_delivery_date,
                c.customer_unique_id, c.customer_city, c.customer_state
            FROM orders o
            LEFT JOIN customers c ON c.customer_id = o.customer_id
            WHERE o.order_id = ?
        """,
            (order_id,),
        ).fetchone()

        if order is None:
            return None

        items = conn.execute(
            """
            SELECT
                oi.order_item_id, oi.product_id, oi.seller_id,
                oi.price, oi.freight_value,
                p.product_category_name,
                p.product_weight_g
            FROM order_items oi
            LEFT JOIN products p ON p.product_id = oi.product_id
            WHERE oi.order_id = ?
            ORDER BY oi.order_item_id
        """,
            (order_id,),
        ).fetchall()

        payments = conn.execute(
            """
            SELECT payment_type, payment_installments, payment_value
            FROM payments
            WHERE order_id = ?
        """,
            (order_id,),
        ).fetchall()

        review = conn.execute(
            """
            SELECT review_score, review_comment_title, review_comment_message
            FROM reviews
            WHERE order_id = ?
            ORDER BY review_id
            LIMIT 1
        """,
            (order_id,),
        ).fetchone()

    result = dict(order)
    result["items"] = [dict(row) for row in items]
    result["payments"] = [dict(row) for row in payments]
    result["review"] = dict(review) if review else None
    result["total_items"] = len(items)
    result["items_subtotal"] = round(sum(float(x["price"] or 0) for x in items), 2)
    result["freight_total"] = round(
        sum(float(x["freight_value"] or 0) for x in items), 2
    )
    result["payment_total"] = round(
        sum(float(x["payment_value"] or 0) for x in payments), 2
    )
    result["payment_methods"] = sorted(
        {x["payment_type"] for x in payments if x["payment_type"]}
    )
    result["delivery_delay_days"] = _date_difference(
        result.get("order_estimated_delivery_date"),
        result.get("order_delivered_customer_date"),
    )
    result["delivery_duration_days"] = _date_difference(
        result.get("order_purchase_timestamp"),
        result.get("order_delivered_customer_date"),
    )
    return result


def _date_difference(start, end):
    if not start or not end:
        return None
    try:
        import pandas as pd

        start_date, end_date = pd.to_datetime(start), pd.to_datetime(end)
        if pd.isna(start_date) or pd.isna(end_date):
            return None
        return (end_date - start_date).total_seconds() / 86400
    except (ValueError, TypeError):
        return None
