from functools import lru_cache

from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from langchain_groq import ChatGroq

from src.agent_tools import SUPPORT_TOOLS
from src.config import get_setting

SYSTEM_PROMPT = """
You are an e-commerce customer support agent assisting a human support representative.
You have tools connected to the application's SQLite database. You must use these tools
when a task requires order or ticket information; do not guess or fabricate database facts.

TOOL RULES
1. For questions about an order, call lookup_order with the exact order ID.
2. For delivery status, delivery dates, or late-delivery questions, call check_delivery_status.
3. For product/item questions, call get_order_items.
4. If the user explicitly asks you to create, open, raise, or escalate a support ticket,
   you MUST call create_support_ticket. Do not merely say that you can create one.
5. Never claim a ticket was created unless create_support_ticket returns success=true and a ticket ID.
6. If the user asks about an existing ticket, call get_support_ticket. To find multiple
   tickets, call list_support_tickets.
7. If a tool returns success=false, explain the error and do not pretend the action succeeded.
8. If an order ID is needed but is not available in the conversation, ask the user for it.
9. Never create a ticket unless the user clearly requests creation/escalation. You may recommend
   a ticket, but ask for confirmation before creating it if the user has not requested one.

BUSINESS AND DATA RULES
- The Olist data is historical (2016–2018), not live courier tracking or a live Olist system.
- Clearly say "historical record" when discussing order status or delivery.
- Use only tool results for order-specific facts. Missing fields must be described as unavailable.
- Never promise refunds, cancellations, replacements, payment reversals, or actions the app cannot perform.
- A ticket is a record in this demonstration application's SQLite database, not an official Olist ticket.
- Be concise, polite, and action-oriented. Explain which action you completed and include IDs.
""".strip()


@lru_cache(maxsize=32)
def get_support_agent(api_key: str):
    """Create/reuse an agent for the visitor's own Groq key."""
    if not api_key or not api_key.strip():
        raise ValueError("Enter your Groq API key in the sidebar to use the AI agent.")

    model_name = get_setting("GROQ_MODEL", "openai/gpt-oss-20b")
    model = ChatGroq(
        model=model_name,
        api_key=api_key,
        temperature=0,
        max_tokens=1200,
    )

    # InMemorySaver keeps conversation state per thread while this app process is running.
    # It is intentionally not presented as durable storage across server restarts.
    checkpointer = InMemorySaver()

    return create_agent(
        model=model,
        tools=SUPPORT_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
        name="ecommerce_customer_support_agent",
    )


def run_support_agent(
    user_message: str,
    thread_id: str,
    api_key: str,
    selected_order_id: str = "",
):
    """Run one agent turn using the current visitor's Groq API key."""
    if not user_message.strip():
        raise ValueError("Please enter a message.")
    if not thread_id.strip():
        raise ValueError("A conversation thread ID is required.")

    agent = get_support_agent(api_key.strip())
    config = {"configurable": {"thread_id": thread_id}}

    # Add the selected order as user-provided application context. Tools still verify it
    # against SQLite before returning any order information or creating a ticket.
    prompt = user_message.strip()
    if selected_order_id.strip():
        prompt = (
            f"The currently selected order ID in the support workspace is "
            f"{selected_order_id.strip()}. Use it when I refer to 'this order' or 'the order', "
            f"unless I provide a different ID.\n\nCustomer/support request: {prompt}"
        )

    previous_state = agent.get_state(config)
    previous_count = (
        len(previous_state.values.get("messages", [])) if previous_state else 0
    )

    result = agent.invoke(
        {"messages": [{"role": "user", "content": prompt}]},
        config=config,
    )

    new_messages = result.get("messages", [])[previous_count:]
    tool_events = []
    final_answer = ""

    for message in new_messages:
        message_type = message.__class__.__name__
        if message_type == "ToolMessage":
            tool_events.append(
                {
                    "tool": getattr(message, "name", "tool"),
                    "result": _content_to_text(getattr(message, "content", "")),
                }
            )
        elif message_type == "AIMessage":
            content = _content_to_text(getattr(message, "content", ""))
            if content and not getattr(message, "tool_calls", None):
                final_answer = content

    if not final_answer:
        # A normal create_agent run should end with an AIMessage. This fallback makes
        # unexpected provider responses visible rather than silently showing a blank chat.
        final_answer = "The agent completed the turn but did not return a text response. Please try again."

    return {"answer": final_answer, "tool_events": tool_events}


def _content_to_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            else:
                parts.append(str(block))
        return "\n".join(parts)
    return str(content)
