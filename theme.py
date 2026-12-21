"""Black, minimal look for the Personal Expense Tracker."""

import streamlit as st

INK, MUTED, LINE, RED = "#ededed", "#8a8a8a", "#222222", "#ff5a4e"
INCOME, EXPENSE = "#f5f5f5", RED

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Playfair+Display:ital,wght@0,600;0,700;0,800;0,900;1,500&display=swap');
html, body, .stApp, .stMarkdown, p, label, input, textarea, select, button, h4, h5, h6,
[data-testid="stMarkdownContainer"], [data-testid="stMetricValue"], [data-baseweb] {{
  font-family: Inter, system-ui, -apple-system, "Segoe UI", sans-serif !important;
}}
[data-testid="stAppViewContainer"], [data-testid="stHeader"] {{ background: #0a0a0a; }}
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"] {{ display: none; }}
.block-container {{ max-width: 1200px; padding-top: 2.2rem; }}
/* headlines: an NYT-style serif (Playfair Display); everything else stays Inter */
h1, h2, h3, h1 *, h2 *, h3 * {{ font-family: "Playfair Display", Georgia, "Times New Roman", serif !important; }}
h1, h2, h3 {{ font-weight: 700; letter-spacing: -0.01em; color: #fff; font-feature-settings: 'lnum' 1; }}
h1 {{ font-weight: 800; font-size: clamp(2.4rem, 4.8vw, 3.6rem) !important; line-height: 1.05; }}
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
[data-testid="stAlert"] > div {{ background: #111 !important; border-left: 2px solid {MUTED}; border-radius: 0; }}
[data-testid="stAlert"] p {{ color: #ededed !important; }}
.stAlert:has([data-testid="stAlertContentWarning"]) > div {{ border-left-color: #fff; }}
.stAlert:has([data-testid="stAlertContentError"]) > div {{ border-left-color: {RED}; }}
.stAlert:has([data-testid="stAlertContentSuccess"]) > div {{ border-left-color: #fff; }}
hr {{ border-color: {LINE}; }}

/* sidebar navigation: a plain list, the current page marked with a white rule */
.st-key-page [role="radiogroup"] {{ gap: 2px; }}
.st-key-page [data-testid="stRadioOption"] {{ padding: 9px 12px; margin: 0; width: 100%; border-left: 2px solid transparent;
  cursor: pointer; }}
.st-key-page [data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) {{ display: none !important; }}
.st-key-page [data-testid="stRadioOption"] p {{ font-size: .98rem; color: {MUTED}; }}
.st-key-page [data-testid="stRadioOption"]:hover p {{ color: #fff; }}
.st-key-page [data-testid="stRadioOption"]:has(input:checked) {{ border-left-color: #fff; background: #111; }}
.st-key-page [data-testid="stRadioOption"]:has(input:checked) p {{ color: #fff; font-weight: 500; }}

/* quick-add chips: outlined, quieter than the main Save button */
[class*="st-key-qa"] button {{ background: transparent; border: 1px solid #333; min-height: 38px; }}
[class*="st-key-qa"] button {{ padding: 0 6px; }}
[class*="st-key-qa"] button p {{ color: {INK}; font-size: .78rem; white-space: nowrap; }}
[class*="st-key-qa"] button:hover {{ border-color: #fff; background: #111; }}

/* secondary buttons in the page body */
[data-testid="stMain"] .stButton button[kind="secondary"] {{ background: transparent; border: 1px solid #3a3a3a; }}
[data-testid="stMain"] .stButton button[kind="secondary"] p {{ color: {INK}; }}
[data-testid="stMain"] .stButton button[kind="secondary"]:hover {{ border-color: #fff; background: #111; }}
.stDownloadButton button {{ background: transparent; border: 1px solid #3a3a3a; min-height: 44px; }}
.stDownloadButton button:hover {{ border-color: #fff; }}
.stProgress > div > div > div > div {{ background: #f5f5f5; }}
[data-testid="stIconMaterial"] {{ font-family: "Material Symbols Rounded" !important; }}
</style>
"""


def apply():
    st.html(CSS)
