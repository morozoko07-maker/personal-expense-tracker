# Personal Expense Tracker

AI-assisted Skill Lab assessment: a Streamlit + SQLite app that helps students monitor monthly expenditure and understand their spending habits.

## Tech stack
Python · Streamlit · SQLite · Python virtual environment · VS Code · Git & GitHub

## Database
- Database: `expenses.db` (created automatically on first run)
- Table: `transactions`
  - `transaction_id`, `transaction_date`, `description`, `category`, `amount`, `payment_mode`, `transaction_type`

## Features
1. Add income and expense records
2. Validate transaction amounts (positive, ≤ 2 decimals, sane upper limit) and other fields
3. View transaction history
4. Filter transactions by category (and type)
5. Total income, total expenses and balance
6. Monthly and category-wise expense charts

### Additional feature (branch `feature/monthly-budget-alert`)
- Set a monthly expense budget (stored in a `settings` table)
- Progress bar of this month's spending, with a warning at 80% and an alert when exceeded

### Student money toolkit (branch `feature/student-money-toolkit`)
Built around the problems students actually hit when tracking money:

| Problem | Solution |
|---|---|
| Typos and wrong amounts | Edit any transaction inline; delete with undo |
| Logging every chai is tedious | Quick-add chips that learn your most frequent expenses; auto-detected categories |
| Typing in a whole month of UPI payments | Import a bank/UPI statement CSV: categories filled from keywords, duplicates skipped |
| Forgetting rent and recharges | Bills & subscriptions with due dates, "due soon" on the overview, one-click pay |
| Friends owe you for dinner | Split a bill, per-person balances, settle up, ready-to-send reminder message |
| "How much can I still spend?" | Safe-to-spend per day (balance, budget, bills still due, days left) and a month-end projection |
| One budget is too blunt | Per-category monthly limits |
| Saving for a laptop or a trip | Goals with the monthly amount needed to hit the deadline |
| Where does it all go? | Insights: categories running above last month's pace, weekday pattern, top spends |
| Hard to see the month at a glance | Overview with a balance hero, budget ring, spending-vs-pace chart, category bars, a daily spending calendar and goal rings |
| Shared hostel laptop | Optional PIN lock (stored as a salted PBKDF2 hash) |
| Losing data | One-click database backup and CSV export |

These live in `toolkit.py` with their own tables (`category_budgets`, `bills`, `ious`, `goals`, `rules`),
so the assessment's `transactions` table stays exactly as specified.

## Setup & run
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Credits
Opening film: "Aerial View Of Modern Building" (Panama City financial district) from [Pexels](https://www.pexels.com/video/aerial-view-of-modern-building-2314142/), free to use under the Pexels licence.

## Workflow followed
1. Requirement analysis
2. Database design
3. Virtual environment
4. Application generation (AI-assisted)
5. Run & test
6. Debug with AI
7. Additional feature (on a `feature/...` branch)
8. Commit & push to GitHub
