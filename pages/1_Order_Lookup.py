import streamlit as st
import pandas as pd
from src.database import initialize_database, database_ready
from src.order_service import get_order
from src.utils import format_brl, format_date, format_days

st.set_page_config(page_title="Order Lookup", page_icon="🔎", layout="wide")
initialize_database()
st.title("🔎 Order Lookup")
st.caption("Search historical Olist orders using their order ID.")

if not database_ready():
    st.warning("Import the dataset first. See the instructions on the Home page.")
    st.stop()

order_id = st.text_input("Order ID", placeholder="Paste a complete Olist order ID")
if st.button("Search order", type="primary"):
    if not order_id.strip():
        st.error("Enter an order ID.")
    else:
        st.session_state["selected_order_id"] = order_id.strip()

selected_id = st.session_state.get("selected_order_id")
if selected_id:
    order = get_order(selected_id)
    if not order:
        st.error("No order was found for that ID.")
        st.session_state.pop("selected_order_id", None)
        st.stop()

    st.success("Order found.")
    st.subheader(f"Order {order['order_id']}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Status", order["order_status"].replace("_", " ").title())
    c2.metric("Items", order["total_items"])
    c3.metric("Payment total", format_brl(order["payment_total"]))

    left, right = st.columns(2)
    with left:
        st.markdown("**Order dates**")
        st.write("Purchased:", format_date(order["order_purchase_timestamp"]))
        st.write("Approved:", format_date(order["order_approved_at"]))
        st.write("Delivered:", format_date(order["order_delivered_customer_date"]))
        st.write(
            "Estimated delivery:", format_date(order["order_estimated_delivery_date"])
        )
        st.write("Delivery duration:", format_days(order["delivery_duration_days"]))
        delay = order["delivery_delay_days"]
        st.write("Delivery delay:", format_days(delay))
        if delay is not None:
            st.caption("Positive = late; zero or negative = on time.")
    with right:
        st.markdown("**Customer**")
        st.write("Customer ID:", order["customer_id"])
        st.write("City:", order.get("customer_city") or "Not available")
        st.write("State:", order.get("customer_state") or "Not available")
        st.markdown("**Payment**")
        st.write("Methods:", ", ".join(order["payment_methods"]) or "Not available")
        st.write("Items subtotal:", format_brl(order["items_subtotal"]))
        st.write("Freight total:", format_brl(order["freight_total"]))

    st.markdown("### Purchased products")
    if order["items"]:
        products = pd.DataFrame(order["items"])
        columns = [
            c
            for c in ["product_id", "product_category_name", "price", "freight_value"]
            if c in products
        ]
        st.dataframe(products[columns], width="stretch", hide_index=True)
    else:
        st.info("No item records are available.")

    if order["review"]:
        st.markdown("### Customer review")
        st.write(
            f"Review score: {order['review'].get('review_score', 'Not available')} / 5"
        )
        if order["review"].get("review_comment_message"):
            st.write(order["review"]["review_comment_message"])

    st.session_state["active_order"] = order
    if st.button("Use this order in AI Support"):
        st.switch_page("pages/2_AI_Support.py")
