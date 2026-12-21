"""Personal Expense Tracker - Streamlit UI."""

from datetime import date
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import database as db
import theme
import toolkit as tk

st.set_page_config(page_title="Personal Expense Tracker", layout="wide")
tk.init()
theme.apply()

TODAY = date.today()
PAGES = ["Overview", "Transactions", "Budgets", "Bills", "Split & IOUs", "Goals", "Insights", "Settings"]
DEFAULT_PRESETS = [("Canteen", "Food", 60.0, "UPI"), ("Chai", "Food", 20.0, "Cash"),
                   ("Bus", "Transport", 30.0, "Cash"), ("Auto", "Transport", 80.0, "UPI"),
                   ("Xerox", "Education", 20.0, "Cash"), ("Recharge", "Bills", 299.0, "UPI")]


def rupees(x):
    return f"₹{x:,.2f}"


def flash(msg, kind="success"):
    st.session_state.flash = (kind, msg)


# ---------- optional PIN lock (shared hostel laptops) ----------
if tk.has_pin() and not st.session_state.get("unlocked"):
    st.title("Personal Expense Tracker")
    with st.form("unlock"):
        pin = st.text_input("Enter your PIN", type="password", max_chars=8)
        if st.form_submit_button("Unlock"):
            if tk.check_pin(pin):
                st.session_state.unlocked = True
                st.rerun()
            st.error("Wrong PIN.")
    st.caption("Forgot it? Delete expenses.db to start over, or restore a backup.")
    st.stop()

# Opening film, once per browser session: covers the window, then removes itself
if not st.session_state.get("intro_played"):
    st.session_state.intro_played = True
    st.iframe(Path(__file__).parent / "intro.html", height=1)

all_df = db.get_transactions()

# ---------- sidebar: navigation, quick add, full add form ----------
with st.sidebar:
    st.markdown("### Expense Tracker")
    start_page = st.query_params.get("page", "Overview")
    page = st.radio("Go to", PAGES, key="page", label_visibility="collapsed",
                    index=PAGES.index(start_page) if start_page in PAGES else 0)
    st.query_params["page"] = page
    st.divider()

    # Quick add: your most frequent expenses, one tap each
    st.markdown("**Quick add**")
    exp = all_df[all_df["transaction_type"] == "Expense"]
    freq = (exp.groupby(["description", "category", "amount", "payment_mode"]).size()
            .sort_values(ascending=False).head(6).reset_index().values.tolist())
    presets = [tuple(r[:4]) for r in freq if r[4] >= 2]
    presets += [p for p in DEFAULT_PRESETS if p[0] not in {q[0] for q in presets}]
    cols = st.columns(2)
    for i, (d, c, a, m) in enumerate(presets[:6]):
        if cols[i % 2].button(f"{d[:11]} ₹{a:,.0f}", key=f"qa{i}", width="stretch", help=f"{d} · {c} · {m}"):
            db.add_transaction(TODAY, d, c, a, m, "Expense")
            flash(f"Added {d} · {rupees(a)}")
            st.rerun()

    # ---------- Feature 1 & 2: add records with validation ----------
    st.markdown("**Add transaction**")
    t_type = st.radio("Type", db.TRANSACTION_TYPES, horizontal=True, index=1, key="t_type")
    with st.form("add_form", clear_on_submit=True):
        t_date = st.date_input("Date", value=TODAY, max_value=TODAY)
        desc = st.text_input("Description", placeholder="e.g. Swiggy dinner")
        cat = st.selectbox("Category", ["Auto-detect"] + db.CATEGORIES[t_type])
        amt = st.number_input("Amount (₹)", min_value=0.0, step=10.0, format="%.2f")
        mode = st.selectbox("Payment mode", db.PAYMENT_MODES)
        submitted = st.form_submit_button("Save", width="stretch")
    if submitted:
        category = tk.categorize(desc, t_type) if cat == "Auto-detect" else cat
        errors = db.validate_transaction(desc, category, amt, mode, t_type)
        if errors:
            for e in errors:
                st.error(e)
        else:
            db.add_transaction(t_date, desc, category, amt, mode, t_type)
            flash(f"{t_type} of {rupees(amt)} added under {category}.")
            st.rerun()

