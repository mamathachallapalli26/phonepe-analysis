"""
PhonePe Pulse - Digital Payments Dashboard (Streamlit)

Run:
    python cleaning.py
    streamlit run app.py
"""
import json
import re
import urllib.request
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="PhonePe Pulse Dashboard", page_icon="💜", layout="wide")

GEOJSON_URL = (
    "https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/"
    "raw/e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson"
)
# Cleaned state name -> name used in the GeoJSON file
GEO_NAMES = {
    "Andaman & Nicobar Islands": "Andaman & Nicobar Island",
    "Dadra & Nagar Haveli & Daman & Diu": "Dadara & Nagar Haveli",
    "Ladakh": "Jammu & Kashmir",
}
PURPLE = "#5F259F"


FILES = {
    "aggregated_transaction": (["states", "year", "quarter", "trans_type"], ["trans_counts", "amount"]),
    "aggregated_user": (["states", "year", "quarter", "brand"], ["user_counts", "percentage"]),
    "map_transaction": (["states", "year", "quarter", "district"], ["trans_counts", "amount"]),
    "map_user": (["states", "year", "quarter", "district"], ["registered_user_counts"]),
    "top_transaction": (["states", "year", "quarter", "district"], ["trans_counts", "amount"]),
    "top_user": (["states", "year", "quarter", "district"], ["registered_user_counts"]),
}


def smart_title(text):
    words = text.title().split()
    return " ".join(w.lower() if (i > 0 and w.lower() in {"and", "of"}) else w
                    for i, w in enumerate(words))


def clean_state(value):
    text = " ".join(str(value).strip().lower().replace("-", " ").split())
    return smart_title(text)


def clean_district(value):
    text = str(value).strip().lower()
    if text.endswith(" district"):
        text = text[: -len(" district")]
    return smart_title(" ".join(text.split()))


def clean_df(df, name):
    """Cleans a raw (or already cleaned) PhonePe CSV. Safe to run twice."""
    key_cols, num_cols = FILES[name]
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    df = df.drop(columns=["period"], errors="ignore").drop_duplicates()
    df = df.dropna(subset=key_cols)
    for col in num_cols + ["year", "quarter"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=num_cols + ["year", "quarter"])
    df = df[(df[num_cols] >= 0).all(axis=1)]
    df["year"] = df["year"].astype(int)
    df["quarter"] = df["quarter"].astype(int)
    df = df[df["quarter"].between(1, 4)]
    df["states"] = df["states"].map(clean_state)
    if "district" in df.columns:
        df["district"] = df["district"].map(clean_district)
    for col in num_cols:
        if col.endswith("counts"):
            df[col] = df[col].round().astype("int64")
    df["period"] = df["year"].astype(str) + " Q" + df["quarter"].astype(str)
    return df.sort_values(["year", "quarter", "states"]).reset_index(drop=True)


def find_data_folder():
    base = Path(__file__).resolve().parent
    for folder in (base / "cleaned_data", base / "data", base,
                   Path.cwd() / "cleaned_data", Path.cwd() / "data", Path.cwd()):
        if all((folder / f"{n}.csv").exists() for n in FILES):
            return str(folder)
    return None


@st.cache_data(show_spinner="Loading data...")
def load_data(folder):
    return {n: clean_df(pd.read_csv(Path(folder) / f"{n}.csv"), n) for n in FILES}


def load_uploaded(files):
    found = {}
    for f in files:
        stem = re.sub(r"\s*\(\d+\)$", "", Path(f.name).stem).strip().lower()
        if stem in FILES:
            found[stem] = pd.read_csv(f)
    if len(found) < len(FILES):
        return None, [n for n in FILES if n not in found]
    return {n: clean_df(found[n], n) for n in FILES}, []


