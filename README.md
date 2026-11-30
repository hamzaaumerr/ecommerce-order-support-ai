# E-commerce Order Support AI
A Streamlit customer support workspace using historical Olist Brazilian e-commerce data, SQLite and a Groq-powered LangChain/LangGraph agent.

## Live Demo
[https://ecommerce-order-support-ai.streamlit.app/](https://ecommerce-order-support-ai.streamlit.app/)

## Features
- Search historical orders by order ID.
- Retrieve order, delivery, product and payment information from SQLite.
- Use a tool calling AI agent to investigate order questions.
- Let the agent create, retrieve and list support tickets using real SQLite operations.
- Manage tickets from the Streamlit interface.
- Explore historical order and delivery analytics.
- Each visitor enters their own Groq API key in a password-masked field on the AI Support page.

## Agent tools
The LangGraph agent is equipped with these application tools:

- `lookup_order`: retrieves a real order record.
- `check_delivery_status`: checks recorded delivery dates and calculates delay.
- `get_order_items`: retrieves products recorded for an order.
- `create_support_ticket`: inserts a ticket into the SQLite database.
- `get_support_ticket`: retrieves a ticket by ID.
- `list_support_tickets`: lists tickets, optionally filtered by order and status.

The agent must call `create_support_ticket` when the user explicitly asks to create/open/escalate a ticket. It only confirms creation after the database tool returns a successful ticket ID.

Conversation memory uses LangGraph's `InMemorySaver` and is retained per thread while the app process is running. It is cleared when the app process restarts; it is not durable production conversation storage.

## Important data limitations
This project uses the Olist Brazilian E-Commerce Public Dataset, covering historical transactions from 2016–2018. It does not provide live courier tracking, current Olist operations, real customer accounts or actual company support tickets. Tickets created in this application are demonstration records stored by this application.

This portfolio demonstration is not an official Olist product.

Dataset: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

## Requirements
- Python 3.11 or newer.
- A Groq API key for AI support functionality.
- Olist CSV dataset downloaded from Kaggle.

## Setup
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Prepare the dataset
Download and extract the Olist dataset. Copy the original CSV files into `data/raw/`.

Required files:

- `olist_orders_dataset.csv`
- `olist_customers_dataset.csv`
- `olist_order_items_dataset.csv`
- `olist_products_dataset.csv`
- `olist_order_payments_dataset.csv`

Optional:
- `olist_order_reviews_dataset.csv`

Then run:

```powershell
python scripts/prepare_data.py
```

This creates `data/processed/ecommerce_support.db`. For Streamlit Community Cloud, create a compressed copy so the database can be included in the GitHub repository without committing the raw CSV files:

```powershell
python -c "import gzip, shutil; src='data/processed/ecommerce_support.db'; dst=src+'.gz'; f_in=open(src,'rb'); f_out=gzip.open(dst,'wb'); shutil.copyfileobj(f_in,f_out); f_out.close(); f_in.close(); print('Created',dst)"
```

The app automatically unpacks `data/processed/ecommerce_support.db.gz` on first startup if the SQLite database is not present.

## Configure Groq
Visitors enter their own Groq API key in the password-masked field in the AI Support page. The key is not stored in the repository, Streamlit secrets or the SQLite database. It is sent to this app's server and to Groq when the visitor uses the AI agent.

The default model is `openai/gpt-oss-20b`, configured in `src/ai_service.py`; it must support tool calling.

## Run the app
```powershell
streamlit run app.py
```

The home page, order lookup, ticket management and analytics can be explored without a Groq key. The AI agent requires a valid key and a tool calling model.