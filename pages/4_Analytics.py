import streamlit as st
import plotly.express as px
from src.database import initialize_database, database_ready
from src.analytics_service import (
    get_dashboard_metrics,
    get_orders_by_status,
    get_monthly_orders,
    get_delivery_performance,
)

st.set_page_config(page_title="Analytics", page_icon="📊", layout="wide")
initialize_database()
st.title("📊 Historical Business Analytics")
st.caption(
    "Metrics calculated from the Olist historical dataset, not live company operations."
)

if not database_ready():
    st.warning("Import the dataset first.")
    st.stop()

metrics = get_dashboard_metrics()
a, b, c, d = st.columns(4)
a.metric("Total orders", f"{metrics['total_orders']:,}")
b.metric("Delivered orders", f"{metrics['delivered_orders']:,}")
c.metric("Late deliveries", f"{metrics['late_deliveries']:,}")
d.metric(
    "Average review",
    metrics["average_review"] if metrics["average_review"] is not None else "N/A",
)

left, right = st.columns(2)
with left:
    status = get_orders_by_status()
    st.plotly_chart(
        px.bar(status, x="status", y="orders", title="Orders by status"),
        width="stretch",
    )
with right:
    delivery = get_delivery_performance()
    st.plotly_chart(
        px.pie(
            delivery,
            names="delivery_result",
            values="orders",
            title="Delivered order performance",
        ),
        width="stretch",
    )

monthly = get_monthly_orders()
st.plotly_chart(
    px.line(monthly, x="month", y="orders", markers=True, title="Monthly order volume"),
    width="stretch",
)
