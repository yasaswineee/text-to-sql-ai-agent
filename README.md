# Text-to-SQL AI Agent

![Python](https://img.shields.io/badge/Python-3.11-blue?style=flat-square&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.x-red?style=flat-square&logo=streamlit)
![Groq](https://img.shields.io/badge/Groq-Llama_3.3-green?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-3-lightblue?style=flat-square&logo=sqlite)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)

A web app that takes plain-English questions and returns SQL query results from a real database — powered by Llama 3.3 70B running on Groq.

---

## What is this?

Most people can't write SQL. But everyone can ask:

- *"Which city has the most customers?"*
- *"Show me all electronics under $300"*
- *"Which seller has the highest rating?"*

This app takes those questions, generates valid SQL using Llama 3.3 70B, executes it against a SQLite database, and returns results — with charts and CSV export.

---

## Features

- Natural language to SQL via Llama 3.3 70B (Groq API)
- 5-table store database with 380+ records
- Multi-layer SQL injection protection
- Auto-generated bar, line, and pie charts from results
- CSV export for any query
- Query history (last 5 queries)
- 10 clickable example questions that work without an API key

---

## How it works
User types a question
↓
Llama 3.3 70B generates SQL
↓
SQL validation (injection check, SELECT only, single statement)
↓
Read-only SQLite execution (2s timeout, 500 row limit)
↓
Results shown as table + chart

---

## Database Schema

| Table | Columns |
|---|---|
| customers | id, name, email, city, spending |
| sellers | id, name, email, city, rating |
| products | id, name, category, price, stock, seller_id |
| orders | id, customer_id, product_id, quantity, total |
| reviews | id, customer_id, product_id, rating, comment |

---

## Security

- Read-only database connection
- Blocked SQL keywords (DROP, DELETE, INSERT, UPDATE, etc.)
- Blocked dangerous SQLite functions
- Single statement enforcement
- SQL comment stripping
- 2-second query timeout
- 500-row result cap
- API key stored in `.env` or Streamlit Secrets

---

## Setup

**1. Clone the repo**
```bash
git clone https://github.com/yasaswineee/text-to-sql-ai-agent.git
cd text-to-sql-ai-agent
```

**2. Create virtual environment**
```bash
python -m venv venv
venv\Scripts\activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Add your Groq API key**
```bash
copy .env.example .env
```
Open `.env` and add:
GROQ_API_KEY=your_groq_api_key_here
Get a free key at [console.groq.com](https://console.groq.com)

**5. Create the database**
```bash
python database.py
```

**6. Run the app**
```bash
streamlit run app.py
```

Open http://localhost:8501

---

## Deployment on Streamlit Cloud

1. Push to GitHub (never commit `.env`)
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub repo
4. Under App Settings → Secrets, add:
GROQ_API_KEY = "your_groq_api_key_here"
5. Deploy — the app auto-creates the database on first run

---

## Running Safety Tests

```bash
python test_safety.py
```

---

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Core language |
| Streamlit | Web UI |
| Groq API | LLM inference |
| Llama 3.3 70B | SQL generation |
| SQLite | Database |
| Pandas | Data processing |
| Plotly | Charts |
| python-dotenv | API key management |

---

## Project Structure
text-to-sql-ai-agent/
├── app.py              # Main Streamlit app
├── database.py         # Database setup
├── test_safety.py      # Safety tests
├── requirements.txt    # Dependencies
├── .env.example        # API key template
├── .gitignore
└── README.md

---

## Author

Built by Yasaswi — [GitHub](https://github.com/yasaswineee)