"""Visual building blocks for the inner UI: black, white and greys, Inter, hairlines.

Each function returns an HTML string (render with st.html) or an Altair chart."""

import calendar
from datetime import timedelta
from html import escape

import altair as alt
import pandas as pd

from theme import EXPENSE, LINE, MUTED

CSS = f"""
<style>
.w-hero {{ display: grid; grid-template-columns: 1fr auto; gap: 40px; align-items: center;
  border-top: 1px solid {LINE}; border-bottom: 1px solid {LINE}; padding: 26px 0; margin: 6px 0 18px; }}
.w-hero .lab {{ font-size: .78rem; letter-spacing: .12em; text-transform: uppercase; color: {MUTED}; }}
.w-hero .big {{ font-family: "Playfair Display", Georgia, serif; font-size: clamp(2.8rem, 6vw, 4.8rem);
  font-weight: 700; color: #fff; letter-spacing: -.01em; font-feature-settings: 'lnum' 1;
  line-height: 1.05; margin: 6px 0 14px; font-variant-numeric: tabular-nums; }}
.w-hero .flow {{ display: flex; gap: 34px; flex-wrap: wrap; }}
.w-hero .flow div {{ font-size: .82rem; color: {MUTED}; }}
.w-hero .flow b {{ display: block; color: #fff; font-weight: 400; font-size: 1.15rem; margin-top: 2px;
  font-variant-numeric: tabular-nums; }}
.w-hero .flow b.neg {{ color: {EXPENSE}; }}
.w-rg {{ position: relative; border-radius: 50%; flex: none; display: grid; place-items: center;
  background: conic-gradient(#f5f5f5 var(--p), #222 0); }}
.w-rg::before {{ content: ""; position: absolute; inset: var(--w); border-radius: 50%; background: #0a0a0a; }}
.w-rg span {{ position: relative; color: #fff; font-weight: 300; font-variant-numeric: tabular-nums; }}
.w-ring {{ display: flex; gap: 22px; align-items: center; }}
.w-ring .txt {{ font-size: .82rem; color: {MUTED}; line-height: 1.7; }}
.w-ring .txt b {{ color: #fff; font-weight: 500; }}

.w-card {{ border: 1px solid {LINE}; padding: 18px 20px; height: 100%; }}
.w-card h4 {{ font-size: .78rem !important; letter-spacing: .12em; text-transform: uppercase; color: {MUTED};
  font-weight: 500; margin: 0 0 14px; padding: 0 !important; }}

.w-cat {{ display: grid; grid-template-columns: 110px 1fr 86px 44px; gap: 12px; align-items: center;
  font-size: .86rem; padding: 7px 0; }}
.w-cat .n {{ color: #ededed; }}
.w-cat .t {{ height: 6px; background: #1a1a1a; }}
.w-cat .t i {{ display: block; height: 100%; background: #f5f5f5; }}
.w-cat .a {{ text-align: right; color: #fff; font-variant-numeric: tabular-nums; }}
.w-cat .p {{ text-align: right; color: {MUTED}; font-size: .78rem; }}

.w-tx {{ display: grid; grid-template-columns: 36px 1fr auto; gap: 14px; align-items: center;
  padding: 10px 0; border-bottom: 1px solid #161616; }}
.w-tx:last-child {{ border-bottom: 0; }}
.w-tx .ic {{ width: 36px; height: 36px; border: 1px solid #333; display: grid; place-items: center;
  font-size: .78rem; font-weight: 600; color: #fff; letter-spacing: .02em; }}
.w-tx .ic.in {{ background: #f5f5f5; color: #000; border-color: #f5f5f5; }}
.w-tx .d {{ color: #fff; font-size: .9rem; }}
.w-tx .m {{ color: {MUTED}; font-size: .76rem; margin-top: 2px; }}
.w-tx .amt {{ font-variant-numeric: tabular-nums; font-size: .92rem; color: #ededed; }}
.w-tx .amt.in {{ color: #fff; font-weight: 500; }}

.w-cal {{ display: grid; grid-auto-flow: column; grid-template-rows: repeat(7, 12px); gap: 3px; }}
.w-cal i {{ width: 12px; height: 12px; background: var(--s); display: block; }}
.w-cal i.fut {{ background: transparent; }}
.w-cal i.today {{ outline: 1px solid #fff; outline-offset: 1px; }}
.w-calwrap {{ display: flex; gap: 8px; }}
.w-calwrap .days {{ display: grid; grid-template-rows: repeat(7, 12px); gap: 3px; font-size: 9px; color: {MUTED}; }}
.w-leg {{ display: flex; gap: 3px; align-items: center; font-size: .72rem; color: {MUTED}; margin-top: 10px; }}
.w-leg i {{ width: 10px; height: 10px; display: block; background: var(--s); }}
.w-leg span {{ margin: 0 6px; }}

.w-goals {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 14px; }}
.w-goal {{ border: 1px solid {LINE}; padding: 18px; display: flex; gap: 16px; align-items: center; }}
.w-goal .nm {{ color: #fff; font-family: "Playfair Display", Georgia, serif; font-weight: 700; font-size: 1.15rem; }}
.w-goal .sub {{ color: {MUTED}; font-size: .78rem; line-height: 1.6; margin-top: 2px; }}

.w-sec {{ font-size: .78rem; letter-spacing: .12em; text-transform: uppercase; color: {MUTED};
  font-weight: 500; margin: 22px 0 8px; }}
.w-due {{ display: flex; justify-content: space-between; align-items: baseline; padding: 6px 0; }}
.w-due .dd {{ font-size: .72rem; letter-spacing: .1em; text-transform: uppercase; color: {MUTED}; }}
.w-due .dd.hot {{ color: #fff; font-weight: 600; }}
</style>
"""

