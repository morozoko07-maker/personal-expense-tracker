"""Black, minimal look for the Personal Expense Tracker."""

import streamlit as st

INK, MUTED, LINE, RED = "#ededed", "#8a8a8a", "#222222", "#ff5a4e"
INCOME, EXPENSE = "#f5f5f5", RED

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');
html, body, [class*="st-"], .stMarkdown, button, input, textarea, select {{
  font-family: Inter, system-ui, -apple-system, "Segoe UI", sans-serif;
}}
[data-testid="stAppViewContainer"], [data-testid="stHeader"] {{ background: #0a0a0a; }}
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {{ display: none; }}
.block-container {{ max-width: 1200px; padding-top: 2.2rem; }}
h1, h2, h3 {{ font-weight: 500; letter-spacing: -0.02em; color: #fff; }}
h1 {{ font-weight: 300; font-size: clamp(2.2rem, 4.5vw, 3.4rem) !important; line-height: 1.05; }}
p, label, [data-testid="stCaptionContainer"] {{ color: {MUTED}; }}

/* sidebar */
[data-testid="stSidebar"] {{ background: #000; border-right: 1px solid {LINE}; }}
[data-testid="stSidebar"] h2 {{ font-size: 1.1rem; font-weight: 500; color: #fff; }}

/* square, hairline controls */
.stButton button, [data-testid="stFormSubmitButton"] button, .stDownloadButton button,
input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"],
[data-testid="stExpander"] details, [data-testid="stDataFrame"], [data-testid="stAlert"],
[data-testid="stForm"], .stProgress > div > div {{ border-radius: 0 !important; }}
[data-testid="stForm"], [data-testid="stExpander"] details {{ border: 1px solid {LINE}; background: transparent; }}
input, [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"] {{
  background: #111 !important; border-color: {LINE} !important;
}}
.stButton button, [data-testid="stFormSubmitButton"] button {{
  min-height: 44px; background: #f5f5f5; color: #000; border: 1px solid #f5f5f5; font-weight: 500;
}}
.stButton button p, [data-testid="stFormSubmitButton"] button p {{ color: #000; }}
.stButton button:hover, [data-testid="stFormSubmitButton"] button:hover {{ background: #000; color: #fff; }}
.stButton button:hover p, [data-testid="stFormSubmitButton"] button:hover p {{ color: #fff; }}
button:focus-visible {{ outline: 2px solid #fff !important; outline-offset: 3px; }}

/* figures */
[data-testid="stMetric"] {{ border-top: 1px solid {LINE}; padding-top: 14px; }}
[data-testid="stMetricLabel"] p {{ color: {MUTED}; font-size: .85rem; }}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{ font-weight: 300; font-size: clamp(1.8rem, 3.4vw, 2.6rem); color: #fff !important; }}

/* tabs */
[data-baseweb="tab-list"] {{ gap: 32px; border-bottom: 1px solid {LINE}; }}
[data-baseweb="tab"] {{ background: transparent; padding: 12px 0; font-weight: 500; }}
[data-baseweb="tab-highlight"] {{ background: #fff; height: 1px; }}
[data-testid="stAlert"] {{ background: #111; border: 1px solid {LINE}; }}
hr {{ border-color: {LINE}; }}
</style>
"""


def apply():
    st.html(CSS)