if "flash" in st.session_state:
    kind, msg = st.session_state.pop("flash")
    getattr(st, kind)(msg)

summary = db.get_summary(all_df)
snap = tk.month_snapshot(all_df, TODAY)


def budget_bar():
    """Enhancement: monthly budget alert."""
    budget = snap["budget"]
    if budget <= 0:
        return
    spent, used = snap["spent"], snap["spent"] / budget
    st.progress(min(used, 1.0), text=f"{TODAY:%B %Y} budget: {rupees(spent)} of {rupees(budget)} ({used:.0%}) used")
    if used >= 1:
        st.error(f"Over budget: you have spent {rupees(spent - budget)} more than this month's limit.")
    elif used >= 0.8:
        st.warning(f"Heads up: only {rupees(budget - spent)} left in this month's budget.")


# ====================================================================== Overview
if page == "Overview":
    st.title("Overview")
    st.caption(f"{TODAY:%A, %d %B %Y}")
    # ---------- Feature 5: totals ----------
    c1, c2, c3 = st.columns(3)
    c1.metric("Total income", rupees(summary["income"]))
    c2.metric("Total expenses", rupees(summary["expenses"]))
    c3.metric("Balance", rupees(summary["balance"]),
              delta="Surplus" if summary["balance"] >= 0 else "Deficit",
              delta_color="normal" if summary["balance"] >= 0 else "inverse")
    m1, m2, m3 = st.columns(3)
    m1.metric("Spent this month", rupees(snap["spent"]))
    m2.metric("Safe to spend per day", rupees(snap["per_day"]),
              help=f"{rupees(snap['available'])} available over {snap['days_left']} days left, after "
                   f"{rupees(snap['bills_left'])} of bills still due. Limited by your {snap['limited_by']}.")
    m3.metric("Projected this month", rupees(snap["projected"]),
              help="If you keep spending at this month's pace.")
    budget_bar()

    left, right = st.columns(2)
    with left:
        st.subheader("Due soon")
        bills = tk.bills_status(TODAY)
        due = bills[(~bills["paid_this_month"]) & (bills["days_left"] <= 7)] if len(bills) else bills
        if due.empty:
            st.caption("Nothing due in the next 7 days.")
        for b in due.itertuples():
            a, z = st.columns([3, 1])
            when = "overdue" if b.days_left < 0 else ("today" if b.days_left == 0 else f"in {b.days_left} days")
            a.write(f"**{b.name}** · {rupees(b.amount)} · due {b.next_due:%d %b} ({when})")
            if z.button("Pay", key=f"ov_pay{b.bill_id}"):
                tk.pay_bill(b.bill_id)
                flash(f"Paid {b.name}.")
                st.rerun()
        st.subheader("Friends")
        bal = tk.iou_balances()
        owed, owe = bal.loc[bal["net"] > 0, "net"].sum(), -bal.loc[bal["net"] < 0, "net"].sum()
        st.write(f"Owed to you **{rupees(owed)}** · You owe **{rupees(owe)}**")
    with right:
        st.subheader("Goals")
        goals = tk.get_goals(TODAY)
        if goals.empty:
            st.caption("No savings goals yet.")
        for g in goals.itertuples():
            st.progress(float(g.pct), text=f"{g.name}: {rupees(g.saved)} of {rupees(g.target)}")
        st.subheader("Recent")
        recent = all_df.head(5)
        if recent.empty:
            st.caption("No transactions yet. Use Quick add or the form in the sidebar.")
        for r in recent.itertuples():
            sign = "+" if r.transaction_type == "Income" else "−"
            st.write(f"{r.transaction_date:%d %b} · {r.description} · {r.category} · **{sign}{rupees(r.amount)}**")
    for kind, text in tk.insights(all_df, TODAY)[:2]:
        (st.warning if kind == "up" else st.info)(text)

