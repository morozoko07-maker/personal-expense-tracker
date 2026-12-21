"""Student money toolkit: the everyday problems around tracking expenses.

Kept separate from database.py so the assessment's core schema (transactions)
stays exactly as specified. Every function takes db_path for testing.
"""

import calendar
import hashlib
import hmac
import os
import re
import sqlite3
from contextlib import closing
from datetime import date, timedelta

import pandas as pd

import database as db

DB_PATH = db.DB_PATH

DEFAULT_RULES = {
    "swiggy": "Food", "zomato": "Food", "canteen": "Food", "mess": "Food", "cafe": "Food",
    "restaurant": "Food", "chai": "Food", "blinkit": "Food", "zepto": "Food", "grocer": "Food",
    "uber": "Transport", "ola": "Transport", "rapido": "Transport", "metro": "Transport",
    "bus": "Transport", "petrol": "Transport", "auto": "Transport", "irctc": "Transport",
    "rent": "Rent", "pg ": "Rent", "hostel": "Rent",
    "fee": "Education", "book": "Education", "course": "Education", "udemy": "Education",
    "xerox": "Education", "stationery": "Education",
    "amazon": "Shopping", "flipkart": "Shopping", "myntra": "Shopping", "meesho": "Shopping",
    "netflix": "Entertainment", "spotify": "Entertainment", "prime": "Entertainment",
    "hotstar": "Entertainment", "movie": "Entertainment", "pvr": "Entertainment", "bookmyshow": "Entertainment",
    "pharma": "Health", "medic": "Health", "doctor": "Health", "hospital": "Health", "gym": "Health",
    "recharge": "Bills", "jio": "Bills", "airtel": "Bills", "electricity": "Bills", "wifi": "Bills",
    "broadband": "Bills",
    "salary": "Salary", "stipend": "Salary", "scholarship": "Scholarship",
    "pocket money": "Pocket Money", "from mom": "Pocket Money", "from dad": "Pocket Money",
    "freelance": "Freelance",
}


