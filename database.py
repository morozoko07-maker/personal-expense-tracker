"""SQLite data layer for the Personal Expense Tracker (expenses.db / transactions)."""

import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "expenses.db"

TRANSACTION_TYPES = ["Income", "Expense"]
PAYMENT_MODES = ["Cash", "UPI", "Debit Card", "Credit Card", "Net Banking"]
CATEGORIES = {
    "Income": ["Pocket Money", "Salary", "Scholarship", "Freelance", "Other Income"],
    "Expense": ["Food", "Transport", "Rent", "Education", "Shopping",
                "Entertainment", "Health", "Bills", "Other Expense"],
}


def get_connection(db_path=DB_PATH):
    return sqlite3.connect(db_path)


def init_db(db_path=DB_PATH):
    with closing(get_connection(db_path)) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_date TEXT    NOT NULL,
                description      TEXT    NOT NULL,
                category         TEXT    NOT NULL,
                amount           REAL    NOT NULL CHECK (amount > 0),
                payment_mode     TEXT    NOT NULL,
                transaction_type TEXT    NOT NULL
                                 CHECK (transaction_type IN ('Income', 'Expense'))
            )
            """
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )


def validate_transaction(description, category, amount, payment_mode, transaction_type):
    """Return a list of validation errors (empty if the record is valid)."""
    errors = []
    if not description or not description.strip():
        errors.append("Description cannot be empty.")
    if transaction_type not in TRANSACTION_TYPES:
        errors.append("Transaction type must be Income or Expense.")
    elif category not in CATEGORIES[transaction_type]:
        errors.append(f"Invalid category for {transaction_type}.")
    if payment_mode not in PAYMENT_MODES:
        errors.append("Invalid payment mode.")
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        errors.append("Amount must be a number.")
    else:
        if amount <= 0:
            errors.append("Amount must be greater than zero.")
        elif amount > 10_000_000:
            errors.append("Amount is unrealistically large (max 1,00,00,000).")
        elif round(amount, 2) != amount:
            errors.append("Amount can have at most 2 decimal places.")
    return errors


def add_transaction(transaction_date, description, category, amount,
                    payment_mode, transaction_type, db_path=DB_PATH):
    errors = validate_transaction(description, category, amount, payment_mode, transaction_type)
    if errors:
        raise ValueError(" ".join(errors))
    if isinstance(transaction_date, date):
        transaction_date = transaction_date.isoformat()
    with closing(get_connection(db_path)) as conn, conn:
        cur = conn.execute(
            """INSERT INTO transactions
               (transaction_date, description, category, amount, payment_mode, transaction_type)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (transaction_date, description.strip(), category, float(amount),
             payment_mode, transaction_type),
        )
        return cur.lastrowid


def delete_transaction(transaction_id, db_path=DB_PATH):
    with closing(get_connection(db_path)) as conn, conn:
        conn.execute("DELETE FROM transactions WHERE transaction_id = ?", (int(transaction_id),))


def get_transactions(category=None, transaction_type=None, db_path=DB_PATH):
    query = "SELECT * FROM transactions WHERE 1=1"
    params = []
    if category and category != "All":
        query += " AND category = ?"
        params.append(category)
    if transaction_type and transaction_type != "All":
        query += " AND transaction_type = ?"
        params.append(transaction_type)
    query += " ORDER BY transaction_date DESC, transaction_id DESC"
    with closing(get_connection(db_path)) as conn:
        df = pd.read_sql_query(query, conn, params=params)
    df["transaction_date"] = pd.to_datetime(df["transaction_date"])
    return df


def get_summary(df):
    """Total income, total expenses and balance for a transactions DataFrame."""
    income = float(df.loc[df["transaction_type"] == "Income", "amount"].sum())
    expenses = float(df.loc[df["transaction_type"] == "Expense", "amount"].sum())
    return {"income": income, "expenses": expenses, "balance": income - expenses}


def get_monthly_budget(db_path=DB_PATH):
    """Monthly expense budget in rupees, or 0 if none is set."""
    with closing(get_connection(db_path)) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'monthly_budget'").fetchone()
    return float(row[0]) if row else 0.0


def set_monthly_budget(amount, db_path=DB_PATH):
    amount = float(amount)
    if amount < 0:
        raise ValueError("Budget cannot be negative.")
    with closing(get_connection(db_path)) as conn, conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES ('monthly_budget', ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (str(amount),),
        )


def get_month_expenses(df, year, month):
    """Total expenses in the given month for a transactions DataFrame."""
    d = df["transaction_date"]
    mask = (df["transaction_type"] == "Expense") & (d.dt.year == year) & (d.dt.month == month)
    return float(df.loc[mask, "amount"].sum())