# ================================================================== Transactions
elif page == "Transactions":
    st.title("Transactions")
    # ---------- Feature 3 & 4: history + filters ----------
    f1, f2, f3 = st.columns(3)
    type_filter = f1.selectbox("Filter by type", ["All"] + db.TRANSACTION_TYPES)
    cat_options = (db.CATEGORIES["Income"] + db.CATEGORIES["Expense"]
                   if type_filter == "All" else db.CATEGORIES[type_filter])
    cat_filter = f2.selectbox("Filter by category", ["All"] + cat_options)
    text = f3.text_input("Search", placeholder="Description or category")
    g1, g2, g3 = st.columns(3)
    start = g1.date_input("From", value=None)
    end = g2.date_input("To", value=None)
    modes = g3.multiselect("Payment mode", db.PAYMENT_MODES)

    df = tk.search_transactions(db.get_transactions(category=cat_filter, transaction_type=type_filter),
                                text, start, end, modes)
    if df.empty:
        st.info("No transactions found. Add one from the sidebar.")
    else:
        fs = db.get_summary(df)
        st.write(f"**{len(df)}** transactions · Income {rupees(fs['income'])} · Expenses {rupees(fs['expenses'])}")
        st.caption("Edit any cell to fix a mistake, tick rows to delete, then save.")
        edit = df.copy()
        edit["transaction_date"] = edit["transaction_date"].dt.date
        edit.insert(0, "delete", False)
        edited = st.data_editor(
            edit, hide_index=True, width="stretch", key="editor", disabled=["transaction_id"],
            column_config={
                "delete": st.column_config.CheckboxColumn("Delete", width="small"),
                "transaction_id": st.column_config.NumberColumn("ID", width="small"),
                "transaction_date": st.column_config.DateColumn("Date", max_value=TODAY),
                "description": "Description",
                "category": st.column_config.SelectboxColumn(
                    "Category", options=db.CATEGORIES["Income"] + db.CATEGORIES["Expense"]),
                "amount": st.column_config.NumberColumn("Amount", format="₹%.2f", min_value=0.01),
                "payment_mode": st.column_config.SelectboxColumn("Payment Mode", options=db.PAYMENT_MODES),
                "transaction_type": st.column_config.SelectboxColumn("Type", options=db.TRANSACTION_TYPES),
            })
        s1, s2, s3 = st.columns(3)
        if s1.button("Save changes", type="primary", width="stretch"):
            errors, changed, removed = [], 0, []
            for (_, old), (_, new) in zip(edit.iterrows(), edited.iterrows()):
                if new["delete"]:
                    removed.append(tk.delete_with_undo(new["transaction_id"]))
                    continue
                if any(old[c] != new[c] for c in edit.columns if c != "delete"):
                    try:
                        tk.update_transaction(new["transaction_id"], new["transaction_date"], new["description"],
                                              new["category"], new["amount"], new["payment_mode"],
                                              new["transaction_type"])
                        changed += 1
                    except ValueError as e:
                        errors.append(f"#{new['transaction_id']}: {e}")
            st.session_state.undo = [r for r in removed if r]
            for e in errors:
                st.error(e)
            if not errors:
                flash(f"Saved: {changed} edited, {len(removed)} deleted.")
                st.rerun()
        if st.session_state.get("undo") and s2.button(f"Undo delete ({len(st.session_state.undo)})",
                                                      width="stretch"):
            for r in st.session_state.pop("undo"):
                tk.restore_transaction(r)
            flash("Restored.")
            st.rerun()
        s3.download_button("Export CSV", df.to_csv(index=False), "transactions.csv", "text/csv",
                           width="stretch")

    with st.expander("Import a bank or UPI statement (CSV)"):
        st.caption("Needs date, description and amount columns (or debit/credit). Categories are filled in "
                   "automatically from keywords, and rows you already have are skipped.")
        up = st.file_uploader("CSV file", type="csv", label_visibility="collapsed")
        imode = st.selectbox("Payment mode for imported rows", db.PAYMENT_MODES, index=1)
        if up is not None and st.button("Import"):
            try:
                added, dup, errs = tk.import_csv(pd.read_csv(up), imode)
                flash(f"Imported {added} · skipped {dup} already in the tracker"
                      + (f" · {len(errs)} rows had problems" if errs else ""),
                      "warning" if errs else "success")
                st.session_state.import_errors = errs[:10]
                st.rerun()
            except Exception as e:
                st.error(f"Couldn't read that file: {e}")
        for e in st.session_state.pop("import_errors", []):
            st.caption(e)