def init(db_path=DB_PATH):
    db.init_db(db_path)
    with closing(db.get_connection(db_path)) as conn, conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS category_budgets (
                category      TEXT PRIMARY KEY,
                monthly_limit REAL NOT NULL CHECK (monthly_limit >= 0)
            );
            CREATE TABLE IF NOT EXISTS bills (
                bill_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name         TEXT    NOT NULL,
                amount       REAL    NOT NULL CHECK (amount > 0),
                category     TEXT    NOT NULL,
                due_day      INTEGER NOT NULL CHECK (due_day BETWEEN 1 AND 31),
                payment_mode TEXT    NOT NULL,
                last_paid    TEXT,                 -- YYYY-MM of the last month paid
                active       INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS ious (
                iou_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                person      TEXT    NOT NULL,
                amount      REAL    NOT NULL,       -- > 0: they owe me, < 0: I owe them
                description TEXT    NOT NULL,
                iou_date    TEXT    NOT NULL,
                settled     INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS goals (
                goal_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                name     TEXT NOT NULL,
                target   REAL NOT NULL CHECK (target > 0),
                saved    REAL NOT NULL DEFAULT 0 CHECK (saved >= 0),
                deadline TEXT
            );
            CREATE TABLE IF NOT EXISTS rules (
                keyword  TEXT PRIMARY KEY,
                category TEXT NOT NULL
            );
            """
        )
        if conn.execute("SELECT COUNT(*) FROM rules").fetchone()[0] == 0:
            conn.executemany("INSERT INTO rules VALUES (?, ?)", DEFAULT_RULES.items())


def _q(sql, params=(), db_path=DB_PATH):
    with closing(db.get_connection(db_path)) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def _x(sql, params=(), db_path=DB_PATH):
    with closing(db.get_connection(db_path)) as conn, conn:
        return conn.execute(sql, params).lastrowid


def _iso(d):
    return d.isoformat() if isinstance(d, date) else str(d)


# ------------------------------------------------------------ editing & undo
def update_transaction(transaction_id, transaction_date, description, category, amount,
                       payment_mode, transaction_type, db_path=DB_PATH):
    errors = db.validate_transaction(description, category, amount, payment_mode, transaction_type)
    if errors:
        raise ValueError(" ".join(errors))
    _x("""UPDATE transactions SET transaction_date=?, description=?, category=?, amount=?,
          payment_mode=?, transaction_type=? WHERE transaction_id=?""",
       (_iso(transaction_date), description.strip(), category, float(amount), payment_mode,
        transaction_type, int(transaction_id)), db_path)


def delete_with_undo(transaction_id, db_path=DB_PATH):
    """Delete a transaction and return its row so it can be restored."""
    row = _q("SELECT * FROM transactions WHERE transaction_id = ?", (int(transaction_id),), db_path)
    db.delete_transaction(transaction_id, db_path)
    return row.iloc[0].to_dict() if len(row) else None


def restore_transaction(row, db_path=DB_PATH):
    _x("""INSERT INTO transactions (transaction_id, transaction_date, description, category, amount,
          payment_mode, transaction_type) VALUES (?, ?, ?, ?, ?, ?, ?)""",
       (int(row["transaction_id"]), row["transaction_date"], row["description"], row["category"],
        float(row["amount"]), row["payment_mode"], row["transaction_type"]), db_path)


def search_transactions(df, text="", start=None, end=None, modes=None):
    out = df
    if text:
        out = out[out["description"].str.contains(text, case=False, regex=False)
                  | out["category"].str.contains(text, case=False, regex=False)]
    if start:
        out = out[out["transaction_date"] >= pd.Timestamp(start)]
    if end:
        out = out[out["transaction_date"] <= pd.Timestamp(end)]
    if modes:
        out = out[out["payment_mode"].isin(modes)]
    return out


# ------------------------------------------------------------ auto-categorise & import
def get_rules(db_path=DB_PATH):
    return _q("SELECT keyword, category FROM rules ORDER BY category, keyword", db_path=db_path)


def save_rules(df, db_path=DB_PATH):
    valid = set(db.CATEGORIES["Income"] + db.CATEGORIES["Expense"])
    rows = [(str(k).strip().lower(), c) for k, c in zip(df["keyword"], df["category"])
            if str(k).strip() and c in valid]
    with closing(db.get_connection(db_path)) as conn, conn:
        conn.execute("DELETE FROM rules")
        conn.executemany("INSERT OR REPLACE INTO rules VALUES (?, ?)", rows)
    return len(rows)


def categorize(description, transaction_type, db_path=DB_PATH, rules=None):
    rules = get_rules(db_path) if rules is None else rules
    text = f" {str(description).lower()} "
    allowed = db.CATEGORIES[transaction_type]
    for kw, cat in sorted(zip(rules["keyword"], rules["category"]), key=lambda r: -len(r[0])):
        if kw in text and cat in allowed:
            return cat
    return "Other Income" if transaction_type == "Income" else "Other Expense"


def import_csv(df, default_mode="UPI", db_path=DB_PATH):
    """Import a bank/UPI statement export.

    Needs date, description and amount columns (names are matched loosely).
    Type comes from a type/credit-debit column, or the amount's sign
    (negative = expense). Category comes from a category column or the
    keyword rules. Rows already in the tracker are skipped.
    Returns (added, skipped_duplicates, errors)."""
    cols = {re.sub(r"[^a-z]", "", c.lower()): c for c in df.columns}
    pick = lambda *names: next((cols[n] for n in names if n in cols), None)
    c_date = pick("date", "transactiondate", "txndate", "valuedate")
    c_desc = pick("description", "narration", "details", "remarks", "particulars", "merchant")
    c_amt = pick("amount", "amt", "value")
    c_type = pick("type", "transactiontype", "drcr", "creditdebit")
    c_cat = pick("category")
    c_mode = pick("paymentmode", "mode")
    c_debit, c_credit = pick("debit", "withdrawal"), pick("credit", "deposit")
    if not c_date or not c_desc or not (c_amt or c_debit or c_credit):
        return 0, 0, ["Need date, description and amount (or debit/credit) columns."]
    existing = db.get_transactions(db_path=db_path)
    seen = {(d.date().isoformat(), s.strip().lower(), round(a, 2)) for d, s, a in
            zip(existing["transaction_date"], existing["description"], existing["amount"])}
    rules = get_rules(db_path)
    added = dup = 0
    errors = []
    for i, r in df.iterrows():
        try:
            d = pd.to_datetime(r[c_date], dayfirst=True).date()
            desc = str(r[c_desc]).strip()
            if c_amt:
                amt = float(str(r[c_amt]).replace(",", "").replace("₹", ""))
                ttype = None
            else:
                deb = pd.to_numeric(str(r[c_debit]).replace(",", ""), errors="coerce") if c_debit else None
                amt = float(deb) if deb == deb and deb else float(str(r[c_credit]).replace(",", ""))
                ttype = "Expense" if deb == deb and deb else "Income"
            if c_type and ttype is None:
                t = str(r[c_type]).strip().lower()
                ttype = "Income" if t in ("income", "credit", "cr", "c") else "Expense"
            if ttype is None:
                ttype = "Expense" if amt < 0 else "Income"
            amt = abs(round(amt, 2))
            if (d.isoformat(), desc.lower(), amt) in seen:
                dup += 1
                continue
            cat = str(r[c_cat]).strip() if c_cat and str(r[c_cat]).strip() in db.CATEGORIES[ttype] \
                else categorize(desc, ttype, rules=rules)
            mode = str(r[c_mode]).strip() if c_mode and str(r[c_mode]).strip() in db.PAYMENT_MODES else default_mode
            db.add_transaction(d, desc, cat, amt, mode, ttype, db_path)
            seen.add((d.isoformat(), desc.lower(), amt))
            added += 1
        except Exception as e:  # report the row, keep going
            errors.append(f"Row {i + 2}: {e}")
    return added, dup, errors


# ------------------------------------------------------------ budgets per category
def get_category_budgets(db_path=DB_PATH):
    return _q("SELECT category, monthly_limit FROM category_budgets ORDER BY category", db_path=db_path)


def set_category_budget(category, limit, db_path=DB_PATH):
    if category not in db.CATEGORIES["Expense"]:
        raise ValueError("Unknown expense category.")
    limit = float(limit)
    if limit < 0:
        raise ValueError("Limit cannot be negative.")
    if limit == 0:
        _x("DELETE FROM category_budgets WHERE category = ?", (category,), db_path)
    else:
        _x("INSERT INTO category_budgets VALUES (?, ?) ON CONFLICT(category) DO UPDATE "
           "SET monthly_limit = excluded.monthly_limit", (category, limit), db_path)


def month_spend_by_category(df, year, month):
    d = df["transaction_date"]
    m = df[(df["transaction_type"] == "Expense") & (d.dt.year == year) & (d.dt.month == month)]
    return m.groupby("category")["amount"].sum()


# ------------------------------------------------------------ bills & subscriptions
def add_bill(name, amount, category, due_day, payment_mode, db_path=DB_PATH):
    if not (name or "").strip():
        raise ValueError("Bill name cannot be empty.")
    if float(amount) <= 0:
        raise ValueError("Amount must be greater than zero.")
    if category not in db.CATEGORIES["Expense"] or payment_mode not in db.PAYMENT_MODES:
        raise ValueError("Invalid category or payment mode.")
    if not 1 <= int(due_day) <= 31:
        raise ValueError("Due day must be 1–31.")
    return _x("INSERT INTO bills (name, amount, category, due_day, payment_mode) VALUES (?,?,?,?,?)",
              (name.strip(), float(amount), category, int(due_day), payment_mode), db_path)


def _due_in(year, month, day):
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def bills_status(today=None, db_path=DB_PATH):
    """Each active bill with its next due date and whether this month is paid."""
    today = today or date.today()
    b = _q("SELECT * FROM bills WHERE active = 1 ORDER BY due_day", db_path=db_path)
    if b.empty:
        return b.assign(next_due=pd.Series(dtype="object"), paid_this_month=pd.Series(dtype=bool),
                        days_left=pd.Series(dtype=int))
    ym = f"{today:%Y-%m}"
    nxt = today.replace(day=1) + timedelta(days=32)
    b["paid_this_month"] = b["last_paid"] == ym
    b["next_due"] = [(_due_in(nxt.year, nxt.month, d) if paid else _due_in(today.year, today.month, d))
                     for d, paid in zip(b["due_day"], b["paid_this_month"])]
    b["days_left"] = [(d - today).days for d in b["next_due"]]
    return b.sort_values("next_due")


def pay_bill(bill_id, paid_on=None, db_path=DB_PATH):
    """Record the bill as an expense and mark this month paid."""
    paid_on = paid_on or date.today()
    b = _q("SELECT * FROM bills WHERE bill_id = ?", (int(bill_id),), db_path)
    if b.empty:
        raise ValueError("Bill not found.")
    b = b.iloc[0]
    if b["last_paid"] == f"{paid_on:%Y-%m}":
        raise ValueError(f"{b['name']} is already paid for {paid_on:%B}.")
    db.add_transaction(paid_on, b["name"], b["category"], b["amount"], b["payment_mode"], "Expense", db_path)
    _x("UPDATE bills SET last_paid = ? WHERE bill_id = ?", (f"{paid_on:%Y-%m}", int(bill_id)), db_path)


def delete_bill(bill_id, db_path=DB_PATH):
    _x("DELETE FROM bills WHERE bill_id = ?", (int(bill_id),), db_path)


# ------------------------------------------------------------ split & IOUs
def add_split(description, total, friends, include_me=True, paid_by_me=True, on=None, db_path=DB_PATH):
    """Split a bill equally. If I paid, each friend owes their share; if a friend
    paid (the first one listed), I owe them my share."""
    friends = [f.strip().title() for f in friends if f and f.strip()]
    if not friends:
        raise ValueError("Add at least one friend.")
    if len(set(friends)) != len(friends):
        raise ValueError("A friend is listed twice.")
    total = float(total)
    if total <= 0:
        raise ValueError("Amount must be greater than zero.")
    share = round(total / (len(friends) + (1 if include_me else 0)), 2)
    on = _iso(on or date.today())
    desc = (description or "").strip() or "Split bill"
    if paid_by_me:
        for f in friends:
            _x("INSERT INTO ious (person, amount, description, iou_date) VALUES (?,?,?,?)",
               (f, share, desc, on), db_path)
    else:
        if not include_me:
            raise ValueError("If a friend paid, you must be part of the split.")
        _x("INSERT INTO ious (person, amount, description, iou_date) VALUES (?,?,?,?)",
           (friends[0], -share, desc, on), db_path)
    return share


def add_iou(person, amount, they_owe_me, description, on=None, db_path=DB_PATH):
    person = (person or "").strip().title()
    if not person:
        raise ValueError("Name cannot be empty.")
    amount = float(amount)
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
    _x("INSERT INTO ious (person, amount, description, iou_date) VALUES (?,?,?,?)",
       (person, amount if they_owe_me else -amount, (description or "").strip() or "IOU",
        _iso(on or date.today())), db_path)


def iou_balances(db_path=DB_PATH):
    """Net per person over unsettled entries: > 0 they owe me, < 0 I owe them."""
    return _q("""SELECT person, ROUND(SUM(amount), 2) AS net, COUNT(*) AS items,
                        GROUP_CONCAT(description, ', ') AS what
                 FROM ious WHERE settled = 0 GROUP BY person
                 HAVING ABS(SUM(amount)) >= 0.01 ORDER BY net DESC""", db_path=db_path)


def settle(person, db_path=DB_PATH):
    _x("UPDATE ious SET settled = 1 WHERE person = ? AND settled = 0", (person,), db_path)


def reminder_text(person, net, what):
    if net > 0:
        return (f"Hey {person}, just a reminder: you owe me ₹{net:,.2f} ({what}). "
                f"UPI is fine whenever you get a chance. Thanks!")
    return f"Hey {person}, I owe you ₹{-net:,.2f} ({what}). Sending it over now."


# ------------------------------------------------------------ goals
def add_goal(name, target, deadline=None, db_path=DB_PATH):
    if not (name or "").strip():
        raise ValueError("Goal name cannot be empty.")
    if float(target) <= 0:
        raise ValueError("Target must be greater than zero.")
    return _x("INSERT INTO goals (name, target, deadline) VALUES (?,?,?)",
              (name.strip(), float(target), _iso(deadline) if deadline else None), db_path)


def add_to_goal(goal_id, amount, db_path=DB_PATH):
    amount = float(amount)
    g = _q("SELECT saved FROM goals WHERE goal_id = ?", (int(goal_id),), db_path)
    if g.empty:
        raise ValueError("Goal not found.")
    if g["saved"].iloc[0] + amount < 0:
        raise ValueError("Can't take out more than you've saved.")
    _x("UPDATE goals SET saved = saved + ? WHERE goal_id = ?", (amount, int(goal_id)), db_path)


def get_goals(today=None, db_path=DB_PATH):
    today = today or date.today()
    g = _q("SELECT * FROM goals ORDER BY deadline IS NULL, deadline", db_path=db_path)
    left = (g["target"] - g["saved"]).clip(lower=0)
    months = [max(1, (pd.Timestamp(d).year - today.year) * 12 + pd.Timestamp(d).month - today.month)
              if d else None for d in g["deadline"]]
    g["left"] = left
    g["per_month"] = [round(l / m, 2) if m else None for l, m in zip(left, months)]
    g["pct"] = (g["saved"] / g["target"]).clip(upper=1)
    return g


def delete_goal(goal_id, db_path=DB_PATH):
    _x("DELETE FROM goals WHERE goal_id = ?", (int(goal_id),), db_path)


# ------------------------------------------------------------ the numbers that matter
def month_snapshot(df, today=None, db_path=DB_PATH):
    """This month's spend, a projection, and how much is safe to spend per day."""
    today = today or date.today()
    days_in = calendar.monthrange(today.year, today.month)[1]
    days_left = days_in - today.day + 1
    spent = db.get_month_expenses(df, today.year, today.month)
    projected = spent / today.day * days_in if today.day else spent
    balance = db.get_summary(df)["balance"]
    bills = bills_status(today, db_path)
    unpaid = bills[(~bills["paid_this_month"]) & (bills["next_due"].map(lambda d: d.month) == today.month)] \
        if len(bills) else bills
    bills_left = float(unpaid["amount"].sum()) if len(unpaid) else 0.0
    budget = db.get_monthly_budget(db_path)
    pots = [balance - bills_left]
    if budget > 0:
        pots.append(budget - spent - bills_left)
    available = max(0.0, min(pots))
    return {"spent": spent, "projected": projected, "days_left": days_left, "bills_left": bills_left,
            "available": available, "per_day": available / days_left, "budget": budget,
            "limited_by": "budget" if budget > 0 and pots[-1] < pots[0] else "balance"}


def insights(df, today=None):
    """Plain-language findings about spending habits."""
    today = today or date.today()
    exp = df[df["transaction_type"] == "Expense"]
    out = []
    if exp.empty:
        return out
    this = month_spend_by_category(df, today.year, today.month)
    prev_m = today.replace(day=1) - timedelta(days=1)
    last = month_spend_by_category(df, prev_m.year, prev_m.month)
    if len(last):
        # compare the same number of days so a half-finished month isn't "down 50%"
        pace = today.day / calendar.monthrange(today.year, today.month)[1]
        for cat in this.index.union(last.index):
            a, b = this.get(cat, 0.0), last.get(cat, 0.0) * pace
            if b > 0 and a > b * 1.3 and a - b >= 300:
                out.append(("up", f"{cat} is running {a / b - 1:.0%} above last month's pace "
                                  f"(₹{a:,.0f} so far vs ₹{b:,.0f})."))
    wd = exp.assign(w=exp["transaction_date"].dt.day_name()).groupby("w")["amount"].sum()
    if len(wd) >= 3:
        top = wd.idxmax()
        out.append(("info", f"You spend the most on {top}s: ₹{wd.max():,.0f} in total."))
    small = exp[exp["amount"] <= 200]
    if len(small) >= 5 and small["amount"].sum() >= 500:
        out.append(("info", f"{len(small)} small expenses (₹200 or less) add up to "
                            f"₹{small['amount'].sum():,.0f}. Little things add up."))
    return out


# ------------------------------------------------------------ PIN lock
def _hash(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 200_000).hex()


def set_pin(pin, db_path=DB_PATH):
    if not re.fullmatch(r"\d{4,8}", pin or ""):
        raise ValueError("PIN must be 4 to 8 digits.")
    salt = os.urandom(16)
    for k, v in (("pin_salt", salt.hex()), ("pin_hash", _hash(pin, salt))):
        _x("INSERT INTO settings VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
           (k, v), db_path)


def has_pin(db_path=DB_PATH):
    return not _q("SELECT 1 FROM settings WHERE key = 'pin_hash'", db_path=db_path).empty


def check_pin(pin, db_path=DB_PATH):
    rows = dict(_q("SELECT key, value FROM settings WHERE key IN ('pin_hash','pin_salt')",
                   db_path=db_path).values)
    if "pin_hash" not in rows:
        return True
    return hmac.compare_digest(rows["pin_hash"], _hash(pin or "", bytes.fromhex(rows["pin_salt"])))


def clear_pin(db_path=DB_PATH):
    _x("DELETE FROM settings WHERE key IN ('pin_hash', 'pin_salt')", db_path=db_path)


def backup_bytes(db_path=DB_PATH):
    """A consistent copy of the database file, safe to take while the app runs."""
    import tempfile
    tmp = os.path.join(tempfile.mkdtemp(), "backup.db")
    with closing(sqlite3.connect(db_path)) as src, closing(sqlite3.connect(tmp)) as dst:
        src.backup(dst)
    with open(tmp, "rb") as f:
        return f.read()