SHADES = ["#151515", "#2e2e2e", "#555555", "#8c8c8c", "#c8c8c8", "#ffffff"]


def _r(x):
    return f"₹{x:,.0f}" if abs(x) >= 1000 else f"₹{x:,.2f}".replace(".00", "")


def ring(pct, size=104, stroke=6, label=None):
    """A thin progress ring drawn with a conic gradient (st.html strips inline SVG).
    pct may exceed 1; the ring is then full and the label shows the real figure."""
    shown = max(0.0, min(pct, 1.0)) * 100
    label = label if label is not None else f"{pct:.0%}"
    return (f'<div class="w-rg" style="width:{size}px;height:{size}px;--p:{shown:.1f}%;--w:{stroke}px">'
            f'<span style="font-size:{size * .2:.0f}px">{escape(label)}</span></div>')


def hero(summary, snap, today):
    budget, spent = snap["budget"], snap["spent"]
    if budget > 0:
        side = (f'<div class="w-ring">{ring(spent / budget)}<div class="txt">'
                f'<b>{_r(spent)}</b> of {_r(budget)}<br>spent in {today:%B}<br>'
                f'{"<b>over budget</b>" if spent > budget else f"<b>{_r(budget - spent)}</b> left"}</div></div>')
    else:
        side = (f'<div class="w-ring"><div class="txt"><b>{_r(spent)}</b> spent in {today:%B}<br>'
                f'Set a budget to see how much is left.</div></div>')
    bal = summary["balance"]
    return (f'<div class="w-hero"><div><div class="lab">Balance</div>'
            f'<div class="big">{"−" if bal < 0 else ""}₹{abs(bal):,.2f}</div><div class="flow">'
            f'<div>Total income<b>+{_r(summary["income"])}</b></div>'
            f'<div>Total expenses<b class="neg">−{_r(summary["expenses"])}</b></div>'
            f'<div>Safe per day<b>{_r(snap["per_day"])}</b></div>'
            f'<div>Projected {today:%b}<b>{_r(snap["projected"])}</b></div>'
            f'</div></div>{side}</div>')


def card(title, body):
    return f'<div class="w-card"><h4>{escape(title)}</h4>{body}</div>'


def category_rows(by_cat):
    """by_cat: Series category -> amount."""
    if by_cat.empty:
        return f'<div style="color:{MUTED};font-size:.86rem">No expenses this month yet.</div>'
    top, total = by_cat.max(), by_cat.sum()
    return "".join(
        f'<div class="w-cat"><span class="n">{escape(c)}</span><span class="t"><i style="width:{a / top * 100:.1f}%">'
        f'</i></span><span class="a">{_r(a)}</span><span class="p">{a / total:.0%}</span></div>'
        for c, a in by_cat.items())


def tx_rows(df):
    if df.empty:
        return f'<div style="color:{MUTED};font-size:.86rem">No transactions yet.</div>'
    out = []
    for r in df.itertuples():
        inc = r.transaction_type == "Income"
        mono = "".join(w[0] for w in r.category.split()[:2]).upper() if " " in r.category else r.category[:2]
        out.append(
            f'<div class="w-tx"><div class="ic{" in" if inc else ""}">{escape(mono)}</div>'
            f'<div><div class="d">{escape(r.description)}</div>'
            f'<div class="m">{escape(r.category)} · {r.transaction_date:%d %b} · {escape(r.payment_mode)}</div></div>'
            f'<div class="amt{" in" if inc else ""}">{"+" if inc else "−"}₹{r.amount:,.2f}</div></div>')
    return "".join(out)