# ======================================================================= Budgets
elif page == "Budgets":
    st.title("Budgets")
    budget_bar()
    st.subheader("Monthly limit")
    a, b = st.columns([2, 1])
    budget_in = a.number_input("Expense limit per month (₹, 0 = off)", min_value=0.0, step=500.0,
                               format="%.2f", value=db.get_monthly_budget())
    b.write("")
    if b.button("Save budget", width="stretch"):
        db.set_monthly_budget(budget_in)
        flash("Budget saved.")
        st.rerun()

    st.subheader("By category")
    spent = tk.month_spend_by_category(all_df, TODAY.year, TODAY.month)
    limits = dict(tk.get_category_budgets().values)
    table = pd.DataFrame({"category": db.CATEGORIES["Expense"],
                          "limit": [limits.get(c, 0.0) for c in db.CATEGORIES["Expense"]],
                          "spent": [spent.get(c, 0.0) for c in db.CATEGORIES["Expense"]]})
    edited = st.data_editor(table, hide_index=True, width="stretch", disabled=["category", "spent"],
                            key="cat_budgets", column_config={
                                "category": "Category",
                                "limit": st.column_config.NumberColumn("Monthly limit (0 = none)", format="₹%.0f",
                                                                       min_value=0, step=100),
                                "spent": st.column_config.NumberColumn(f"Spent in {TODAY:%B}", format="₹%.2f")})
    if st.button("Save category limits"):
        for c, lim in zip(edited["category"], edited["limit"]):
            tk.set_category_budget(c, lim or 0)
        flash("Category limits saved.")
        st.rerun()
    for c, lim in limits.items():
        s = spent.get(c, 0.0)
        st.progress(min(s / lim, 1.0), text=f"{c}: {rupees(s)} of {rupees(lim)}"
                    + (f" · over by {rupees(s - lim)}" if s > lim else ""))

