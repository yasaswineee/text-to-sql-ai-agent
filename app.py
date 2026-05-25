import os
import re
import sqlite3
import time
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "store.db"
MAX_ROWS = 500
QUERY_TIMEOUT_SECONDS = 2.0

SCHEMA = """
Table: customers (id INTEGER, name TEXT, email TEXT, city TEXT, spending REAL)
Table: sellers (id INTEGER, name TEXT, email TEXT, city TEXT, rating REAL)
Table: products (id INTEGER, name TEXT, category TEXT, price REAL, stock INTEGER, seller_id INTEGER)
Table: orders (id INTEGER, customer_id INTEGER, product_id INTEGER, quantity INTEGER, total REAL)
Table: reviews (id INTEGER, customer_id INTEGER, product_id INTEGER, rating REAL, comment TEXT)
"""

EXAMPLES = [
    "Show all customers from New York",
    "What products are in Electronics category?",
    "Show customers who spent more than 500",
    "List all products with price less than 300",
    "Which customer spent the most?",
    "How many orders were placed?",
    "Show all furniture products",
    "Which city has the most customers?",
    "Show all reviews with rating above 4",
    "Which seller has the highest rating?",
]

FALLBACK_QUERIES = {
    "show all customers from new york": "SELECT * FROM customers WHERE city = 'New York';",
    "what products are in electronics category?": "SELECT * FROM products WHERE category = 'Electronics';",
    "show customers who spent more than 500": "SELECT * FROM customers WHERE spending > 500 ORDER BY spending DESC;",
    "list all products with price less than 300": "SELECT * FROM products WHERE price < 300 ORDER BY price ASC;",
    "which customer spent the most?": "SELECT * FROM customers ORDER BY spending DESC LIMIT 1;",
    "how many orders were placed?": "SELECT COUNT(*) AS total_orders FROM orders;",
    "show all furniture products": "SELECT * FROM products WHERE category = 'Furniture';",
    "which city has the most customers?": "SELECT city, COUNT(*) AS customer_count FROM customers GROUP BY city ORDER BY customer_count DESC LIMIT 1;",
    "show all reviews with rating above 4": "SELECT * FROM reviews WHERE rating > 4 ORDER BY rating DESC;",
    "which seller has the highest rating?": "SELECT * FROM sellers ORDER BY rating DESC LIMIT 1;",
}

BLOCKED_SQL = re.compile(
    r"\b(attach|alter|create|delete|detach|drop|insert|pragma|reindex|replace|update|vacuum)\b",
    re.IGNORECASE,
)
BLOCKED_FUNCTIONS = re.compile(
    r"\b(load_extension|randomblob|readfile|sqlite_compileoption_get|sqlite_compileoption_used|writefile|zeroblob)\s*\(",
    re.IGNORECASE,
)
COMMENT_MARKERS = re.compile(
    r"(--|/\*|\*/)",
    re.IGNORECASE,
)


def init_client():
    load_dotenv(BASE_DIR / ".env")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("GROQ_API_KEY", None)
        except (FileNotFoundError, KeyError):
            api_key = None
    if not api_key:
        return None
    return Groq(api_key=api_key)

# Create client once at startup
client = init_client()


def clean_sql(sql):
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql.strip("` \n\t")


def validate_sql(sql):
    sql = clean_sql(sql)
    if not sql:
        raise ValueError("The generated SQL query is empty.")
    if COMMENT_MARKERS.search(sql):
        raise ValueError("SQL comments are not allowed.")

    statement_parts = [part.strip() for part in sql.split(";") if part.strip()]
    if len(statement_parts) != 1:
        raise ValueError("Only one SQL statement is allowed.")

    sql = statement_parts[0]
    if not sql.lower().startswith("select"):
        raise ValueError("Only SELECT queries are allowed.")
    if BLOCKED_SQL.search(sql):
        raise ValueError("The generated query contains a blocked SQL keyword.")
    if BLOCKED_FUNCTIONS.search(sql):
        raise ValueError("The generated query contains a blocked SQLite function.")
    if not sqlite3.complete_statement(f"{sql};"):
        raise ValueError("The generated SQL query is incomplete.")

    return enforce_limit(f"{sql};")


def enforce_limit(sql):
    if re.search(r"\blimit\b", sql, re.IGNORECASE):
        return sql
    return f"{sql.rstrip(';')} LIMIT {MAX_ROWS};"


