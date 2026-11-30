import uuid
import streamlit as st

from src.database import initialize_database, database_ready
from src.order_service import get_order
from src.ai_service import run_support_agent

st.set_page_config(page_title="AI Support Agent", page_icon="🤖", layout="wide")
initialize_database()

st.title("🤖 AI Customer Support Agent")
st.caption(
    "An agent that retrieves order information and performs support ticket actions "
    "using database connected tools."
)

if not database_ready():
    st.warning(
        "The order database is not available. The app owner must add the prepared Olist database."
    )
    st.stop()

if "support_thread_id" not in st.session_state:
    st.session_state.support_thread_id = uuid.uuid4().hex
if "support_chat" not in st.session_state:
    st.session_state.support_chat = []

with st.sidebar:
    st.subheader("Your AI settings")
    groq_api_key = st.text_input(
        "Your Groq API key",
        type="password",
        placeholder="gsk_...",
        help="Use your own Groq API key. It is used by this app to send requests to Groq.",
        key="visitor_groq_api_key",
    )
    st.caption(
        "Your key is not stored in GitHub, the project database or shared Streamlit secrets. "
        "It is sent to this app's server and Groq when you use the AI agent."
    )

    st.divider()
    st.subheader("Support context")
    selected_order_id = st.text_input(
        "Selected order ID (optional)",
        value=st.session_state.get("selected_order_id", ""),
        placeholder="Enter an Olist order ID",
        key="support_order_input",
    )

    if st.button("Verify selected order", width="stretch"):
        if not selected_order_id.strip():
            st.warning("Enter an order ID first.")
        else:
            selected_order = get_order(selected_order_id.strip())
            if selected_order:
                st.session_state.selected_order_id = selected_order_id.strip()
                st.session_state.support_order_verified = selected_order_id.strip()
                st.success(f"Order verified: {selected_order_id.strip()}")
            else:
                st.session_state.support_order_verified = ""
                st.error("Order not found. Check the ID.")

    verified_order = st.session_state.get("support_order_verified", "")
    if verified_order:
        st.caption(f"Current order context: {verified_order}")

    if st.button("Start new conversation", width="stretch"):
        st.session_state.support_thread_id = uuid.uuid4().hex
        st.session_state.support_chat = []
        st.rerun()

st.markdown(
    "**Try asking:** `Check this order's delivery status`, "
    "`Show the products in this order`, or `Create a high-priority ticket for this issue`."
)
st.info(
    "The agent can create records in this application's SQLite ticket database. "
    "It does not contact Olist or a courier."
)

for entry in st.session_state.support_chat:
    with st.chat_message(entry["role"]):
        st.markdown(entry["content"])
        if entry["role"] == "assistant" and entry.get("tool_events"):
            with st.expander(
                f"Agent actions ({len(entry['tool_events'])} tool call(s))"
            ):
                for event in entry["tool_events"]:
                    st.markdown(f"**Tool:** `{event['tool']}`")
                    st.code(event["result"], language="json")

question = st.chat_input("Ask the support agent to investigate or take an action...")
if question:
    if not groq_api_key.strip():
        st.warning("Enter your Groq API key in the sidebar before sending a message.")
        st.stop()

    st.session_state.support_chat.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Agent is deciding which tools to use..."):
            try:
                selected_id = st.session_state.get("support_order_verified", "")
                result = run_support_agent(
                    user_message=question,
                    thread_id=st.session_state.support_thread_id,
                    api_key=groq_api_key,
                    selected_order_id=selected_id,
                )
                answer = result["answer"]
                tool_events = result["tool_events"]
                st.markdown(answer)
                if tool_events:
                    with st.expander(
                        f"Agent actions ({len(tool_events)} tool call(s))",
                        expanded=True,
                    ):
                        for event in tool_events:
                            st.markdown(f"**Tool:** `{event['tool']}`")
                            st.code(event["result"], language="json")
                st.session_state.support_chat.append(
                    {
                        "role": "assistant",
                        "content": answer,
                        "tool_events": tool_events,
                    }
                )
            except Exception:
                st.error(
                    "The agent could not complete your request. Check your Groq API key and try again."
                )
                st.caption(
                    "The key must be valid and the configured Groq model must support tool calling."
                )
