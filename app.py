"""Personal Expense Tracker - Streamlit UI."""

from datetime import date
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import database as db
import theme

st.set_page_config(page_title="Personal Expense Tracker", layout="wide")
db.init_db()
theme.apply()

# Opening film, once per browser session: covers the window, then removes itself
if not st.session_state.get("intro_played"):
    st.session_state.intro_played = True
    st.iframe(Path(__file__).parent / "intro.html", height=1)


def rupees(x):
    return f"₹{x:,.2f}"


st.title("Personal Expense Tracker")
st.caption("Track your income and expenses, and understand your spending habits.")

# ---------- Feature 1 & 2: Add records with validation ----------
with st.sidebar:
    st.header("Add transaction")
    t_type = st.radio("Type", db.TRANSACTION_TYPES, horizontal=True, index=1)
    with st.form("add_form", clear_on_submit=True):
        t_date = st.date_input("Date", value=date.today(), max_value=date.today())
        desc = st.text_input("Description", placeholder="e.g. Lunch at canteen")
        cat = st.selectbox("Category", db.CATEGORIES[t_type])
        amt = st.number_input("Amount (₹)", min_value=0.0, step=10.0, format="%.2f")
        mode = st.selectbox("Payment mode", db.PAYMENT_MODES)
        submitted = st.form_submit_button("Save", width="stretch")

    if submitted:
        errors = db.validate_transaction(desc, cat, amt, mode, t_type)
        if errors:
            for e in errors:
                st.error(e)
        else:
            db.add_transaction(t_date, desc, cat, amt, mode, t_type)
            st.success(f"{t_type} of {rupees(amt)} added.")

    st.divider()
    st.header("Monthly budget")
    budget_in = st.number_input("Expense limit per month (₹, 0 = off)", min_value=0.0,
                                step=500.0, format="%.2f", value=db.get_monthly_budget())
    if st.button("Save budget", width="stretch"):
        db.set_monthly_budget(budget_in)
        st.success("Budget saved.")

all_df = db.get_transactions()

# ---------- Feature 5: Totals ----------
summary = db.get_summary(all_df)
c1, c2, c3 = st.columns(3)
c1.metric("Total income", rupees(summary["income"]))
c2.metric("Total expenses", rupees(summary["expenses"]))
c3.metric("Balance", rupees(summary["balance"]),
          delta="Surplus" if summary["balance"] >= 0 else "Deficit",
          delta_color="normal" if summary["balance"] >= 0 else "inverse")

# ---------- Enhancement: monthly budget alert ----------
budget = db.get_monthly_budget()
if budget > 0:
    today = date.today()
    spent = db.get_month_expenses(all_df, today.year, today.month)
    used = spent / budget
    st.progress(min(used, 1.0),
                text=f"{today:%B %Y} budget: {rupees(spent)} of {rupees(budget)} "
                     f"({used:.0%}) used")
    if used >= 1:
        st.error(f"Over budget: you have spent {rupees(spent - budget)} more than this month's limit.")
    elif used >= 0.8:
        st.warning(f"Heads up: only {rupees(budget - spent)} left in this month's budget.")

tab_history, tab_charts = st.tabs(["Transaction history", "Charts"])

# ---------- Feature 3 & 4: History + category filter ----------
with tab_history:
    f1, f2 = st.columns(2)
    type_filter = f1.selectbox("Filter by type", ["All"] + db.TRANSACTION_TYPES)
    cat_options = (db.CATEGORIES["Income"] + db.CATEGORIES["Expense"]
                   if type_filter == "All" else db.CATEGORIES[type_filter])
    cat_filter = f2.selectbox("Filter by category", ["All"] + cat_options)

    df = db.get_transactions(category=cat_filter, transaction_type=type_filter)
    if df.empty:
        st.info("No transactions found. Add one from the sidebar.")
    else:
        fs = db.get_summary(df)
        st.write(f"**{len(df)}** transactions · Income {rupees(fs['income'])} · "
                 f"Expenses {rupees(fs['expenses'])}")
        show = df.copy()
        show["transaction_date"] = show["transaction_date"].dt.date
        st.dataframe(
            show,
            hide_index=True,
            width="stretch",
            column_config={
                "transaction_id": "ID",
                "transaction_date": "Date",
                "description": "Description",
                "category": "Category",
                "amount": st.column_config.NumberColumn("Amount", format="₹%.2f"),
                "payment_mode": "Payment Mode",
                "transaction_type": "Type",
            },
        )
        with st.expander("Delete a transaction"):
            del_id = st.selectbox(
                "Transaction",
                df["transaction_id"],
                format_func=lambda i: (lambda r: f"#{i} · {r.transaction_date.date()} · "
                                       f"{r.description} · {rupees(r.amount)}")(
                    df.loc[df["transaction_id"] == i].iloc[0]),
            )
            if st.button("Delete", type="primary"):
                db.delete_transaction(del_id)
                st.rerun()

# ---------- Feature 6: Monthly & category-wise charts ----------
with tab_charts:
    expenses = all_df[all_df["transaction_type"] == "Expense"]
    if all_df.empty:
        st.info("Add some transactions to see charts.")
    else:
        st.subheader("Monthly income vs expenses")
        monthly = (all_df.assign(month=all_df["transaction_date"].dt.to_period("M").astype(str))
                   .pivot_table(index="month", columns="transaction_type",
                                values="amount", aggfunc="sum", fill_value=0)
                   .reindex(columns=db.TRANSACTION_TYPES, fill_value=0))
        st.bar_chart(monthly, stack=False, color=[theme.INCOME, theme.EXPENSE])

        if expenses.empty:
            st.info("No expenses recorded yet.")
        else:
            st.subheader("Category-wise expenses")
            by_cat = (expenses.groupby("category")["amount"].sum()
                      .sort_values(ascending=False).rename("Amount"))
            left, right = st.columns([2, 1])
            chart = (alt.Chart(by_cat.reset_index())
                     .mark_bar(color=theme.INCOME)
                     .encode(x=alt.X("Amount:Q", title="Amount (₹)"),
                             y=alt.Y("category:N", sort="-x", title=None),
                             tooltip=["category", alt.Tooltip("Amount:Q", format=",.2f")]))
            left.altair_chart(chart, width="stretch")
            right.dataframe(
                pd.DataFrame({"Category": by_cat.index, "Amount": by_cat.values,
                              "Share": ((by_cat / by_cat.sum() * 100).round(1).astype(str) + "%").values}),
                hide_index=True,
                width="stretch",
                column_config={"Amount": st.column_config.NumberColumn(format="₹%.2f")},
            )