@st.cache_data(show_spinner=False)
def load_geojson():
    try:
        with urllib.request.urlopen(GEOJSON_URL, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def lakh_crore(value):
    return f"₹{value / 1e12:,.2f} L Cr"


def billions(value):
    return f"{value / 1e9:,.2f} B"


def latest_users(df):
    """Registered users are cumulative, so use only the latest period selected."""
    if df.empty:
        return 0
    last = df[["year", "quarter"]].drop_duplicates().sort_values(["year", "quarter"]).iloc[-1]
    mask = (df["year"] == last["year"]) & (df["quarter"] == last["quarter"])
    return int(df.loc[mask, "registered_user_counts"].sum())


def period_sum(df, cols):
    out = df.groupby(["year", "quarter", "period"], as_index=False)[cols].sum()
    return out.sort_values(["year", "quarter"])


# ---------------------------------------------------------------- data
folder = find_data_folder()
if folder:
    data = load_data(folder)
else:
    st.warning("The six CSV files were not found next to app.py. Upload them here instead "
               "(aggregated_transaction, aggregated_user, map_transaction, map_user, "
               "top_transaction, top_user).")
    uploads = st.file_uploader("Upload all six CSV files", type="csv", accept_multiple_files=True)
    if not uploads:
        st.stop()
    data, missing = load_uploaded(uploads)
    if data is None:
        st.info("Still missing: " + ", ".join(missing))
        st.stop()

# ---------------------------------------------------------------- sidebar
st.sidebar.title("💜 Filters")
all_years = sorted(data["aggregated_transaction"]["year"].unique())
all_states = sorted(data["aggregated_transaction"]["states"].unique())

years = st.sidebar.multiselect("Year", all_years, default=all_years)
quarters = st.sidebar.multiselect("Quarter", [1, 2, 3, 4], default=[1, 2, 3, 4])
states = st.sidebar.multiselect("State", all_states, default=all_states)

if not years or not quarters or not states:
    st.warning("Select at least one year, quarter and state in the sidebar.")
    st.stop()


def filt(df):
    return df[df["year"].isin(years) & df["quarter"].isin(quarters) & df["states"].isin(states)]


at, au = filt(data["aggregated_transaction"]), filt(data["aggregated_user"])
mt, mu = filt(data["map_transaction"]), filt(data["map_user"])
tt, tu = filt(data["top_transaction"]), filt(data["top_user"])

if at.empty:
    st.warning("No data for this combination of filters.")
    st.stop()

# ---------------------------------------------------------------- header + KPIs
st.title("PhonePe Pulse: Digital Payments in India")
st.caption("Source: PhonePe Pulse data, 2018 to 2022  |  App version 2  |  Data loaded from: "
           + (folder if folder else "uploaded files"))

total_count, total_amount = at["trans_counts"].sum(), at["amount"].sum()
users_now = latest_users(mu)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total transactions", billions(total_count))
c2.metric("Total value", lakh_crore(total_amount))
c3.metric("Average transaction", f"₹{total_amount / total_count:,.0f}")
c4.metric("Registered users (latest period)", f"{users_now / 1e6:,.1f} M")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Overview", "Transactions", "Users", "Geography", "Insights"])

# ---------------------------------------------------------------- overview
with tab1:
    yearly = at.groupby("year", as_index=False)[["trans_counts", "amount"]].sum()
    yearly["amount_lcr"] = yearly["amount"] / 1e12
    yearly["count_b"] = yearly["trans_counts"] / 1e9
    a, b = st.columns(2)
    fig = px.bar(yearly, x="year", y="amount_lcr", text_auto=".2f",
                 title="Transaction value by year (₹ lakh crore)",
                 color_discrete_sequence=[PURPLE])
    fig.update_xaxes(type="category")
    a.plotly_chart(fig, use_container_width=True)
    fig = px.bar(yearly, x="year", y="count_b", text_auto=".2f",
                 title="Transaction count by year (billions)",
                 color_discrete_sequence=["#F5A623"])
    fig.update_xaxes(type="category")
    b.plotly_chart(fig, use_container_width=True)

    q = period_sum(at, ["amount"])
    q["amount_lcr"] = q["amount"] / 1e12
    fig = px.line(q, x="period", y="amount_lcr", markers=True,
                  title="Quarterly transaction value (₹ lakh crore)",
                  color_discrete_sequence=[PURPLE])
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------- transactions
with tab2:
    by_type = at.groupby("trans_type", as_index=False)[["trans_counts", "amount"]].sum()
    a, b = st.columns(2)
    a.plotly_chart(px.pie(by_type, names="trans_type", values="amount", hole=0.45,
                          title="Share of value by transaction type"),
                   use_container_width=True)
    b.plotly_chart(px.pie(by_type, names="trans_type", values="trans_counts", hole=0.45,
                          title="Share of count by transaction type"),
                   use_container_width=True)

    ty = at.groupby(["year", "trans_type"], as_index=False)["amount"].sum()
    ty["amount_lcr"] = ty["amount"] / 1e12
    fig = px.bar(ty, x="year", y="amount_lcr", color="trans_type", barmode="stack",
                 title="Value by transaction type and year (₹ lakh crore)")
    fig.update_xaxes(type="category")
    st.plotly_chart(fig, use_container_width=True)

    top_states = (at.groupby("states", as_index=False)["amount"].sum()
                  .nlargest(10, "amount").sort_values("amount"))
    top_states["amount_lcr"] = top_states["amount"] / 1e12
    st.plotly_chart(px.bar(top_states, x="amount_lcr", y="states", orientation="h",
                           title="Top 10 states by value (₹ lakh crore)",
                           color_discrete_sequence=[PURPLE]),
                    use_container_width=True)

# ---------------------------------------------------------------- users
with tab3:
    ut = period_sum(mu, ["registered_user_counts"])
    ut["users_m"] = ut["registered_user_counts"] / 1e6
    # only complete periods: the sum over the selected states for each quarter
    st.plotly_chart(px.line(ut, x="period", y="users_m", markers=True,
                            title="Registered users by quarter (millions)",
                            color_discrete_sequence=[PURPLE]),
                    use_container_width=True)

    a, b = st.columns(2)
    if not au.empty:
        last = au[["year", "quarter"]].drop_duplicates().sort_values(["year", "quarter"]).iloc[-1]
        latest_au = au[(au["year"] == last["year"]) & (au["quarter"] == last["quarter"])]
        brands = (latest_au.groupby("brand", as_index=False)["user_counts"].sum()
                  .sort_values("user_counts", ascending=False))
        brands["share_pct"] = brands["user_counts"] / brands["user_counts"].sum() * 100
        a.plotly_chart(px.bar(brands.head(10), x="brand", y="share_pct", text_auto=".1f",
                              title=f"Device brand share % ({int(last['year'])} Q{int(last['quarter'])})",
                              color_discrete_sequence=["#F5A623"]),
                       use_container_width=True)
    if not mu.empty:
        lm = mu[(mu["year"] == mu["year"].max())]
        lm = lm[lm["quarter"] == lm["quarter"].max()]
        top_u = (lm.groupby("states", as_index=False)["registered_user_counts"].sum()
                 .nlargest(10, "registered_user_counts").sort_values("registered_user_counts"))
        top_u["users_m"] = top_u["registered_user_counts"] / 1e6
        b.plotly_chart(px.bar(top_u, x="users_m", y="states", orientation="h",
                              title="Top 10 states by registered users (millions, latest period)",
                              color_discrete_sequence=[PURPLE]),
                       use_container_width=True)

# ---------------------------------------------------------------- geography
with tab4:
    metric = st.selectbox("Map metric", ["Transaction value", "Transaction count", "Registered users"])
    if metric == "Transaction value":
        geo_df = at.groupby("states", as_index=False)["amount"].sum().rename(columns={"amount": "value"})
        geo_df["value"] = geo_df["value"] / 1e12
        label = "₹ lakh crore"
    elif metric == "Transaction count":
        geo_df = at.groupby("states", as_index=False)["trans_counts"].sum().rename(columns={"trans_counts": "value"})
        geo_df["value"] = geo_df["value"] / 1e9
        label = "billions"
    else:
        last_period = mu[(mu["year"] == mu["year"].max())]
        last_period = last_period[last_period["quarter"] == last_period["quarter"].max()]
        geo_df = last_period.groupby("states", as_index=False)["registered_user_counts"].sum()
        geo_df = geo_df.rename(columns={"registered_user_counts": "value"})
        geo_df["value"] = geo_df["value"] / 1e6
        label = "millions"

    geo_df["geo_state"] = geo_df["states"].replace(GEO_NAMES)
    geo_df = geo_df.groupby("geo_state", as_index=False)["value"].sum()

    geojson = load_geojson()
    if geojson is not None:
        fig = px.choropleth(geo_df, geojson=geojson, locations="geo_state",
                            featureidkey="properties.ST_NM", color="value",
                            color_continuous_scale="Purples",
                            labels={"value": label}, title=f"{metric} by state ({label})")
        fig.update_geos(fitbounds="locations", visible=False)
        fig.update_layout(margin=dict(l=0, r=0, t=50, b=0), height=600)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Could not download the India map (internet needed), showing a bar chart instead.")
        bar = geo_df.sort_values("value", ascending=False).head(15)
        st.plotly_chart(px.bar(bar, x="geo_state", y="value", labels={"value": label}),
                        use_container_width=True)

    a, b = st.columns(2)
    dist = (mt.groupby(["states", "district"], as_index=False)["amount"].sum()
            .nlargest(10, "amount"))
    dist["amount_lcr"] = (dist["amount"] / 1e12).round(2)
    a.subheader("Top 10 districts by value (₹ lakh crore)")
    a.dataframe(dist[["district", "states", "amount_lcr"]].reset_index(drop=True),
                use_container_width=True)
    topd = (tt.groupby(["states", "district"], as_index=False)["amount"].sum()
            .nlargest(10, "amount"))
    topd["amount_lcr"] = (topd["amount"] / 1e12).round(2)
    b.subheader("Top districts (PhonePe 'top' view)")
    b.dataframe(topd[["district", "states", "amount_lcr"]].reset_index(drop=True),
                use_container_width=True)

# ---------------------------------------------------------------- insights
with tab5:
    st.subheader("Key insights from the selected data")
    state_tot = at.groupby("states")["amount"].sum().sort_values(ascending=False)
    type_tot = at.groupby("trans_type")["amount"].sum().sort_values(ascending=False)
    type_cnt = at.groupby("trans_type")["trans_counts"].sum().sort_values(ascending=False)

    st.markdown(f"- **Top state by value:** {state_tot.index[0]} "
                f"({state_tot.iloc[0] / state_tot.sum() * 100:.1f}% of selected value).")
    if len(state_tot) >= 5:
        st.markdown(f"- **Top 5 states** hold {state_tot.head(5).sum() / state_tot.sum() * 100:.1f}% of value.")
    st.markdown(f"- **{type_tot.index[0]}** is the largest type by value "
                f"({type_tot.iloc[0] / type_tot.sum() * 100:.1f}%).")
    st.markdown(f"- **{type_cnt.index[0]}** is the largest type by count "
                f"({type_cnt.iloc[0] / type_cnt.sum() * 100:.1f}%).")

    yearly_tot = at.groupby("year")["amount"].sum().sort_index()
    if len(yearly_tot) >= 2 and yearly_tot.iloc[-2] > 0:
        growth = (yearly_tot.iloc[-1] / yearly_tot.iloc[-2] - 1) * 100
        st.markdown(f"- **Value growth {yearly_tot.index[-2]} to {yearly_tot.index[-1]}:** {growth:,.0f}%.")

    st.divider()
    st.subheader("What share of India uses PhonePe?")
    population = st.number_input("India population (editable estimate)", min_value=1,
                                 value=1_410_000_000, step=10_000_000)
    all_users = latest_users(data["map_user"])
    st.metric("Registered users, latest period (all states)", f"{all_users / 1e6:,.1f} M")
    st.metric("Share of India's population", f"{all_users / population * 100:.1f}%")
    st.caption("Registered accounts are not the same as active people, so the real share may be lower.")
