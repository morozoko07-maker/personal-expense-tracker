"""Visual theme for the Personal Expense Tracker.

Deep green ground, lime-white figures, coral only for trouble. Square-edged
controls. The header band draws the running balance as its background.
"""

import base64
from html import escape

import streamlit as st

GREEN, LIME, CORAL, INK = "#00463c", "#e6f5c8", "#ff6f59", "#10201c"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="st-"], .stMarkdown, button, input, textarea, select {{
  font-family: Inter, system-ui, -apple-system, "Segoe UI", sans-serif;
}}
h1, h2, h3, .hero h1 {{ font-family: "Inter Tight", Inter, system-ui, sans-serif; letter-spacing: -0.01em; }}
[data-testid="stAppViewContainer"] > .main {{ background: #fff; }}
[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.2rem; max-width: 1240px; }}

/* square, quiet controls: no pills, no bubbles */
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button,
input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"],
[data-testid="stExpander"] details, [data-testid="stDataFrame"], [data-testid="stAlert"],
[data-testid="stForm"], .stProgress > div > div {{ border-radius: 3px !important; }}
.stButton button, [data-testid="stFormSubmitButton"] button {{
  background: {GREEN}; color: #fff; border: 0; font-weight: 600; min-height: 44px;
}}
.stButton button:hover, [data-testid="stFormSubmitButton"] button:hover {{ background: #00332c; color: {LIME}; }}
.stButton button:focus-visible, [data-testid="stFormSubmitButton"] button:focus-visible {{
  outline: 3px solid {CORAL}; outline-offset: 2px;
}}

/* sidebar: the green ledger */
[data-testid="stSidebar"] {{ background: {GREEN}; }}
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p, [data-testid="stSidebar"] [data-testid="stWidgetLabel"] * {{ color: {LIME}; }}
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {{ display: none; }}
[data-testid="stSidebar"] h2 {{ color: #fff; font-size: 1.35rem; }}
[data-testid="stSidebar"] [data-testid="stForm"] {{ border: 1px solid rgba(230,245,200,.25); background: rgba(0,0,0,.12); }}
[data-testid="stSidebar"] input, [data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="input"], [data-testid="stSidebar"] [data-baseweb="base-input"] {{
  background: #fff !important; color: {INK} !important;
}}
[data-testid="stSidebar"] [data-baseweb="select"] *, [data-testid="stSidebar"] input,
[data-testid="stSidebar"] [data-baseweb="input"] *, [data-testid="stSidebar"] [data-testid="stNumberInput"] button {{ color: {INK} !important; }}
[data-testid="stSidebar"] [data-testid="stNumberInput"] button {{ background: #fff; }}
[data-testid="stSidebar"] [data-testid="stNumberInput"] button svg {{ fill: {INK}; }}
[data-testid="stSidebar"] [data-testid="stAlert"] p {{ color: inherit; }}
[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button,
[data-testid="stSidebar"] .stButton button {{ background: {LIME}; color: {GREEN} !important; }}
[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button *,
[data-testid="stSidebar"] .stButton button * {{ color: {GREEN} !important; }}
[data-testid="stSidebar"] hr {{ border-color: rgba(230,245,200,.25); }}

/* tabs: ruled, not pills */
[data-baseweb="tab-list"] {{ gap: 28px; border-bottom: 1px solid #d9e2dc; }}
[data-baseweb="tab"] {{ font-weight: 600; font-size: 1rem; padding: 10px 0; }}
[data-baseweb="tab-highlight"] {{ background: {GREEN}; height: 3px; }}

/* hero band */
.hero {{ position: relative; overflow: hidden; background: {GREEN}; color: {LIME};
  margin: 0 0 28px; padding: clamp(24px, 4vw, 44px) clamp(18px, 3.5vw, 40px) 0; border-radius: 3px; }}
.hero {{ background-repeat: no-repeat; background-position: left bottom; background-size: 100% 52%; }}
.hero .k {{ font-size: .95rem; opacity: .8; margin: 0; }}
.hero h1 {{ color: #fff; font-size: clamp(2rem, 5vw, 3.25rem); line-height: 1.05; margin: 4px 0 6px; padding: 0; }}
.hero .lede {{ font-size: 1.05rem; max-width: 60ch; margin: 0 0 26px; color: {LIME}; }}
.hero .row {{ position: relative; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
  border-top: 1px solid rgba(230,245,200,.3); }}
.hero .row div {{ padding: 14px 0 18px; }}
.hero .row div + div {{ padding-left: 20px; border-left: 1px solid rgba(230,245,200,.3); }}
.hero .row span {{ display: block; font-size: .85rem; opacity: .8; }}
.hero .row b {{ font-family: "Inter Tight", Inter, sans-serif; font-size: clamp(1.25rem, 2.6vw, 1.9rem); color: #fff; }}
.hero .neg {{ color: {CORAL} !important; }}
@media (max-width: 600px) {{ .hero .row {{ grid-template-columns: minmax(0,1fr); }}
  .hero .row div + div {{ padding-left: 0; border-left: 0; border-top: 1px solid rgba(230,245,200,.3); }} }}
</style>
"""


def apply():
    st.html(CSS)


def _balance_path(df, w=1000, h=200):
    """SVG area + line of the running balance over time (oldest to newest)."""
    if df.empty:
        return "", ""
    d = df.sort_values(["transaction_date", "transaction_id"])
    signed = d["amount"].where(d["transaction_type"] == "Income", -d["amount"])
    bal = [0.0] + signed.cumsum().tolist()
    lo, hi = min(bal), max(bal)
    span = (hi - lo) or 1
    n = len(bal) - 1 or 1
    pts = [(i * w / n, h - 12 - (b - lo) / span * (h - 30)) for i, b in enumerate(bal)]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return line + f" L{w},{h} L0,{h} Z", line


def hero(df, summary, rupees):
    area, line = _balance_path(df)
    bal = summary["balance"]
    if df.empty:
        lede = "Add your first income or expense from the panel on the left."
    else:
        exp = df[df["transaction_type"] == "Expense"]
        top = exp.groupby("category")["amount"].sum().idxmax() if not exp.empty else None
        lede = (f"{len(df)} transactions recorded."
                + (f" Most of your money goes on {escape(top)}." if top else ""))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 200" preserveAspectRatio="none">'
           f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" stop-color="{LIME}" stop-opacity=".22"/>'
           f'<stop offset="1" stop-color="{LIME}" stop-opacity="0"/></linearGradient></defs>'
           f'<path d="{area}" fill="url(#g)"/>'
           f'<path d="{line}" fill="none" stroke="{LIME}" stroke-opacity=".55" stroke-width="2" '
           f'vector-effect="non-scaling-stroke"/></svg>')
    bg = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    st.html(f"""
<div class="hero" style="background-image:url('{bg}')">
  <p class="k">Personal Expense Tracker · current balance</p>
  <h1 class="{'neg' if bal < 0 else ''}">{rupees(bal)}</h1>
  <p class="lede">{lede}</p>
  <div class="row">
    <div><span>Total income</span><b>{rupees(summary['income'])}</b></div>
    <div><span>Total expenses</span><b>{rupees(summary['expenses'])}</b></div>
    <div><span>Balance</span><b class="{'neg' if bal < 0 else ''}">{'Surplus' if bal >= 0 else 'Deficit'}</b></div>
  </div>
</div>""")
