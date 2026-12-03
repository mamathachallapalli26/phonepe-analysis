"""
PhonePe Pulse - Digital Payments Analysis
Created by Challapalli Mamatha

Run with:
    pip install streamlit pandas plotly
    streamlit run app.py

Put the 6 CSV files (aggregated_*, map_*, top_*) in the same folder as app.py
(or in a sub-folder called "data"), OR upload them inside the app (sidebar > Upload CSV files).
Optional: put your dashboard screenshots in a folder called "images" named
    powerbi_*.png / tableau_*.png   (any .png/.jpg/.jpeg starting with those words)
or simply upload them inside the app on the dashboard pages.
"""

import glob
import json
import os
import urllib.request

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------------
# PAGE CONFIG
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="PhonePe Pulse | Challapalli Mamatha",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded",
)

PURPLE = "#5F259F"
DARK_PURPLE = "#3B0F6E"
LIGHT_BG = "#EEF1FB"
PALETTE = ["#5F259F", "#00B8A9", "#F6416C", "#FFB400", "#2D87BB", "#8E44AD",
           "#43A047", "#FF7043", "#6C757D", "#1B998B"]
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------------
# GLOBAL STYLE  (background colours, bigger fonts, sidebar navigation)
# ----------------------------------------------------------------------------
st.markdown(
    f"""
<style>
html, body, [class*="css"], .stMarkdown, .stMarkdown p, .stMarkdown li,
label, .stSelectbox, .stRadio, .stCaption, .stAlert {{
    font-size: 20px !important;
}}
.stApp {{
    background: linear-gradient(135deg, #EEF1FB 0%, #F6EFFF 50%, #E8F7F5 100%);
}}
.block-container {{ padding-top: 1.5rem; max-width: 1500px; }}

/* ---------- Sidebar navigation ---------- */
section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {DARK_PURPLE} 0%, {PURPLE} 100%);
    min-width: 330px !important;
}}
section[data-testid="stSidebar"] * {{ color: #FFFFFF !important; }}
section[data-testid="stSidebar"] .stRadio label {{
    font-size: 20px !important;
    padding: 9px 12px;
    border-radius: 10px;
    margin-bottom: 2px;
    width: 100%;
}}
section[data-testid="stSidebar"] .stRadio label:hover {{ background: rgba(255,255,255,0.18); }}
section[data-testid="stSidebar"] .stRadio label:has(input:checked) {{
    background: rgba(255,255,255,0.28);
    font-weight: 700;
}}
section[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,0.35); }}
.side-title {{ font-size: 26px; font-weight: 800; line-height: 1.2; }}
.side-sub {{ font-size: 16px; opacity: .9; }}

/* ---------- Headings ---------- */
h1 {{ font-size: 46px !important; color: {DARK_PURPLE}; }}
h2 {{ font-size: 36px !important; color: {DARK_PURPLE}; }}
h3 {{ font-size: 28px !important; color: {PURPLE}; }}

/* ---------- Banner + cards ---------- */
.banner {{
    background: linear-gradient(90deg, {DARK_PURPLE}, {PURPLE}, #8E44AD);
    color: #fff; padding: 22px 30px; border-radius: 16px; margin-bottom: 22px;
    box-shadow: 0 6px 18px rgba(95,37,159,.30);
}}
.banner h1 {{ color: #fff !important; margin: 0; font-size: 40px !important; }}
.banner p  {{ color: #E9DDFB; margin: 6px 0 0 0; font-size: 20px; }}
.card {{
    background: #FFFFFF; border-radius: 14px; padding: 20px 26px; margin: 12px 0 18px 0;
    border-left: 8px solid {PURPLE}; box-shadow: 0 3px 12px rgba(0,0,0,.08);
    font-size: 21px; line-height: 1.65;
}}
.card.teal  {{ border-left-color: #00B8A9; background: #F2FFFD; }}
.card.pink  {{ border-left-color: #F6416C; background: #FFF4F7; }}
.card.amber {{ border-left-color: #FFB400; background: #FFFAEB; }}
.card.blue  {{ border-left-color: #2D87BB; background: #F1F8FD; }}
.card h3 {{ margin-top: 0; }}
.card ul {{ margin: 6px 0 0 0; padding-left: 26px; }}
.card li {{ margin-bottom: 8px; }}
.insight-title {{ font-size: 24px; font-weight: 800; color: {DARK_PURPLE}; margin-top: 6px; }}

/* ---------- Metric tiles ---------- */
div[data-testid="stMetric"] {{
    background: #FFFFFF; border-radius: 14px; padding: 16px 18px;
    border-top: 6px solid {PURPLE}; box-shadow: 0 3px 12px rgba(0,0,0,.08);
}}
div[data-testid="stMetricLabel"] p {{ font-size: 19px !important; font-weight: 600; }}
div[data-testid="stMetricValue"] {{ font-size: 36px !important; color: {DARK_PURPLE}; }}

/* ---------- Tabs ---------- */
button[data-baseweb="tab"] p {{ font-size: 20px !important; font-weight: 700; }}
.big-name {{
    font-size: 54px; font-weight: 800; color: {DARK_PURPLE}; text-align: center; margin: 10px 0;
}}
.center {{ text-align: center; }}
</style>
""",
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def banner(title: str, subtitle: str = ""):
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(f'<div class="banner"><h1>{title}</h1>{sub}</div>', unsafe_allow_html=True)


def card(title: str = "", body: str = "", items=None, color: str = ""):
    """White 'slide' card. `items` = list of bullet strings (HTML allowed)."""
    html = f'<div class="card {color}">'
    if title:
        html += f"<h3>{title}</h3>"
    if body:
        html += f"<div>{body}</div>"
    if items:
        html += "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def insights(items, title="🔎 Insights & Explanation", color="blue"):
    card(title, items=items, color=color)


def style_fig(fig, title=None, height=520):
    """Bigger fonts + clean white background so every chart is easy to read."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=26, color=DARK_PURPLE)) if title else None,
        font=dict(size=17, color="#1F1F2E"),
        legend=dict(font=dict(size=16), title_font=dict(size=17)),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FAFAFF",
        height=height,
        margin=dict(l=30, r=30, t=80 if title else 30, b=40),
        hoverlabel=dict(font_size=16),
    )
    fig.update_xaxes(title_font=dict(size=19), tickfont=dict(size=16), gridcolor="#E6E6F2")
    fig.update_yaxes(title_font=dict(size=19), tickfont=dict(size=16), gridcolor="#E6E6F2")
    return fig


def show(fig, title=None, height=520):
    st.plotly_chart(style_fig(fig, title, height), use_container_width=True)


def clean_state(s: str) -> str:
    return s.replace("-&-", " & ").replace("-", " ").title()


def clean_district(s: str) -> str:
    s = s.replace(" district", "").strip()
    return s.title()


def human(n: float) -> str:
    """1,234,567,890 -> '1.23 B' style."""
    n = float(n)
    for unit, div in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(n) >= div:
            return f"{n / div:,.2f} {unit}"
    return f"{n:,.0f}"


def lakh_crore(amount: float) -> str:
    """Rupees -> lakh crore (1 lakh crore = 1e12)."""
    return f"₹{amount / 1e12:,.2f} Lakh Cr"


# ----------------------------------------------------------------------------
# DATA LOADING
# ----------------------------------------------------------------------------
FILES = {
    "agg_t": "aggregated_transaction.csv",
    "agg_u": "aggregated_user.csv",
    "map_t": "map_transaction.csv",
    "map_u": "map_user.csv",
    "top_t": "top_transaction.csv",
    "top_u": "top_user.csv",
}


def find_data_dir():
    for d in (BASE_DIR, os.path.join(BASE_DIR, "data"), os.getcwd(),
              os.path.join(os.getcwd(), "data"), "/mnt/user-data/uploads"):
        if all(os.path.exists(os.path.join(d, f)) for f in FILES.values()):
            return d
    return None


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")])
    df["state"] = df["states"].map(clean_state)
    df["period"] = df["year"].astype(str) + " Q" + df["quarter"].astype(str)
    if "district" in df.columns:
        df["district"] = df["district"].map(clean_district)
    return df


@st.cache_data(show_spinner="Loading PhonePe data ...")
def load_from_folder(data_dir: str):
    return {k: prepare(pd.read_csv(os.path.join(data_dir, f))) for k, f in FILES.items()}


def match_uploaded(files):
    """Match uploaded files to the 6 datasets by file name (e.g. map_user.csv, map_user (1).csv)."""
    found = {}
    for f in files or []:
        name = f.name.lower()
        for key, fname in FILES.items():
            if name.startswith(fname.replace(".csv", "")):
                found[key] = f
    return found


# ---- Upload option (sidebar). Uploaded files take priority over files in the folder ----
with st.sidebar.expander("📂 Upload CSV files", expanded=False):
    st.caption("Select all 6 files together: aggregated_transaction, aggregated_user, "
               "map_transaction, map_user, top_transaction, top_user (.csv)")
    uploaded_files = st.file_uploader("Upload the 6 CSV files", type=["csv"],
                                      accept_multiple_files=True, key="csv_upload")
UP = match_uploaded(uploaded_files)

if len(UP) == len(FILES):
    D = {k: prepare(pd.read_csv(UP[k])) for k in FILES}
    st.sidebar.success("Using your uploaded CSV files ✅")
else:
    DATA_DIR = find_data_dir()
    if DATA_DIR is None:
        banner("📂 Upload your CSV files", "Upload all 6 PhonePe files to start the dashboard")
        missing = [FILES[k] for k in FILES if k not in UP]
        main_files = st.file_uploader(
            "Upload all 6 CSV files here (select them together)", type=["csv"],
            accept_multiple_files=True, key="csv_upload_main")
        UP2 = match_uploaded(main_files)
        if len(UP2) == len(FILES):
            D = {k: prepare(pd.read_csv(UP2[k])) for k in FILES}
        else:
            got = [FILES[k] for k in UP2]
            st.info("Still needed: " + ", ".join(f for f in FILES.values() if f not in got)
                    if got else "Files needed: " + ", ".join(FILES.values()))
            st.stop()
    else:
        if UP:
            st.sidebar.warning(f"Only {len(UP)} of 6 files uploaded - using the files in the folder instead.")
        D = load_from_folder(DATA_DIR)

agg_t, agg_u, map_t, map_u, top_t, top_u = (D[k] for k in ("agg_t", "agg_u", "map_t", "map_u", "top_t", "top_u"))

YEARS = sorted(agg_t["year"].unique())
LAST_YEAR = int(max(YEARS))
LAST_Q = int(agg_t[agg_t["year"] == LAST_YEAR]["quarter"].max())
FIRST_YEAR = int(min(YEARS))

# --- headline numbers used all over the app (always computed from the data) ---
TOTAL_TXN = agg_t["trans_counts"].sum()
TOTAL_AMT = agg_t["amount"].sum()
yearly = agg_t.groupby("year")[["trans_counts", "amount"]].sum()
reg_q = map_u.groupby(["year", "quarter"])["registered_user_counts"].sum().reset_index()
reg_q["period"] = reg_q["year"].astype(str) + " Q" + reg_q["quarter"].astype(str)
REG_LATEST = int(reg_q.iloc[-1]["registered_user_counts"])
REG_FIRST = int(reg_q.iloc[0]["registered_user_counts"])
type_tot = agg_t.groupby("trans_type")[["trans_counts", "amount"]].sum().sort_values("amount", ascending=False)
state_tot = agg_t.groupby("state")[["trans_counts", "amount"]].sum()
brand_tot = agg_u.groupby("brand")["user_counts"].sum().sort_values(ascending=False)
reg_state_latest = (
    map_u[(map_u["year"] == LAST_YEAR) & (map_u["quarter"] == LAST_Q)]
    .groupby("state")["registered_user_counts"].sum().sort_values(ascending=False)
)
dist_tot = map_t.groupby("district")[["trans_counts", "amount"]].sum().sort_values("amount", ascending=False)


# ----------------------------------------------------------------------------
# INDIA MAP (needs internet once for the GeoJSON; falls back to a bar chart)
# ----------------------------------------------------------------------------
GEOJSON_URL = ("https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/"
               "e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson")
GEO_NAME_FIX = {
    "Andaman & Nicobar Islands": "Andaman & Nicobar Island",
    "Delhi": "NCT of Delhi",
    "Dadra & Nagar Haveli & Daman & Diu": "Dadara & Nagar Havelli",
}


@st.cache_data(show_spinner=False)
def load_geojson():
    try:
        with urllib.request.urlopen(GEOJSON_URL, timeout=10) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def india_map(df, value_col, label, title):
    """df needs columns: state + value_col"""
    gj = load_geojson()
    d = df.copy()
    if gj is None:
        d = d.sort_values(value_col, ascending=True).tail(15)
        fig = px.bar(d, x=value_col, y="state", orientation="h", color=value_col,
                     color_continuous_scale="Purples", labels={value_col: label, "state": "State"})
        show(fig, title + " (map unavailable offline - showing top 15)", 600)
        return
    d["geo"] = d["state"].replace(GEO_NAME_FIX)
    fig = px.choropleth(d, geojson=gj, featureidkey="properties.ST_NM", locations="geo",
                        color=value_col, color_continuous_scale="Purples",
                        hover_name="state", labels={value_col: label})
    fig.update_geos(fitbounds="locations", visible=False)
    show(fig, title, 650)


# ----------------------------------------------------------------------------
# SIDEBAR NAVIGATION
# ----------------------------------------------------------------------------
PAGES = [
    "1. Project Title",
    "2. Project Story / Overview",
    "3. Problem Statement",
    "4. Key Findings",
    "5. PhonePe Benefits & Features",
    "6. Power BI & Tableau Dashboards",
    "7. Streamlit App (Live Dashboard)",
    "8. Business Recommendations",
    "9. PhonePe Usage % of India",
    "10. Impact on the Future",
    "11. Improvements for Users",
    "12. Conclusion",
    "13. Thank You",
]

with st.sidebar:
    st.markdown(
        '<div class="side-title">📱 PhonePe Pulse</div>'
        '<div class="side-sub">Digital Payments Analysis</div>',
        unsafe_allow_html=True,
    )
    st.markdown("---")
    page = st.radio("📌 NAVIGATION", PAGES, label_visibility="visible")
    st.markdown("---")
    st.markdown(
        f'<div class="side-sub">Data: {FIRST_YEAR} – {LAST_YEAR} (Q{LAST_Q})<br>'
        f'36 States / UTs · {dist_tot.shape[0]} Districts<br><br>'
        f'👩‍💻 <b>Challapalli Mamatha</b></div>',
        unsafe_allow_html=True,
    )


# ============================================================================
# 1. TITLE
# ============================================================================
def page_title():
    st.markdown(
        f"""
<div style="background:linear-gradient(135deg,{DARK_PURPLE},{PURPLE} 60%,#8E44AD);
            padding:80px 40px; border-radius:22px; text-align:center;
            box-shadow:0 10px 28px rgba(95,37,159,.40);">
<div style="font-size:90px;">📱</div>
<div style="font-size:60px; font-weight:800; color:#fff; line-height:1.15;">
PhonePe Pulse<br>Digital Payments Data Analysis &amp; Visualization</div>
<div style="font-size:28px; color:#E9DDFB; margin-top:22px;">
Transactions · Users · Devices · States · Districts<br>
Power BI · Tableau · Streamlit</div>
<div style="font-size:26px; color:#FFD84D; margin-top:34px; font-weight:700;">
Created by Challapalli Mamatha</div>
</div>
""",
        unsafe_allow_html=True,
    )
    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Transactions", human(TOTAL_TXN))
    c2.metric("Total Value", lakh_crore(TOTAL_AMT))
    c3.metric("Registered Users (latest)", human(REG_LATEST))
    c4.metric("Years Covered", f"{FIRST_YEAR}–{LAST_YEAR}")


# ============================================================================
# 2. STORY
# ============================================================================
def page_story():
    banner("2. Project Story / Overview", "One slide summary of the whole project")
    growth_txn = yearly.loc[LAST_YEAR, "trans_counts"] / yearly.loc[FIRST_YEAR, "trans_counts"]
    card(
        "📖 The Story",
        body=(
            f"India has moved from cash to digital in just a few years, and <b>PhonePe</b> is one of the "
            f"biggest reasons. The company shares its <i>Pulse</i> data - how many people register, which "
            f"phones they use, what they pay for, and where they live. In this project I took that raw data "
            f"({FIRST_YEAR}–{LAST_YEAR}, 36 states and union territories, more than {dist_tot.shape[0]} districts) "
            f"and turned it into a story. I cleaned and combined six datasets - aggregated, map and top "
            f"data for both <b>transactions</b> and <b>users</b> - and analysed them in Python, then built "
            f"dashboards in <b>Power BI</b> and <b>Tableau</b>, and finally this interactive <b>Streamlit</b> app. "
            f"The journey is impressive: yearly transactions grew from <b>{human(yearly.loc[FIRST_YEAR, 'trans_counts'])}</b> "
            f"in {FIRST_YEAR} to <b>{human(yearly.loc[LAST_YEAR, 'trans_counts'])}</b> in {LAST_YEAR} - about "
            f"<b>{growth_txn:,.0f}x</b> growth - while registered users rose from "
            f"<b>{human(REG_FIRST)}</b> to <b>{human(REG_LATEST)}</b>. Person-to-person transfers carry most of the "
            f"money, merchant payments carry most of the volume, and southern and western states such as "
            f"Telangana, Maharashtra and Karnataka lead the country. The goal is simple: understand how India pays, "
            f"find where the opportunity still is, and give PhonePe clear, data-backed recommendations."
        ),
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Datasets Used", "6")
    c2.metric("States / UTs", f"{agg_t['state'].nunique()}")
    c3.metric("Tools", "Python · Power BI · Tableau · Streamlit")


# ============================================================================
# 3. PROBLEM STATEMENT
# ============================================================================
def page_problem():
    banner("3. Problem Statement", "What question are we trying to answer?")
    card(
        "🎯 Problem Statement",
        body=(
            "PhonePe processes billions of digital payments across India, but the raw Pulse data is spread "
            "over many tables and is hard to read. Decision makers cannot easily see <b>how fast usage is growing, "
            "which states and districts are strong or weak, which payment categories dominate, and which mobile "
            "brands the users prefer</b>."
        ),
        color="pink",
    )
    card(
        "❓ Questions this project answers",
        items=[
            "How have transaction count and transaction value grown from 2018 to 2022?",
            "Which payment categories (P2P, merchant, recharge, financial services) matter most?",
            "Which states and districts are leading - and which are lagging behind?",
            "How many users have registered, and which mobile brands do they use?",
            "What share of India's population is using PhonePe today?",
            "What should PhonePe do next to grow and to serve its users better?",
        ],
    )
    card(
        "🧰 Approach",
        items=[
            "Collect and clean the 6 PhonePe Pulse CSV files (aggregated, map, top).",
            "Explore the data with Python (pandas) and create KPIs.",
            "Build interactive dashboards in Power BI and Tableau.",
            "Create a Streamlit web app so anyone can filter and explore the data.",
            "Convert the findings into business recommendations.",
        ],
        color="teal",
    )


# ============================================================================
# 4. KEY FINDINGS
# ============================================================================
def page_findings():
    banner("4. Key Findings", "Everything below is calculated live from your data")
    top_amt_states = state_tot.sort_values("amount", ascending=False)
    top_cnt_states = state_tot.sort_values("trans_counts", ascending=False)
    low_state = state_tot.sort_values("amount").index[0]
    p2p = type_tot.loc["Peer-to-peer payments"]
    mer = type_tot.loc["Merchant payments"]
    rec = type_tot.loc["Recharge & bill payments"]
    yoy_c = yearly["trans_counts"].pct_change().dropna() * 100
    yoy_a = yearly["amount"].pct_change().dropna() * 100
    best_brand = brand_tot.index[0]
    top3_brand_share = brand_tot.head(3).sum() / brand_tot.sum() * 100
    top_reg = reg_state_latest.head(3)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Transactions", human(TOTAL_TXN))
    c2.metric("Value", lakh_crore(TOTAL_AMT))
    c3.metric("Avg. Ticket Size", f"₹{TOTAL_AMT / TOTAL_TXN:,.0f}")
    c4.metric("Registered Users", human(REG_LATEST))

    card(
        "📈 Growth",
        items=[
            f"Transactions grew from <b>{human(yearly.loc[FIRST_YEAR, 'trans_counts'])}</b> ({FIRST_YEAR}) to "
            f"<b>{human(yearly.loc[LAST_YEAR, 'trans_counts'])}</b> ({LAST_YEAR}).",
            f"Transaction value grew from <b>{lakh_crore(yearly.loc[FIRST_YEAR, 'amount'])}</b> to "
            f"<b>{lakh_crore(yearly.loc[LAST_YEAR, 'amount'])}</b>.",
            "Year-on-year transaction growth: " + ", ".join(f"{y}: <b>+{v:,.0f}%</b>" for y, v in yoy_c.items()) + ".",
            "Year-on-year value growth: " + ", ".join(f"{y}: <b>+{v:,.0f}%</b>" for y, v in yoy_a.items()) + ".",
            f"Registered users grew about <b>{REG_LATEST / REG_FIRST:,.1f}x</b> - from {human(REG_FIRST)} (Q1 {FIRST_YEAR}) "
            f"to {human(REG_LATEST)} (Q{LAST_Q} {LAST_YEAR}).",
        ],
    )
    card(
        "💳 Payment Categories",
        items=[
            f"<b>Merchant payments</b> have the most transactions ({mer['trans_counts'] / TOTAL_TXN * 100:,.1f}% of volume).",
            f"<b>Peer-to-peer</b> transfers carry the most money ({p2p['amount'] / TOTAL_AMT * 100:,.1f}% of value) "
            f"with {p2p['trans_counts'] / TOTAL_TXN * 100:,.1f}% of volume - bigger tickets (avg ₹{p2p['amount'] / p2p['trans_counts']:,.0f}).",
            f"<b>Recharge & bill payments</b> are {rec['trans_counts'] / TOTAL_TXN * 100:,.1f}% of volume but small tickets "
            f"(avg ₹{rec['amount'] / rec['trans_counts']:,.0f}).",
            "Financial services (insurance, investments etc.) and 'Others' are still tiny - a big untapped area.",
        ],
        color="teal",
    )
    card(
        "🗺️ Geography",
        items=[
            "Top 3 states by value: " + ", ".join(f"<b>{s}</b>" for s in top_amt_states.head(3).index) + ".",
            "Top 3 states by number of transactions: " + ", ".join(f"<b>{s}</b>" for s in top_cnt_states.head(3).index) + ".",
            "Top 3 states by registered users (latest quarter): " + ", ".join(
                f"<b>{s}</b> ({human(v)})" for s, v in top_reg.items()) + ".",
            f"Lowest usage: <b>{low_state}</b> - small population and limited connectivity.",
            f"Top districts by value: <b>{dist_tot.index[0]}</b>, <b>{dist_tot.index[1]}</b>, <b>{dist_tot.index[2]}</b>.",
        ],
        color="amber",
    )
    card(
        "📱 Devices",
        items=[
            f"<b>{best_brand}</b> is the most used brand on PhonePe, and the top 3 brands together cover "
            f"<b>{top3_brand_share:,.1f}%</b> of brand-wise users.",
            "Android brands (Xiaomi, Samsung, Vivo, Oppo, Realme) dominate; Apple is a small but high-value group.",
        ],
        color="pink",
    )


# ============================================================================
# 5. BENEFITS
# ============================================================================
def page_benefits():
    banner("5. PhonePe - Benefits, Features & Uses", "Why millions of Indians prefer it")
    c1, c2 = st.columns(2)
    with c1:
        card("⭐ Benefits", items=[
            "Instant money transfer 24x7 using UPI - no cash needed.",
            "Very simple and fast - a payment takes only a few seconds.",
            "Works with all major banks; no need to share account numbers.",
            "Cashback, rewards and offers on payments and recharges.",
            "Safe: UPI PIN, device binding and encrypted transactions.",
            "Accepted at lakhs of shops, from big malls to small street vendors.",
        ])
        card("🧩 Features", items=[
            "Send / receive money using mobile number, QR code or UPI ID.",
            "Mobile, DTH, electricity, gas, water and broadband bill payments.",
            "Merchant payments by scanning QR codes (PhonePe Smart Speaker for shops).",
            "Insurance, mutual funds, gold and loan services.",
            "Booking of flights, buses, trains and hotels.",
            "Transaction history, split-bill and reminders.",
        ], color="teal")
    with c2:
        card("🎯 How it is useful", items=[
            "Common people: pay rent, shop, split bills and send money to family easily.",
            "Small shop owners: accept payments without cash handling or card machines.",
            "Rural users: simple language support and low data usage.",
            "Government and banks: more transparent and traceable payments.",
            "Economy: reduces cash usage and supports financial inclusion.",
        ], color="amber")
        card("📊 What the data proves", items=[
            f"{human(TOTAL_TXN)} transactions worth {lakh_crore(TOTAL_AMT)} recorded in this dataset.",
            f"{human(REG_LATEST)} registered users by Q{LAST_Q} {LAST_YEAR}.",
            "Usage in every one of the 36 states and union territories.",
            "Merchant payments are the largest category by volume - proof of everyday use.",
        ], color="pink")


# ============================================================================
# 6. POWER BI & TABLEAU
# ============================================================================
def find_images(prefix):
    pats = []
    for folder in (os.path.join(BASE_DIR, "images"), BASE_DIR, os.path.join(BASE_DIR, "data")):
        for ext in ("png", "jpg", "jpeg", "PNG", "JPG", "JPEG"):
            pats.append(os.path.join(folder, f"{prefix}*.{ext}"))
    found = []
    for p in pats:
        found.extend(glob.glob(p))
    return sorted(set(found))


def dashboard_block(tool, prefix, points, color):
    imgs = find_images(prefix)
    if imgs:
        for i in imgs:
            st.image(i, use_container_width=True, caption=f"{tool} dashboard")
    up = st.file_uploader(
        f"Upload your {tool} dashboard screenshot(s) (png / jpg)",
        type=["png", "jpg", "jpeg"], accept_multiple_files=True, key=f"up_{prefix}",
    )
    for f in up or []:
        st.image(f, use_container_width=True, caption=f"{tool} dashboard")
    if not imgs and not up:
        st.info(f"Upload your {tool} screenshot above, or save it as images/{prefix}_dashboard.png "
                f"next to app.py and it will show automatically.")
    insights(points, f"🔎 {tool} Dashboard - Insights (point-wise)", color)


def page_dashboards():
    banner("6. Dashboards in Power BI & Tableau", "Screenshots with clear point-wise insights below each dashboard")
    tab1, tab2 = st.tabs(["🟨 Power BI Dashboard", "🟦 Tableau Dashboard"])

    top3 = state_tot.sort_values("amount", ascending=False).head(3)
    p2p = type_tot.loc["Peer-to-peer payments"]
    mer = type_tot.loc["Merchant payments"]
    with tab1:
        st.subheader("Power BI - Transaction & Growth Dashboard")
        dashboard_block("Power BI", "powerbi", [
            f"<b>Total business:</b> {human(TOTAL_TXN)} transactions worth {lakh_crore(TOTAL_AMT)} - the KPI cards show the scale of PhonePe.",
            f"<b>Yearly trend:</b> volume rose from {human(yearly.loc[FIRST_YEAR, 'trans_counts'])} in {FIRST_YEAR} to "
            f"{human(yearly.loc[LAST_YEAR, 'trans_counts'])} in {LAST_YEAR}; the line goes steeply up every year.",
            f"<b>Payment type:</b> Merchant payments lead in volume ({mer['trans_counts'] / TOTAL_TXN * 100:,.0f}%), "
            f"while Peer-to-peer leads in value ({p2p['amount'] / TOTAL_AMT * 100:,.0f}%).",
            "<b>Top states:</b> " + ", ".join(top3.index) + " are at the top of the state bar chart.",
            "<b>Quarterly pattern:</b> the last quarter of each year is usually the strongest (festival and shopping season).",
            "<b>Slicers:</b> use the Year / State / Payment-type slicers to compare any region with the national picture.",
            "<b>Conclusion:</b> growth is broad-based - not dependent on one state or one category.",
        ], "amber")
    with tab2:
        st.subheader("Tableau - Users, Devices & Map Dashboard")
        top_reg = reg_state_latest.head(3)
        dashboard_block("Tableau", "tableau", [
            f"<b>Registered users:</b> {human(REG_LATEST)} by Q{LAST_Q} {LAST_YEAR} - up from {human(REG_FIRST)} in {FIRST_YEAR}.",
            "<b>India map:</b> darker colour = more transactions; the west and south are darkest, the north-east is lightest.",
            "<b>Top user states:</b> " + ", ".join(f"{s} ({human(v)})" for s, v in top_reg.items()) + ".",
            f"<b>Device brands:</b> {brand_tot.index[0]}, {brand_tot.index[1]} and {brand_tot.index[2]} are the three most used brands.",
            f"<b>District view:</b> {dist_tot.index[0]} and {dist_tot.index[1]} are the highest-value districts - cities drive digital payments.",
            "<b>Opportunity:</b> light-coloured states / districts show where new users can still be added.",
            "<b>Conclusion:</b> usage follows income, smartphone ownership and internet access.",
        ], "blue")


# ============================================================================
# 7. STREAMLIT LIVE APP
# ============================================================================
def page_streamlit():
    banner("7. Streamlit App - Live Interactive Dashboard", "Use the filters; every chart has its explanation below")

    f1, f2, f3 = st.columns(3)
    year_opt = f1.selectbox("📅 Year", ["All"] + [int(y) for y in YEARS])
    qtr_opt = f2.selectbox("🗓️ Quarter", ["All", 1, 2, 3, 4])
    state_opt = f3.selectbox("📍 State", ["All India"] + sorted(agg_t["state"].unique()))

    def filt(df):
        d = df
        if year_opt != "All":
            d = d[d["year"] == year_opt]
        if qtr_opt != "All":
            d = d[d["quarter"] == qtr_opt]
        if state_opt != "All India":
            d = d[d["state"] == state_opt]
        return d

    t = filt(agg_t)
    u = filt(agg_u)
    mt = filt(map_t)
    mu = filt(map_u)
    if t.empty:
        st.warning("No data for this selection.")
        return

    # KPIs
    reg_sel = (mu.groupby(["year", "quarter"])["registered_user_counts"].sum().reset_index()
               .sort_values(["year", "quarter"]))
    reg_val = int(reg_sel.iloc[-1]["registered_user_counts"]) if not reg_sel.empty else 0
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Transactions", human(t["trans_counts"].sum()))
    k2.metric("Value", lakh_crore(t["amount"].sum()))
    k3.metric("Avg. Ticket", f"₹{t['amount'].sum() / max(t['trans_counts'].sum(), 1):,.0f}")
    k4.metric("Registered Users", human(reg_val))
    st.write("")

    tabs = st.tabs(["📈 Trends", "💳 Payment Types", "🗺️ States & Map", "👥 Users & Devices", "🏙️ Districts"])

    # ---- Trends
    with tabs[0]:
        tr = (filt(agg_t).groupby(["year", "quarter", "period"])[["trans_counts", "amount"]].sum()
              .reset_index().sort_values(["year", "quarter"]))
        c1, c2 = st.columns(2)
        with c1:
            fig = px.line(tr, x="period", y="trans_counts", markers=True,
                          labels={"period": "Quarter", "trans_counts": "Transactions"})
            fig.update_traces(line=dict(width=4, color=PURPLE), marker=dict(size=10))
            show(fig, "Transactions per Quarter")
        with c2:
            tr["amt_lc"] = tr["amount"] / 1e12
            fig = px.bar(tr, x="period", y="amt_lc", labels={"period": "Quarter", "amt_lc": "Value (₹ Lakh Cr)"})
            fig.update_traces(marker_color="#00B8A9")
            show(fig, "Transaction Value per Quarter")
        first, last = tr.iloc[0], tr.iloc[-1]
        peak = tr.loc[tr["trans_counts"].idxmax()]
        insights([
            f"Transactions moved from <b>{human(first['trans_counts'])}</b> in {first['period']} to "
            f"<b>{human(last['trans_counts'])}</b> in {last['period']}.",
            f"The highest quarter is <b>{peak['period']}</b> with {human(peak['trans_counts'])} transactions.",
            "Count and value rise together, so growth is real usage - not just a few big payments.",
            "Quarter-to-quarter dips (if any) usually follow festival seasons or lockdown periods.",
        ])

    # ---- Payment types
    with tabs[1]:
        ty = t.groupby("trans_type")[["trans_counts", "amount"]].sum().reset_index()
        c1, c2 = st.columns(2)
        with c1:
            fig = px.pie(ty, names="trans_type", values="trans_counts", hole=0.45,
                         color_discrete_sequence=PALETTE)
            fig.update_traces(textfont_size=18, textinfo="percent")
            show(fig, "Share of Transactions (Count)")
        with c2:
            fig = px.pie(ty, names="trans_type", values="amount", hole=0.45,
                         color_discrete_sequence=PALETTE)
            fig.update_traces(textfont_size=18, textinfo="percent")
            show(fig, "Share of Transaction Value (₹)")
        ty["share_c"] = ty["trans_counts"] / ty["trans_counts"].sum() * 100
        ty["share_a"] = ty["amount"] / ty["amount"].sum() * 100
        top_c = ty.loc[ty["trans_counts"].idxmax()]
        top_a = ty.loc[ty["amount"].idxmax()]
        insights([
            f"<b>{top_c['trans_type']}</b> has the largest share of transactions ({top_c['share_c']:.1f}%).",
            f"<b>{top_a['trans_type']}</b> has the largest share of money ({top_a['share_a']:.1f}%).",
            "Merchant payments = daily purchases (many small payments). P2P = fewer but bigger transfers.",
            "Financial services and 'Others' are very small - the biggest room for new products.",
        ])

    # ---- States & map
    with tabs[2]:
        base = agg_t
        if year_opt != "All":
            base = base[base["year"] == year_opt]
        if qtr_opt != "All":
            base = base[base["quarter"] == qtr_opt]
        st_df = base.groupby("state")[["trans_counts", "amount"]].sum().reset_index()
        metric = st.radio("Show map / chart by:", ["Transaction Value", "Transaction Count"], horizontal=True)
        col = "amount" if metric == "Transaction Value" else "trans_counts"
        india_map(st_df, col, metric, f"{metric} by State")
        top10 = st_df.sort_values(col, ascending=False).head(10).sort_values(col)
        fig = px.bar(top10, x=col, y="state", orientation="h", color=col,
                     color_continuous_scale="Purples", labels={col: metric, "state": "State"})
        show(fig, f"Top 10 States by {metric}", 600)
        bottom = st_df.sort_values(col).head(3)["state"].tolist()
        top_list = st_df.sort_values(col, ascending=False).head(3)["state"].tolist()
        insights([
            "Top 3 states: " + ", ".join(f"<b>{s}</b>" for s in top_list) + ".",
            "Lowest 3 states: " + ", ".join(f"<b>{s}</b>" for s in bottom) + " - small or hilly regions with limited connectivity.",
            "Big, urban, high-income states lead because of more smartphones, shops and bank access.",
            "Darker map colour = higher usage. Light areas are the places to focus on for new users.",
        ])

    # ---- Users & devices
    with tabs[3]:
        c1, c2 = st.columns(2)
        with c1:
            ru = (map_u if state_opt == "All India" else map_u[map_u["state"] == state_opt])
            ru = ru.groupby(["year", "quarter", "period"])["registered_user_counts"].sum().reset_index() \
                .sort_values(["year", "quarter"])
            fig = px.area(ru, x="period", y="registered_user_counts",
                          labels={"period": "Quarter", "registered_user_counts": "Registered Users"})
            fig.update_traces(line=dict(color=PURPLE, width=3), fillcolor="rgba(95,37,159,0.25)")
            show(fig, "Registered Users Growth")
        with c2:
            b = u.groupby("brand")["user_counts"].sum().sort_values(ascending=False).head(10).reset_index()
            fig = px.bar(b.sort_values("user_counts"), x="user_counts", y="brand", orientation="h",
                         color="user_counts", color_continuous_scale="Tealgrn",
                         labels={"user_counts": "Users", "brand": "Mobile Brand"})
            show(fig, "Top 10 Mobile Brands")
        tb = u.groupby("brand")["user_counts"].sum().sort_values(ascending=False)
        insights([
            f"Registered users increased from <b>{human(ru.iloc[0]['registered_user_counts'])}</b> to "
            f"<b>{human(ru.iloc[-1]['registered_user_counts'])}</b> in the selected view.",
            f"<b>{tb.index[0]}</b>, <b>{tb.index[1]}</b> and <b>{tb.index[2]}</b> are the most used brands.",
            "Budget Android phones dominate - so the app must stay light, fast and work on low-end devices.",
            "Apple users are fewer but valuable for premium services such as investments and insurance.",
        ])

    # ---- Districts
    with tabs[4]:
        dm = mt.groupby("district")[["trans_counts", "amount"]].sum().reset_index()
        du = mu.groupby("district")["registered_user_counts"].max().reset_index()
        c1, c2 = st.columns(2)
        with c1:
            d1 = dm.sort_values("amount", ascending=False).head(10).sort_values("amount")
            d1["amt_lc"] = d1["amount"] / 1e12
            fig = px.bar(d1, x="amt_lc", y="district", orientation="h", color="amt_lc",
                         color_continuous_scale="Purples",
                         labels={"amt_lc": "Value (₹ Lakh Cr)", "district": "District"})
            show(fig, "Top 10 Districts by Transaction Value", 600)
        with c2:
            d2 = du.sort_values("registered_user_counts", ascending=False).head(10).sort_values("registered_user_counts")
            fig = px.bar(d2, x="registered_user_counts", y="district", orientation="h",
                         color="registered_user_counts", color_continuous_scale="Sunset",
                         labels={"registered_user_counts": "Registered Users", "district": "District"})
            show(fig, "Top 10 Districts by Registered Users", 600)
        top_d = dm.sort_values("amount", ascending=False).head(3)["district"].tolist()
        insights([
            "Top districts by value: " + ", ".join(f"<b>{d}</b>" for d in top_d) + ".",
            "Major cities and metro districts dominate - e.g. Bengaluru Urban, Hyderabad and Pune.",
            "District data helps PhonePe place merchant-onboarding teams and offers exactly where they matter.",
        ])


# ============================================================================
# 8. BUSINESS RECOMMENDATIONS
# ============================================================================
def page_reco():
    banner("8. Business Recommendations", "What PhonePe should do based on the data")
    low = state_tot.sort_values("amount").head(5).index.tolist()
    top3 = state_tot.sort_values("amount", ascending=False).head(3).index.tolist()
    fs = type_tot.loc["Financial Services"]
    card("🚀 Recommendations", items=[
        f"<b>Grow in low-usage regions:</b> run awareness and merchant-onboarding drives in {', '.join(low)} and other north-east / hill regions.",
        f"<b>Protect the leaders:</b> keep strong offers and fast support in {', '.join(top3)} - these states bring most of the revenue.",
        f"<b>Push Financial Services:</b> it is only {fs['trans_counts'] / TOTAL_TXN * 100:.2f}% of transactions - cross-sell insurance, mutual funds, gold and loans to existing users.",
        "<b>Make merchant payments bigger:</b> more QR codes, smart speakers and small-shop offers - merchants create daily habit.",
        "<b>Optimise for budget Android phones:</b> keep the app light for Xiaomi, Samsung, Vivo, Oppo and Realme users.",
        "<b>Target premium services at iPhone users:</b> investments and insurance bundles.",
        "<b>District-level strategy:</b> use top-district data to place sales teams and offers where the volume is.",
        "<b>Festival-season campaigns:</b> prepare cashback and server capacity for the strongest quarter (Q4).",
    ])
    card("📌 Expected Impact", items=[
        "More active users in under-served states.",
        "Higher revenue per user through financial products.",
        "Better merchant network and higher loyalty.",
    ], color="teal")


# ============================================================================
# 9. % OF COUNTRY
# ============================================================================
def page_country():
    banner("9. What % of India Uses PhonePe?", "Registered users ÷ India's population")
    c1, c2 = st.columns([1, 2])
    pop_b = c1.number_input("India population used (in billions)", min_value=1.0, max_value=2.0,
                            value=1.417, step=0.01,
                            help="Default = ~1.417 billion, the 2022 estimate (UN). Change it if you use another source.")
    pop = pop_b * 1e9
    pct = REG_LATEST / pop * 100
    pct_first = REG_FIRST / (1.35e9) * 100

    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=pct, number={"suffix": "%", "font": {"size": 70}},
        title={"text": f"Registered PhonePe users as % of India (Q{LAST_Q} {LAST_YEAR})", "font": {"size": 24}},
        gauge={"axis": {"range": [0, 100], "tickfont": {"size": 18}}, "bar": {"color": PURPLE},
               "steps": [{"range": [0, 33], "color": "#E8DAF8"},
                         {"range": [33, 66], "color": "#D2B6F1"},
                         {"range": [66, 100], "color": "#BC93EA"}]}))
    fig.update_layout(height=420, paper_bgcolor="#FFFFFF", font=dict(size=18), margin=dict(t=100, b=10))
    c2.plotly_chart(fig, use_container_width=True)

    m1, m2, m3 = st.columns(3)
    m1.metric("Registered Users", human(REG_LATEST))
    m2.metric("India Population", f"{pop_b:.3f} B")
    m3.metric("Share of Country", f"{pct:.1f}%")

    # growth of share
    ru = reg_q.copy()
    ru["pct"] = ru["registered_user_counts"] / pop * 100
    fig = px.line(ru, x="period", y="pct", markers=True,
                  labels={"period": "Quarter", "pct": "% of India's population"})
    fig.update_traces(line=dict(width=4, color="#00B8A9"), marker=dict(size=9))
    show(fig, "How the Share of Population Grew Quarter by Quarter")

    st_pct = reg_state_latest.reset_index()
    st_pct.columns = ["state", "users"]
    st_pct["share_of_phonepe"] = st_pct["users"] / st_pct["users"].sum() * 100
    fig = px.bar(st_pct.head(10).sort_values("share_of_phonepe"), x="share_of_phonepe", y="state",
                 orientation="h", color="share_of_phonepe", color_continuous_scale="Purples",
                 labels={"share_of_phonepe": "% of all PhonePe registered users", "state": "State"})
    show(fig, "Top 10 States - Share of PhonePe's Registered Users", 560)

    insights([
        f"<b>Answer: about {pct:.0f}% of India</b> ({human(REG_LATEST)} registered users out of ~{pop_b:.2f} billion people).",
        f"In Q1 {FIRST_YEAR} the share was only about <b>{pct_first:.1f}%</b>, so it grew roughly "
        f"<b>{pct / pct_first:.1f}x</b> in five years.",
        "Roughly <b>7 out of 10 Indians</b> are still not registered - a huge opportunity.",
        "<b>Important note:</b> this is <i>registered users</i>, not unique people. Some people have more than one "
        "account or device, and children / elderly may not use it, so the true share of adults is different. "
        "Use it as a close estimate for the level of adoption.",
    ], "Insights & Explanation", "amber")


# ============================================================================
# 10. FUTURE
# ============================================================================
def page_future():
    banner("10. How Will It Affect the Future?", "Impact on people, business and the economy")
    # simple illustrative projection: average recent quarterly net-add continued
    ru = reg_q.copy().reset_index(drop=True)
    recent_add = ru["registered_user_counts"].diff().tail(8).mean()
    pop = 1.417e9
    proj = []
    last = ru.iloc[-1]["registered_user_counts"]
    y, q = LAST_YEAR, LAST_Q
    for _ in range(20):  # 5 years = 20 quarters
        q += 1
        if q == 5:
            q, y = 1, y + 1
        last = min(last + recent_add, pop * 0.85)
        proj.append({"period": f"{y} Q{q}", "users": last, "type": "Projected"})
    hist = pd.DataFrame({"period": ru["period"], "users": ru["registered_user_counts"], "type": "Actual"})
    dfp = pd.concat([hist, pd.DataFrame(proj)], ignore_index=True)
    fig = px.line(dfp, x="period", y="users", color="type", markers=True,
                  color_discrete_map={"Actual": PURPLE, "Projected": "#F6416C"},
                  labels={"period": "Quarter", "users": "Registered Users"})
    fig.update_traces(line=dict(width=4))
    show(fig, "Registered Users - Actual vs Simple Projection (illustrative)")
    end_users = proj[-1]["users"]
    insights([
        f"If the average recent growth (about {human(recent_add)} new users every quarter) continues, registered users could reach "
        f"about <b>{human(end_users)}</b> by {proj[-1]['period']} - roughly <b>{end_users / pop * 100:.0f}%</b> of the population.",
        "This is a simple straight-line estimate for understanding the trend only - it is <b>not</b> an exact forecast.",
    ], "📉 Projection Explanation", "amber")

    c1, c2 = st.columns(2)
    with c1:
        card("🌱 Positive effects", items=[
            "<b>Cashless India:</b> less cash, less black money, more transparent payments.",
            "<b>Financial inclusion:</b> villages and small shops join the formal economy.",
            "<b>Business growth:</b> small merchants get digital records and easy loans.",
            "<b>New services:</b> insurance, investments and credit through the same app.",
            "<b>Jobs:</b> fintech, support and merchant-network jobs.",
        ], color="teal")
    with c2:
        card("⚠️ Challenges to prepare for", items=[
            "<b>Fraud and scams:</b> more users means more cyber-crime; stronger security and awareness are needed.",
            "<b>Server load:</b> peak days need very strong infrastructure.",
            "<b>Competition and rules:</b> market-share limits and regulation will shape growth.",
            "<b>Digital gap:</b> poor internet and low digital literacy can leave people behind.",
        ], color="pink")


# ============================================================================
# 11. IMPROVEMENTS
# ============================================================================
def page_improve():
    banner("11. What Should PhonePe Improve for Users?", "Simple changes that users will notice")
    c1, c2 = st.columns(2)
    with c1:
        card("🛡️ Safety & Trust", items=[
            "Real-time fraud alerts and clear warnings for unknown collect-requests.",
            "Easy one-tap 'report fraud' and faster refund / dispute resolution.",
            "Safety tips inside the app in local languages.",
        ], color="pink")
        card("⚡ Reliability & Speed", items=[
            "Fewer failed or 'pending' payments, especially on peak days and weak networks.",
            "Offline-friendly / low-data mode for villages and low-end phones.",
            "Faster app start and smaller app size.",
        ], color="amber")
    with c2:
        card("🧭 Ease of Use", items=[
            "More Indian languages and voice-based payments for first-time users.",
            "Simple 'Easy Mode' for senior citizens.",
            "Better search and cleaner transaction history with spending summaries.",
        ], color="teal")
        card("🎁 Value for Users", items=[
            "Transparent cashback and rewards - no confusing conditions.",
            "More financial services at low cost: micro-insurance, savings and small loans.",
            "24x7 quick customer support through chat and call-back.",
            "Special support and offers for the low-usage states where adoption is still small.",
        ])


# ============================================================================
# 12. CONCLUSION
# ============================================================================
def page_conclusion():
    banner("12. Conclusion", "What we learned")
    pct = REG_LATEST / 1.417e9 * 100
    card("✅ Conclusion", items=[
        f"PhonePe's digital payments grew explosively - from {human(yearly.loc[FIRST_YEAR, 'trans_counts'])} transactions in {FIRST_YEAR} "
        f"to {human(yearly.loc[LAST_YEAR, 'trans_counts'])} in {LAST_YEAR}.",
        "Merchant payments drive the volume; peer-to-peer transfers drive the value.",
        "Telangana, Maharashtra and Karnataka lead; north-east and island regions are behind.",
        "Budget Android phones dominate the user base.",
        f"About <b>{pct:.0f}%</b> of India is registered on PhonePe - so around two-thirds of the market is still to be reached.",
        "Power BI and Tableau help us <i>see</i> the story; the Streamlit app lets anyone <i>explore</i> it.",
        "Data-driven focus on under-served regions, financial services and user safety will keep PhonePe growing.",
    ], color="teal")
    st.success("Digital India is no longer the future - it is already here, and PhonePe data shows exactly where it goes next.")


# ============================================================================
# 13. THANK YOU
# ============================================================================
def page_thanks():
    st.markdown(
        f"""
<div style="background:linear-gradient(135deg,{DARK_PURPLE},{PURPLE} 60%,#8E44AD);
            padding:90px 40px; border-radius:22px; text-align:center; margin-top:30px;
            box-shadow:0 10px 28px rgba(95,37,159,.40);">
<div style="font-size:70px;">🙏</div>
<div style="font-size:64px; font-weight:800; color:#fff;">Thank You</div>
<div style="font-size:28px; color:#E9DDFB; margin-top:24px;">PhonePe Pulse - Digital Payments Analysis</div>
<div style="font-size:30px; color:#E9DDFB; margin-top:40px;">Created by</div>
<div style="font-size:58px; font-weight:800; color:#FFD84D; margin-top:6px;">Challapalli Mamatha</div>
</div>
""",
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------------
# ROUTER
# ----------------------------------------------------------------------------
ROUTES = {
    PAGES[0]: page_title,
    PAGES[1]: page_story,
    PAGES[2]: page_problem,
    PAGES[3]: page_findings,
    PAGES[4]: page_benefits,
    PAGES[5]: page_dashboards,
    PAGES[6]: page_streamlit,
    PAGES[7]: page_reco,
    PAGES[8]: page_country,
    PAGES[9]: page_future,
    PAGES[10]: page_improve,
    PAGES[11]: page_conclusion,
    PAGES[12]: page_thanks,
}
ROUTES[page]()
