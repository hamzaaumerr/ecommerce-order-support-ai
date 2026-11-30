import streamlit as st
import pandas as pd
from src.database import initialize_database
from src.ticket_service import (
    create_ticket,
    list_tickets,
    update_ticket,
    VALID_PRIORITIES,
    VALID_STATUSES,
    VALID_CATEGORIES,
)
from src.order_service import get_order

st.set_page_config(page_title="Support Tickets", page_icon="🎫", layout="wide")
initialize_database()
st.title("🎫 Support Ticket Management")
st.caption("Create and manage support tickets stored in the local SQLite database.")

with st.expander("Create a support ticket", expanded=True):
    with st.form("create_ticket_form"):
        order_id = st.text_input("Order ID (optional)")
        subject = st.text_input("Subject")
        description = st.text_area("Issue description")
        category = st.selectbox("Category", sorted(VALID_CATEGORIES))
        priority = st.selectbox("Priority", sorted(VALID_PRIORITIES), index=1)
        submitted = st.form_submit_button("Create ticket", type="primary")
        if submitted:
            try:
                customer_id = None
                if order_id.strip():
                    order = get_order(order_id.strip())
                    if not order:
                        st.error(
                            "That order ID was not found. Leave it blank or enter a valid order ID."
                        )
                        st.stop()
                    customer_id = order["customer_id"]
                ticket_id = create_ticket(
                    order_id, customer_id, subject, description, category, priority
                )
                st.success(f"Ticket #{ticket_id} created successfully.")
            except Exception as exc:
                st.error(str(exc))

st.markdown("### Existing tickets")
c1, c2 = st.columns(2)
status_filter = c1.selectbox("Filter by status", ["All", *sorted(VALID_STATUSES)])
priority_filter = c2.selectbox("Filter by priority", ["All", *sorted(VALID_PRIORITIES)])
tickets = list_tickets(status_filter, priority_filter)

if tickets:
    st.dataframe(pd.DataFrame(tickets), width="stretch", hide_index=True)
    st.markdown("### Update a ticket")
    ticket_ids = [t["ticket_id"] for t in tickets]
    selected_ticket = st.selectbox("Ticket ID", ticket_ids)
    current = next(t for t in tickets if t["ticket_id"] == selected_ticket)
    with st.form("update_ticket_form"):
        new_status = st.selectbox(
            "New status",
            sorted(VALID_STATUSES),
            index=sorted(VALID_STATUSES).index(current["status"]),
        )
        new_priority = st.selectbox(
            "New priority",
            sorted(VALID_PRIORITIES),
            index=sorted(VALID_PRIORITIES).index(current["priority"]),
        )
        update = st.form_submit_button("Save changes")
        if update:
            if update_ticket(selected_ticket, new_status, new_priority):
                st.success("Ticket updated.")
                st.rerun()
            else:
                st.error("Ticket could not be updated.")
else:
    st.info("No tickets match the selected filters.")
