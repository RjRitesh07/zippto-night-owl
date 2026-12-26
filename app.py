from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    return pd.read_parquet(Path(__file__).parent / "dashboard_data.parquet")

df = load()
st.title("Zippto Night Owl")
st.caption("Cleaned, delivered orders. Night = 00:00-04:00 IST. Launch = 28 Sep 2026. "
           "Margin includes night store cost, shared across each store-week's night orders.")

# Filters
st.sidebar.header("Filters")
def pick(label, col, default=None):
    options = sorted(df[col].unique())
    return st.sidebar.multiselect(label, options, default=default or options)

launch_weeks = sorted(df.loc[df.since_launch, "week"].unique())
cities = pick("City", "city")
bands = pick("Hour band", "hour_band")
weeks = pick("Week starting (default: since launch)", "week", launch_weeks)
groups = pick("Experiment group", "experiment_group")

f = df[df.city.isin(cities) & df.hour_band.isin(bands)
       & df.week.isin(weeks) & df.experiment_group.isin(groups)]
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

def repeat_rate(d):
    return 100 * (d.customer.value_counts() >= 2).mean()

def summarise(d, by):
    g = d.groupby(by)
    out = g.agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                margin_per_order=("margin", "mean"), on_time_pct=("on_time", "mean"))
    out["on_time_pct"] *= 100
    per_customer = d.groupby([by, "customer"]).size()
    out["repeat_pct"] = (per_customer >= 2).groupby(level=0).mean() * 100
    return out.round(2)

# Headline numbers
c = st.columns(6)
c[0].metric("Orders", f"{len(f):,}")
c[1].metric("GMV", f"₹{f.gmv.sum()/1e7:.2f} cr")
c[2].metric("AOV", f"₹{f.gmv.mean():.2f}")
c[3].metric("Margin / order", f"₹{f.margin.mean():.2f}")
c[4].metric("Repeat rate", f"{repeat_rate(f):.2f}%")
c[5].metric("On-time", f"{100*f.on_time.mean():.2f}%")

st.subheader("Weekly trend")
weekly = summarise(f, "week")
metric = st.selectbox("Metric", weekly.columns, index=3)
st.line_chart(weekly[metric])

st.subheader("Compare")
by = st.radio("Break down by", ["hour_band", "city", "experiment_group"], horizontal=True)
table = summarise(f, by)
st.bar_chart(table["margin_per_order"])
st.dataframe(table, width="stretch")

# Drill-down: city -> store -> day -> order
st.subheader("Drill down")
city = st.selectbox("1. City", sorted(f.city.unique()))
in_city = f[f.city == city]
st.dataframe(summarise(in_city, "store_id"), width="stretch")
store = st.selectbox("2. Store", sorted(in_city.store_id.unique()))
in_store = in_city[in_city.store_id == store].assign(day=lambda d: d.created_ist.dt.date)
days = summarise(in_store, "day")
st.dataframe(days, width="stretch")
day = st.selectbox("3. Day", days.index)
st.dataframe(in_store[in_store.day == day][
    ["order_id", "created_ist", "hour_band", "experiment_group", "gmv", "refund_amt", "on_time", "margin"]
].sort_values("created_ist"), width="stretch", hide_index=True)