def spend_calendar(df, today, weeks=17):
    """GitHub-style grid of daily spending: one square per day, darker = less."""
    exp = df[df["transaction_type"] == "Expense"]
    daily = exp.groupby(exp["transaction_date"].dt.date)["amount"].sum()
    end = today + timedelta(days=6 - today.weekday())          # Sunday of this week
    start = end - timedelta(days=7 * weeks - 1)
    nonzero = daily[daily > 0]
    cuts = nonzero.quantile([.25, .5, .75, .9]).tolist() if len(nonzero) >= 4 else [nonzero.max() or 1] * 4
    cells = []
    d = start
    while d <= end:
        v = daily.get(d, 0.0)
        lvl = 0 if v <= 0 else 1 + sum(v > c for c in cuts)
        cls = "fut" if d > today else ("today" if d == today else "")
        cells.append(f'<i class="{cls}" style="--s:{SHADES[min(lvl, 5)]}" '
                     f'title="{d:%a %d %b}: {"₹%s" % f"{v:,.0f}" if v else "nothing"}"></i>')
        d += timedelta(days=1)
    days = "".join(f"<span>{x}</span>" for x in ["M", "", "W", "", "F", "", "S"])
    legend = ('<div class="w-leg"><span>less</span>' + "".join(f'<i style="--s:{s}"></i>' for s in SHADES)
              + '<span>more</span></div>')
    return (f'<div class="w-calwrap"><div class="days">{days}</div><div class="w-cal">{"".join(cells)}</div></div>'
            + legend)


def pace_chart(df, today, budget):
    """This month's cumulative spending against an even budget pace."""
    last = calendar.monthrange(today.year, today.month)[1]
    exp = df[(df["transaction_type"] == "Expense") & (df["transaction_date"].dt.year == today.year)
             & (df["transaction_date"].dt.month == today.month)]
    by_day = exp.groupby(exp["transaction_date"].dt.day)["amount"].sum()
    days = list(range(1, today.day + 1))
    cum = pd.DataFrame({"day": days, "spent": by_day.reindex(days, fill_value=0).cumsum().values})
    base = alt.Chart(cum).encode(x=alt.X("day:Q", scale=alt.Scale(domain=[1, last]), title=None,
                                         axis=alt.Axis(values=[1, 8, 15, 22, last], format="d", grid=False)))
    layers = [
        base.mark_area(color="#f5f5f5", opacity=.08).encode(y=alt.Y("spent:Q", title=None)),
        base.mark_line(color="#f5f5f5", strokeWidth=2).encode(y="spent:Q",
                                                              tooltip=["day", alt.Tooltip("spent:Q", format=",.0f")]),
        alt.Chart(cum.tail(1)).mark_point(color="#fff", filled=True, size=50).encode(x="day:Q", y="spent:Q"),
    ]
    if budget > 0:
        pace = pd.DataFrame({"day": [1, last], "spent": [budget / last, budget]})
        layers.append(alt.Chart(pace).mark_line(color=MUTED, strokeDash=[4, 4], strokeWidth=1).encode(
            x="day:Q", y="spent:Q"))
        layers.append(alt.Chart(pd.DataFrame({"day": [last], "spent": [budget], "t": ["budget"]}))
                      .mark_text(color=MUTED, dx=-4, dy=-8, align="right", fontSize=11).encode(
                          x="day:Q", y="spent:Q", text="t:N"))
    return (alt.layer(*layers).properties(height=210)
            .configure_view(stroke=None).configure_axis(labelColor=MUTED, gridColor="#1a1a1a", domainColor="#222",
                                                        tickColor="#222", labelFont="Inter")
            .configure(background="transparent"))


def goal_cards(goals):
    out = []
    for g in goals.itertuples():
        need = (f"{_r(g.per_month)}/month to finish by {pd.Timestamp(g.deadline):%b %Y}"
                if g.per_month and g.left > 0 else ("reached" if g.left <= 0 else f"{_r(g.left)} to go"))
        out.append(f'<div class="w-goal">{ring(float(g.pct), size=76, stroke=5)}<div>'
                   f'<div class="nm">{escape(g.name)}</div>'
                   f'<div class="sub">{_r(g.saved)} of {_r(g.target)}<br>{need}</div></div></div>')
    return f'<div class="w-goals">{"".join(out)}</div>'