# ========================================================================= Bills
elif page == "Bills":
    st.title("Bills and subscriptions")
    st.caption("Rent, recharges, subscriptions: anything that comes back every month.")
    bills = tk.bills_status(TODAY)
    if len(bills):
        st.metric("Committed every month", rupees(bills["amount"].sum()))
    for b in bills.itertuples():
        a, z, y = st.columns([4, 1, 1])
        status = (f"paid for {TODAY:%B} · next {b.next_due:%d %b}" if b.paid_this_month else
                  ("overdue" if b.days_left < 0 else f"due {b.next_due:%d %b} · in {b.days_left} days"))
        a.write(f"**{b.name}** · {rupees(b.amount)} · {b.category} · {b.payment_mode}  \n{status}")
        if not b.paid_this_month and z.button("Pay", key=f"pay{b.bill_id}", width="stretch"):
            tk.pay_bill(b.bill_id)
            flash(f"Paid {b.name}: recorded as an expense.")
            st.rerun()
        if y.button("Remove", key=f"rm{b.bill_id}", width="stretch"):
            tk.delete_bill(b.bill_id)
            st.rerun()
    with st.form("bill_form", clear_on_submit=True):
        st.markdown("**Add a bill**")
        a, b, c = st.columns(3)
        name = a.text_input("Name", placeholder="e.g. Hostel rent")
        amount = b.number_input("Amount (₹)", min_value=0.0, step=50.0)
        due_day = c.number_input("Due day of month", 1, 31, 1)
        d, e = st.columns(2)
        bcat = d.selectbox("Category", db.CATEGORIES["Expense"], index=db.CATEGORIES["Expense"].index("Bills"))
        bmode = e.selectbox("Payment mode", db.PAYMENT_MODES, index=1)
        if st.form_submit_button("Add bill"):
            try:
                tk.add_bill(name, amount, bcat, due_day, bmode)
                flash(f"Added {name}.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))

# ================================================================= Split & IOUs
elif page == "Split & IOUs":
    st.title("Split and IOUs")
    bal = tk.iou_balances()
    if bal.empty:
        st.caption("All square with everyone.")
    for r in bal.itertuples():
        a, z = st.columns([4, 1])
        line = (f"**{r.person}** owes you **{rupees(r.net)}**" if r.net > 0
                else f"You owe **{r.person}** **{rupees(-r.net)}**")
        a.write(f"{line}  \n{r.what}")
        if z.button("Settle up", key=f"settle{r.person}", width="stretch"):
            tk.settle(r.person)
            flash(f"Settled with {r.person}.")
            st.rerun()
        with a.expander("Reminder message"):
            st.code(tk.reminder_text(r.person, r.net, r.what), language=None, wrap_lines=True)

    left, right = st.columns(2)
    with left.form("split_form", clear_on_submit=True):
        st.markdown("**Split a bill equally**")
        sdesc = st.text_input("What for", placeholder="Dinner at Truffles")
        stotal = st.number_input("Total (₹)", min_value=0.0, step=50.0)
        sfriends = st.text_input("Friends, separated by commas", placeholder="Rahul, Priya")
        who = st.radio("Who paid?", ["I paid", "First friend paid"], horizontal=True)
        incl = st.checkbox("Include me in the split", value=True)
        if st.form_submit_button("Split"):
            try:
                share = tk.add_split(sdesc, stotal, sfriends.split(","), incl, who == "I paid")
                flash(f"Split done: {rupees(share)} each.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))
    with right.form("iou_form", clear_on_submit=True):
        st.markdown("**Lent or borrowed**")
        person = st.text_input("Name")
        iamt = st.number_input("Amount (₹)", min_value=0.0, step=10.0, key="iou_amt")
        direction = st.radio("Direction", ["I lent them", "I borrowed"], horizontal=True)
        idesc = st.text_input("Note", placeholder="Auto fare")
        if st.form_submit_button("Save"):
            try:
                tk.add_iou(person, iamt, direction == "I lent them", idesc)
                flash("Saved.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))

# ========================================================================= Goals
elif page == "Goals":
    st.title("Savings goals")
    goals = tk.get_goals(TODAY)
    for g in goals.itertuples():
        st.markdown(f"**{g.name}**")
        need = (f" · save {rupees(g.per_month)} a month to reach it by "
                f"{pd.Timestamp(g.deadline):%B %Y}" if g.per_month and g.left > 0 else "")
        st.progress(float(g.pct), text=f"{rupees(g.saved)} of {rupees(g.target)} ({g.pct:.0%}){need}"
                    + (" · reached" if g.left <= 0 else ""))
        a, b, c = st.columns([2, 1, 1])
        amt = a.number_input("Amount", min_value=0.0, step=100.0, key=f"g{g.goal_id}",
                             label_visibility="collapsed")
        if b.button("Add", key=f"ga{g.goal_id}", width="stretch"):
            tk.add_to_goal(g.goal_id, amt)
            st.rerun()
        if c.button("Withdraw", key=f"gw{g.goal_id}", width="stretch"):
            try:
                tk.add_to_goal(g.goal_id, -amt)
                st.rerun()
            except ValueError as err:
                st.error(str(err))
    with st.form("goal_form", clear_on_submit=True):
        st.markdown("**New goal**")
        a, b, c = st.columns(3)
        gname = a.text_input("Saving for", placeholder="Laptop")
        gtarget = b.number_input("Target (₹)", min_value=0.0, step=1000.0)
        gdead = c.date_input("By (optional)", value=None, min_value=TODAY)
        if st.form_submit_button("Create goal"):
            try:
                tk.add_goal(gname, gtarget, gdead)
                flash(f"Goal created: {gname}.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))

# ====================================================================== Insights
elif page == "Insights":
    st.title("Insights")
    if all_df.empty:
        st.info("Add some transactions to see insights.")
    else:
        for kind, text in tk.insights(all_df, TODAY):
            (st.warning if kind == "up" else st.info)(text)
        # ---------- Feature 6: monthly & category-wise charts ----------
        st.subheader("Monthly income vs expenses")
        monthly = (all_df.assign(month=all_df["transaction_date"].dt.to_period("M").astype(str))
                   .pivot_table(index="month", columns="transaction_type", values="amount",
                                aggfunc="sum", fill_value=0)
                   .reindex(columns=db.TRANSACTION_TYPES, fill_value=0))
        st.bar_chart(monthly, stack=False, color=[theme.INCOME, theme.EXPENSE])
        expenses = all_df[all_df["transaction_type"] == "Expense"]
        if not expenses.empty:
            st.subheader("Category-wise expenses")
            by_cat = expenses.groupby("category")["amount"].sum().sort_values(ascending=False).rename("Amount")
            left, right = st.columns([2, 1])
            left.altair_chart(
                alt.Chart(by_cat.reset_index()).mark_bar(color=theme.INCOME).encode(
                    x=alt.X("Amount:Q", title="Amount (₹)"), y=alt.Y("category:N", sort="-x", title=None),
                    tooltip=["category", alt.Tooltip("Amount:Q", format=",.2f")]), width="stretch")
            right.dataframe(pd.DataFrame({"Category": by_cat.index, "Amount": by_cat.values,
                                          "Share": ((by_cat / by_cat.sum() * 100).round(1).astype(str) + "%").values}),
                            hide_index=True, width="stretch",
                            column_config={"Amount": st.column_config.NumberColumn(format="₹%.2f")})

            st.subheader("This month vs last month")
            prev = TODAY.replace(day=1) - pd.Timedelta(days=1)
            comp = pd.DataFrame({f"{TODAY:%B}": tk.month_spend_by_category(all_df, TODAY.year, TODAY.month),
                                 f"{prev:%B}": tk.month_spend_by_category(all_df, prev.year, prev.month)}).fillna(0)
            if len(comp):
                st.bar_chart(comp, stack=False, horizontal=True, color=[theme.INCOME, "#6b6b6b"])

            a, b = st.columns(2)
            with a:
                st.subheader("By day of week")
                order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                wd = (expenses.assign(day=expenses["transaction_date"].dt.day_name())
                      .groupby("day")["amount"].sum().reindex(order, fill_value=0))
                st.altair_chart(alt.Chart(wd.rename("Amount").reset_index()).mark_bar(color=theme.INCOME).encode(
                    x=alt.X("day:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, labelExpr="slice(datum.label,0,3)")),
                    y=alt.Y("Amount:Q", title="₹")), width="stretch")
            with b:
                st.subheader("Where it goes")
                top = (expenses.groupby("description")["amount"].agg(["sum", "count"])
                       .sort_values("sum", ascending=False).head(8).reset_index())
                st.dataframe(top, hide_index=True, width="stretch", column_config={
                    "description": "Description", "sum": st.column_config.NumberColumn("Total", format="₹%.0f"),
                    "count": "Times"})
            st.subheader("Biggest expenses")
            big = expenses.nlargest(5, "amount")[["transaction_date", "description", "category", "amount"]]
            big["transaction_date"] = big["transaction_date"].dt.date
            st.dataframe(big, hide_index=True, width="stretch", column_config={
                "transaction_date": "Date", "description": "Description", "category": "Category",
                "amount": st.column_config.NumberColumn("Amount", format="₹%.2f")})

# ====================================================================== Settings
elif page == "Settings":
    st.title("Settings")
    st.subheader("PIN lock")
    st.caption("Useful on a shared or hostel laptop. The PIN is stored hashed, never in plain text.")
    if tk.has_pin():
        if st.button("Remove PIN"):
            tk.clear_pin()
            flash("PIN removed.")
            st.rerun()
    else:
        with st.form("pin_form", clear_on_submit=True):
            p1 = st.text_input("New PIN (4–8 digits)", type="password", max_chars=8)
            p2 = st.text_input("Repeat PIN", type="password", max_chars=8)
            if st.form_submit_button("Set PIN"):
                if p1 != p2:
                    st.error("PINs don't match.")
                else:
                    try:
                        tk.set_pin(p1)
                        st.session_state.unlocked = True
                        flash("PIN set. You'll need it next time you open the app.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))

    st.subheader("Auto-categorise rules")
    st.caption("When a description contains a keyword, it gets that category. Used by Auto-detect and CSV import.")
    rules = st.data_editor(tk.get_rules(), num_rows="dynamic", hide_index=True, width="stretch", key="rules",
                           column_config={"keyword": "Keyword",
                                          "category": st.column_config.SelectboxColumn(
                                              "Category", options=db.CATEGORIES["Income"] + db.CATEGORIES["Expense"])})
    if st.button("Save rules"):
        flash(f"Saved {tk.save_rules(rules)} rules.")
        st.rerun()

    st.subheader("Backup")
    a, b = st.columns(2)
    a.download_button("Download backup (.db)", tk.backup_bytes(), f"expenses-backup-{TODAY}.db",
                      "application/octet-stream", width="stretch")
    b.download_button("Export all transactions (CSV)", all_df.to_csv(index=False), "transactions.csv",
                      "text/csv", width="stretch")
