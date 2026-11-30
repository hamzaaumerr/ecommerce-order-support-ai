from datetime import datetime, timezone
from src.database import get_connection

VALID_PRIORITIES = {"Low", "Normal", "High", "Urgent"}
VALID_STATUSES = {"Open", "In Progress", "Resolved", "Closed"}
VALID_CATEGORIES = {"Delivery", "Payment", "Product", "Cancellation", "Other"}


def create_ticket(order_id, customer_id, subject, description, category, priority):
    subject = (subject or "").strip()
    description = (description or "").strip()
    if not subject or not description:
        raise ValueError("Subject and description are required.")
    if priority not in VALID_PRIORITIES:
        raise ValueError("Invalid priority.")
    if category not in VALID_CATEGORIES:
        raise ValueError("Invalid category.")

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO support_tickets
            (order_id, customer_id, subject, description, category,
             priority, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'Open', ?, ?)
        """,
            (
                order_id.strip() if order_id else None,
                customer_id.strip() if customer_id else None,
                subject,
                description,
                category,
                priority,
                now,
                now,
            ),
        )
        return cursor.lastrowid


def get_ticket_by_id(ticket_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM support_tickets WHERE ticket_id = ?",
            (int(ticket_id),),
        ).fetchone()
    return dict(row) if row else None


def list_tickets(status=None, priority=None, order_id=None):
    query = "SELECT * FROM support_tickets WHERE 1=1"
    params = []
    if status and status != "All":
        query += " AND status = ?"
        params.append(status)
    if priority and priority != "All":
        query += " AND priority = ?"
        params.append(priority)
    if order_id:
        query += " AND order_id = ?"
        params.append(order_id.strip())
    query += " ORDER BY created_at DESC"
    with get_connection() as conn:
        return [dict(row) for row in conn.execute(query, params).fetchall()]


def update_ticket(ticket_id, status, priority):
    if status not in VALID_STATUSES or priority not in VALID_PRIORITIES:
        raise ValueError("Invalid ticket status or priority.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE support_tickets
            SET status=?, priority=?, updated_at=?
            WHERE ticket_id=?
        """,
            (status, priority, now, int(ticket_id)),
        )
        return cursor.rowcount > 0
