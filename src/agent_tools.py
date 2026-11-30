import json
from langchain.tools import tool

from src.order_service import get_order
from src.ticket_service import (
    create_ticket,
    get_ticket_by_id,
    list_tickets,
    VALID_CATEGORIES,
    VALID_PRIORITIES,
    VALID_STATUSES,
)


def _json(data) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)


@tool
def lookup_order(order_id: str) -> str:
    """Look up a real Olist order by its exact order ID. Use this for order details."""
    order = get_order(order_id)
    if not order:
        return _json(
            {"success": False, "error": "Order not found. Verify the order ID."}
        )

    summary = {
        "order_id": order["order_id"],
        "customer_id": order["customer_id"],
        "order_status": order["order_status"],
        "purchase_date": order["order_purchase_timestamp"],
        "approval_date": order["order_approved_at"],
        "estimated_delivery_date": order["order_estimated_delivery_date"],
        "actual_delivery_date": order["order_delivered_customer_date"],
        "item_count": order["total_items"],
        "items_subtotal_brl": order["items_subtotal"],
        "freight_total_brl": order["freight_total"],
        "payment_total_brl": order["payment_total"],
        "payment_methods": order["payment_methods"],
        "review": order["review"],
    }
    return _json({"success": True, "order": summary})


@tool
def check_delivery_status(order_id: str) -> str:
    """Check an order's recorded delivery status, estimated date, actual date, and delay."""
    order = get_order(order_id)
    if not order:
        return _json(
            {"success": False, "error": "Order not found. Verify the order ID."}
        )

    delay_days = order["delivery_delay_days"]
    if order["order_delivered_customer_date"] and delay_days is not None:
        delivery_result = "Late" if delay_days > 0 else "On time"
    elif order["order_status"] == "delivered":
        delivery_result = "Delivered; one or more dates are unavailable, so punctuality cannot be calculated"
    else:
        delivery_result = "Not recorded as delivered in this historical dataset"

    return _json(
        {
            "success": True,
            "order_id": order["order_id"],
            "recorded_order_status": order["order_status"],
            "estimated_delivery_date": order["order_estimated_delivery_date"],
            "actual_delivery_date": order["order_delivered_customer_date"],
            "delivery_result": delivery_result,
            "delay_days": round(delay_days, 1) if delay_days is not None else None,
            "data_notice": "Historical Olist record; this is not live courier tracking.",
        }
    )


@tool
def get_order_items(order_id: str) -> str:
    """Retrieve the products and item prices recorded for an Olist order."""
    order = get_order(order_id)
    if not order:
        return _json(
            {"success": False, "error": "Order not found. Verify the order ID."}
        )
    return _json(
        {
            "success": True,
            "order_id": order_id,
            "items": order["items"],
            "item_count": order["total_items"],
            "items_subtotal_brl": order["items_subtotal"],
            "freight_total_brl": order["freight_total"],
        }
    )


@tool
def create_support_ticket(
    subject: str,
    description: str,
    category: str = "Other",
    priority: str = "Normal",
    order_id: str = "",
) -> str:
    """Create and save a support ticket in SQLite. Call when the user explicitly asks to open, create, or escalate a ticket. An order ID is optional for general issues, but if supplied it must exist."""
    category_value = category.strip().title()
    priority_value = priority.strip().title()

    if category_value not in VALID_CATEGORIES:
        return _json(
            {
                "success": False,
                "error": f"Invalid category. Choose one of: {', '.join(sorted(VALID_CATEGORIES))}.",
            }
        )
    if priority_value not in VALID_PRIORITIES:
        return _json(
            {
                "success": False,
                "error": f"Invalid priority. Choose one of: {', '.join(sorted(VALID_PRIORITIES))}.",
            }
        )

    customer_id = None
    normalized_order_id = order_id.strip()
    if normalized_order_id:
        order = get_order(normalized_order_id)
        if not order:
            return _json(
                {
                    "success": False,
                    "error": "Ticket was not created because the supplied order ID was not found.",
                }
            )
        customer_id = order["customer_id"]

    try:
        ticket_id = create_ticket(
            normalized_order_id,
            customer_id,
            subject,
            description,
            category_value,
            priority_value,
        )
    except ValueError as exc:
        return _json({"success": False, "error": str(exc)})

    ticket = get_ticket_by_id(ticket_id)
    return _json(
        {
            "success": True,
            "message": "Support ticket created and saved.",
            "ticket": ticket,
        }
    )


@tool
def get_support_ticket(ticket_id: int) -> str:
    """Retrieve a support ticket using its numeric ticket ID."""
    ticket = get_ticket_by_id(ticket_id)
    if not ticket:
        return _json({"success": False, "error": f"Ticket #{ticket_id} was not found."})
    return _json({"success": True, "ticket": ticket})


@tool
def list_support_tickets(order_id: str = "", status: str = "All") -> str:
    """List support tickets, optionally filtered by order ID and ticket status."""
    if status not in VALID_STATUSES and status != "All":
        return _json(
            {
                "success": False,
                "error": f"Invalid status. Choose one of: {', '.join(sorted(VALID_STATUSES))}.",
            }
        )
    tickets = list_tickets(status=status, order_id=order_id.strip() or None)
    return _json({"success": True, "count": len(tickets), "tickets": tickets})


SUPPORT_TOOLS = [
    lookup_order,
    check_delivery_status,
    get_order_items,
    create_support_ticket,
    get_support_ticket,
    list_support_tickets,
]
