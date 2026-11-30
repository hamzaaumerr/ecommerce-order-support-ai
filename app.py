import streamlit as st
from src.database import initialize_database, database_ready

st.set_page_config(
    page_title="E-commerce Order Support AI",
    page_icon="📦",
    layout="wide",
)

initialize_database()

st.title("📦 E-commerce Order Support AI")
st.caption("A customer support workspace powered by historical Olist marketplace data.")

if not database_ready():
    st.warning("The order database has not been populated yet.")
    st.markdown("""
        **Get started**
        1. Download the Olist Brazilian E-Commerce Public Dataset from Kaggle.
        2. Extract its CSV files into `data/raw/`.
        3. Run `python scripts/prepare_data.py` from your project folder.
        4. Refresh this page.
        """)
    st.link_button(
        "Open Olist dataset on Kaggle",
        "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce",
    )
    st.stop()

from src.analytics_service import get_dashboard_metrics

metrics = get_dashboard_metrics()
a, b, c, d = st.columns(4)
a.metric("Total orders", f"{metrics['total_orders']:,}")
b.metric("Delivered orders", f"{metrics['delivered_orders']:,}")
c.metric("Late deliveries", f"{metrics['late_deliveries']:,}")
d.metric("Average review", metrics["average_review"])

st.subheader("Welcome")
st.write(
    "Use the pages in the sidebar to look up an order, ask the AI assistant "
    "questions about a selected order or manage support tickets."
)
st.info(
    "Data note: Olist is historical data from 2016–2018. This application "
    "does not provide live courier tracking or represent Olist's current support system."
)