def generate_sql(question):
    fallback = FALLBACK_QUERIES.get(question.strip().lower())
    if fallback:
        return fallback

    if client is None:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to .env, or try one of the quick examples."
        )

    prompt = f"""You are a SQL expert. Given this SQLite schema and a question, generate one safe read-only SQL query.

Schema:
{SCHEMA}

Question: {question}

Rules:
- Return only the SQL query.
- Do not use markdown, backticks, comments, or explanations.
- Use only SELECT statements.
- Use exact table and column names from the schema.
- Generate valid SQLite syntax only.
- Add LIMIT {MAX_ROWS} for non-aggregate result sets.

SQL Query:"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=220,
    )
    return response.choices[0].message.content.strip()


def run_sql(sql):
    try:
        sql = validate_sql(sql)
        with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
            started_at = time.monotonic()

            def stop_long_query():
                return int(time.monotonic() - started_at > QUERY_TIMEOUT_SECONDS)

            conn.set_progress_handler(stop_long_query, 10_000)
            df = pd.read_sql_query(sql, conn)
            conn.set_progress_handler(None, 0)
        return df, None
    except Exception as exc:
        return None, str(exc)


def fetch_one(cursor, query):
    cursor.execute(query)
    return cursor.fetchone()


def fetch_column(cursor, query):
    cursor.execute(query)
    return [row[0] for row in cursor.fetchall()]


@st.cache_data(show_spinner=False)
def get_database_summary():
    if not DB_PATH.exists():
        from database import create_database
        create_database()

    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        cursor = conn.cursor()
        return {
            "customer_cities": fetch_column(cursor, "SELECT DISTINCT city FROM customers ORDER BY city"),
            "spending_range": fetch_one(cursor, "SELECT MIN(spending), MAX(spending) FROM customers"),
            "total_customers": fetch_one(cursor, "SELECT COUNT(*) FROM customers")[0],
            "seller_cities": fetch_column(cursor, "SELECT DISTINCT city FROM sellers ORDER BY city"),
            "seller_rating_range": fetch_one(cursor, "SELECT MIN(rating), MAX(rating) FROM sellers"),
            "total_sellers": fetch_one(cursor, "SELECT COUNT(*) FROM sellers")[0],
            "categories": fetch_column(cursor, "SELECT DISTINCT category FROM products ORDER BY category"),
            "price_range": fetch_one(cursor, "SELECT MIN(price), MAX(price) FROM products"),
            "stock_range": fetch_one(cursor, "SELECT MIN(stock), MAX(stock) FROM products"),
            "total_products": fetch_one(cursor, "SELECT COUNT(*) FROM products")[0],
            "total_orders": fetch_one(cursor, "SELECT COUNT(*) FROM orders")[0],
            "order_total_range": fetch_one(cursor, "SELECT MIN(total), MAX(total) FROM orders"),
            "quantity_range": fetch_one(cursor, "SELECT MIN(quantity), MAX(quantity) FROM orders"),
            "total_reviews": fetch_one(cursor, "SELECT COUNT(*) FROM reviews")[0],
            "review_rating_range": fetch_one(cursor, "SELECT MIN(rating), MAX(rating) FROM reviews"),
        }


def money_range(value):
    return f"${value[0]:,.2f} to ${value[1]:,.2f}"


def number_range(value, suffix=""):
    return f"{value[0]} to {value[1]}{suffix}"


def save_history(question, sql):
    if not any(item["question"] == question for item in st.session_state.history):
        st.session_state.history.insert(0, {"question": question, "sql": sql})
        st.session_state.history = st.session_state.history[:5]


def set_active_question(question):
    st.session_state.question_input = question
    st.session_state.active_question = question


def render_sidebar(data):
    with st.sidebar:
        st.title("Database")

        st.subheader("Customers")
        st.caption("id, name, email, city, spending")
        st.write(f"Cities: {', '.join(data['customer_cities'])}")
        st.write(f"Spending: {money_range(data['spending_range'])}")
        st.write(f"Total: {data['total_customers']}")

        st.subheader("Sellers")
        st.caption("id, name, email, city, rating")
        st.write(f"Cities: {', '.join(data['seller_cities'])}")
        st.write(f"Rating: {number_range(data['seller_rating_range'])}")
        st.write(f"Total: {data['total_sellers']}")

        st.subheader("Products")
        st.caption("id, name, category, price, stock, seller_id")
        st.write(f"Categories: {', '.join(data['categories'])}")
        st.write(f"Price: {money_range(data['price_range'])}")
        st.write(f"Stock: {number_range(data['stock_range'], ' units')}")
        st.write(f"Total: {data['total_products']}")

        st.subheader("Orders")
        st.caption("id, customer_id, product_id, quantity, total")
        st.write(f"Order value: {money_range(data['order_total_range'])}")
        st.write(f"Quantity: {number_range(data['quantity_range'], ' units')}")
        st.write(f"Total: {data['total_orders']}")

        st.subheader("Reviews")
        st.caption("id, customer_id, product_id, rating, comment")
        st.write(f"Rating: {number_range(data['review_rating_range'])}")
        st.write(f"Total: {data['total_reviews']}")


def render_metrics(data):
    cols = st.columns(5)
    metrics = [
        ("Customers", data["total_customers"]),
        ("Sellers", data["total_sellers"]),
        ("Products", data["total_products"]),
        ("Orders", data["total_orders"]),
        ("Reviews", data["total_reviews"]),
    ]
    for col, (label, value) in zip(cols, metrics):
        col.metric(label, value)


def render_chart(df):
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    if not numeric_cols or not text_cols:
        return

    st.subheader("Visualization")
    left, middle, right = st.columns(3)
    chart_type = left.selectbox("Chart", ["Bar", "Line", "Pie"], key="chart_type")
    x_col = middle.selectbox("Label", text_cols, key="x_col")
    y_col = right.selectbox("Value", numeric_cols, key="y_col")

    if chart_type == "Pie":
        fig = px.pie(df, names=x_col, values=y_col, template="plotly_dark")
    elif chart_type == "Line":
        fig = px.line(df, x=x_col, y=y_col, markers=True, template="plotly_dark")
    else:
        fig = px.bar(df, x=x_col, y=y_col, color=y_col, template="plotly_dark")

    fig.update_layout(
        paper_bgcolor="#0d1117",
        plot_bgcolor="#0d1117",
        font_color="#e6edf3",
        height=420,
        margin=dict(l=20, r=20, t=30, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)


def apply_theme():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        html, body, [class*="css"] { font-family: Inter, sans-serif; }
        #MainMenu, footer, header { visibility: hidden; }
        [data-testid="collapsedControl"] { display: none !important; }
        [data-testid="stSidebar"] {
            min-width: 300px !important;
            max-width: 300px !important;
            width: 300px !important;
            transform: none !important;
            visibility: visible !important;
            background: #161b22 !important;
            border-right: 1px solid #30363d !important;
        }
        [data-testid="stSidebarContent"] {
            min-width: 300px !important;
            max-width: 300px !important;
            width: 300px !important;
        }
        .stApp { background: #0d1117; color: #e6edf3; }
        [data-testid="stSidebar"] * { color: #c9d1d9 !important; }
        .app-header {
            border: 1px solid #30363d;
            border-radius: 8px;
            padding: 26px 30px;
            margin-bottom: 22px;
            background: #161b22;
        }
        .app-title { font-size: 34px; font-weight: 700; margin-bottom: 6px; }
        .app-subtitle { color: #8b949e; font-size: 15px; }
        .query-box {
            border: 1px solid #30363d;
            border-radius: 8px;
            padding: 22px;
            margin: 18px 0;
            background: #161b22;
        }
        .sql-box {
            border-left: 3px solid #2f81f7;
            padding: 12px 0 4px 14px;
            margin: 18px 0;
        }
        .stButton > button, .stDownloadButton > button {
            border-radius: 8px !important;
            font-weight: 600 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main():
    st.set_page_config(
        page_title="Text-to-SQL AI Agent",
        page_icon="🗄️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_theme()

    if "history" not in st.session_state:
        st.session_state.history = []
    if "question_input" not in st.session_state:
        st.session_state.question_input = ""
    if "active_question" not in st.session_state:
        st.session_state.active_question = ""

    data = get_database_summary()
    if data is None:
        st.error("The sample database could not be created.")
        st.stop()

    render_sidebar(data)

    st.markdown(
        """
        <div class="app-header">
            <div class="app-title">🗄️ Text-to-SQL AI Agent</div>
            <div class="app-subtitle">Ask questions about the store database in plain English.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    render_metrics(data)

    st.markdown('<div class="query-box">', unsafe_allow_html=True)
    st.subheader("Ask a question")
    input_col, button_col = st.columns([5, 1])
    with input_col:
        question = st.text_input(
            "Question",
            key="question_input",
            placeholder="Show all customers from New York who spent more than 500",
            label_visibility="collapsed",
        )
    with button_col:
        ask_clicked = st.button("Ask", use_container_width=True)
        if ask_clicked and question.strip():
            st.session_state.active_question = question.strip()

    st.caption("Quick examples")
    example_cols = st.columns(2)
    for index, example in enumerate(EXAMPLES):
        with example_cols[index % 2]:
            st.button(
                example,
                key=f"example_{index}",
                use_container_width=True,
                on_click=set_active_question,
                args=(example,),
            )
    st.markdown("</div>", unsafe_allow_html=True)

    if ask_clicked and not st.session_state.question_input.strip():
        st.warning("Enter a question first.")
        st.stop()

    question = st.session_state.active_question.strip()
    if question:
        with st.spinner("Generating SQL..."):
            try:
                sql = validate_sql(generate_sql(question))
            except Exception as exc:
                st.error(str(exc))
                st.stop()

        save_history(question, sql)

        st.markdown('<div class="sql-box">', unsafe_allow_html=True)
        st.caption("Generated SQL")
        st.code(sql, language="sql")
        st.markdown("</div>", unsafe_allow_html=True)

        df, error = run_sql(sql)
        if error:
            st.error("Something went wrong. Try rephrasing your question.")
            st.info("Try rephrasing your question or choose a quick example.")
            st.stop()

        if df.empty:
            st.warning("The query ran successfully but returned no rows.")
            st.stop()

        st.subheader(f"Results ({len(df)} rows)")
        st.dataframe(df, use_container_width=True, hide_index=True)
        render_chart(df)

        st.download_button(
            label="Download CSV",
            data=df.to_csv(index=False),
            file_name="query_results.csv",
            mime="text/csv",
        )

    if st.session_state.history:
        st.divider()
        st.subheader("Query History")
        for index, item in enumerate(st.session_state.history):
            with st.expander(item["question"]):
                st.code(item["sql"], language="sql")
                st.button(
                    "Run again",
                    key=f"history_{index}",
                    on_click=set_active_question,
                    args=(item["question"],),
                )


if __name__ == "__main__":
    main()