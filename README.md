# Text-to-SQL AI Agent

A Streamlit app that converts plain-English questions into SQLite queries for a sample store database.

## Features

- Natural language to SQL using Groq and Llama 3.3
- Built-in sample SQLite database
- Read-only SQL validation before execution
- Single-statement SQL guard, blocked unsafe SQLite functions, row limit, and query timeout
- Query results table, CSV export, and automatic charts
- Quick examples that work even without an API key

## Setup

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Add your Groq API key to `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Create or refresh the sample database:

```powershell
python database.py
```

Run the app:

```powershell
streamlit run app.py
```

Run the safety checks:

```powershell
python test_safety.py
```

## Deploying

Do not commit `.env`. Add the Groq key as a deployment secret instead.

For Streamlit Community Cloud, add this in app settings under **Secrets**:

```toml
GROQ_API_KEY = "your_new_groq_key_here"
```

The app reads the key from either local `.env` or hosted Streamlit secrets. If `store.db` is not uploaded, the app creates the sample database automatically on startup.

## Database

The app uses `store.db` with these tables:

- `customers`
- `sellers`
- `products`
- `orders`
- `reviews`

The database is opened in read-only mode from the app. Only one `SELECT` statement is allowed per request, unsafe SQLite functions are blocked, and generated result sets are capped.
