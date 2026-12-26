from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl | Executive Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
        .hero-card {
            background: linear-gradient(135deg, #111827 0%, #1E293B 100%);
            border: 1px solid #334155;
            border-left: 4px solid #38BDF8;
            border-radius: 12px;
            padding: 1.1rem 1.35rem;
            margin-bottom: 1rem;
        }
        .kpi-card {
            background: #111827;
            border: 1px solid #1F2937;
            border-radius: 12px;
            padding: 0.9rem 1.05rem;
            font-variant-numeric: tabular-nums;
        }
        .kpi-loss { border-left: 4px solid #EF4444; }
        .kpi-profit { border-left: 4px solid #22C55E; }
        .kpi-warn { border-left: 4px solid #F59E0B; }
        .kpi-label { color: #94A3B8; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; }
        .kpi-val { color: #F8FAFC; font-size: 1.55rem; font-weight: 700; margin: 0.15rem 0; }
        .kpi-sub { color: #CBD5E1; font-size: 0.82rem; }
        .caveat-box {
            background: rgba(245, 158, 11, 0.10);
            border: 1px solid rgba(245, 158, 11, 0.35);
            border-radius: 10px;
            padding: 0.75rem 1rem;
            color: #FDE68A;
            font-size: 0.9rem;
            line-height: 1.5;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Verified results from economics.py and experiment.py (not affected by filters)
HOUR_BAND_DF = pd.DataFrame(
    {
        "hour_band": ["1) 00-04 night", "3) 06-12", "4) 12-18", "5) 18-24"],
        "orders": [29343, 30545, 49634, 64204],
        "gmv": [475.1, 573.5, 577.3, 574.6],
        "discount": [10.8, 11.6, 11.7, 11.8],
        "net_revenue": [113.7, 138.6, 139.4, 138.8],
        "rider": [58.0, 34.0, 34.0, 35.8],
        "packaging": [7.0, 7.0, 7.0, 7.0],
        "store": [70.2, 0.0, 0.0, 0.0],
        "margin": [-21.52, 97.61, 98.42, 96.00],
    }
)

CITY_DF = pd.DataFrame(
    {
        "city": ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"],
        "night_margin": [-1.77, -9.41, -50.65, -52.14],
        "morning_margin": [97.70, 97.62, 98.12, 96.94],
        "afternoon_margin": [98.93, 97.93, 98.86, 97.84],
        "evening_margin": [95.16, 96.31, 96.42, 96.68],
    }
)

WEEKLY_DF = pd.DataFrame(
    {
        "week": ["Week 1", "Week 2", "Week 3", "Week 4", "Week 5", "Week 6", "Week 7", "Week 8"],
        "control": [0.0794, 0.0789, 0.0851, 0.0790, 0.0801, 0.0815, 0.0819, 0.0843],
        "free_delivery": [0.1084, 0.1003, 0.0954, 0.0904, 0.0883, 0.0917, 0.0880, 0.0842],
        "lift_pct": [36.57, 27.19, 12.05, 14.42, 10.19, 12.51, 7.47, -0.03],
        "p_value": [0.0000, 0.0000, 0.0023, 0.0004, 0.0112, 0.0017, 0.0620, 0.9940],
    }
)

ADJUSTED_EFFECTS_DF = pd.DataFrame(
    {
        "metric": ["Night Margin / User", "All-Hours Margin / User"],
        "adjusted_effect": [-12.47, -7.10],
        "interpretation": [
            "Primary adjusted takeaway after controlling for signup_age_days",
            "Primary adjusted takeaway across total cohort activity",
        ],
    }
)

@st.cache_data
def load():
    return pd.read_parquet(Path(__file__).parent / "dashboard_data.parquet")


df = load()
NIGHT = "00-04 night"

# Sidebar filters
st.sidebar.title("Filters & View")


def pick(label, col, default=None):
    options = sorted(df[col].unique())
    return st.sidebar.multiselect(label, options, default=default or options)


launch_weeks = sorted(df.loc[df.since_launch, "week"].unique())
cities = pick("Cities", "city")
bands = pick("Hour bands", "hour_band")
weeks = pick("Week starting (default: since launch)", "week", launch_weeks)
groups = pick("Experiment group", "experiment_group")
show_refunds = st.sidebar.toggle("Refund sensitivity (deduct full refunds)", value=False)

f = df[df.city.isin(cities) & df.hour_band.isin(bands)
       & df.week.isin(weeks) & df.experiment_group.isin(groups)].copy()
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()
if show_refunds:
    f["margin"] = f.margin - f.refund_amt


def summarise(d, by):
    g = d.groupby(by)
    out = g.agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                margin_per_order=("margin", "mean"), on_time_pct=("on_time", "mean"))
    out["on_time_pct"] *= 100
    repeat = d.groupby([by, "customer"]).size() >= 2
    out["repeat_pct"] = repeat.groupby(level=0).mean() * 100
    return out.round(2)


# Header
st.markdown(
    """
    <div class="hero-card">
        <h2 style="margin:0;color:#F8FAFC;">Zippto Night Owl Economics &amp; Free-Delivery Experiment</h2>
        <p style="margin:0.35rem 0 0 0;color:#94A3B8;">
            00:00 to 04:00 dark-store unit economics, city break-even gaps, and 8-week novelty decay (CFO review view)
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("Data & Experiment Caveats"):
    st.markdown(
        """<div class="caveat-box">
        <strong>Refunds:</strong> base margin follows the cost sheet and does not deduct refunds. The sidebar toggle shows the stricter view.<br>
        <strong>Balance:</strong> groups differ by about 3 days in signup age (p = 0.0088). Adjusting for it does not change the conclusion.<br>
        <strong>Experiment tab:</strong> covers the whole experiment, so sidebar filters do not change it.
        </div>""",
        unsafe_allow_html=True,
    )

# KPI cards (all follow the filters)
repeat_pct = 100 * (f.customer.value_counts() >= 2).mean()
margin = f.margin.mean()
cards = [
    ("Orders", f"{len(f):,}", "kpi-warn"),
    ("GMV", f"INR {f.gmv.sum() / 1e7:.2f} cr", "kpi-warn"),
    ("AOV", f"INR {f.gmv.mean():.2f}", "kpi-warn"),
    ("Margin / order", f"INR {margin:.2f}", "kpi-loss" if margin < 0 else "kpi-profit"),
    ("Repeat rate", f"{repeat_pct:.2f}%", "kpi-warn"),
    ("On-time", f"{100 * f.on_time.mean():.2f}%", "kpi-warn"),
]
for row in (cards[:3], cards[3:]):
    for col, (label, value, style) in zip(st.columns(3), row):
        col.markdown(
            f'<div class="kpi-card {style}"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-val">{value}</div></div>',
            unsafe_allow_html=True,
        )
    st.write("")

tab1, tab2, tab3, tab4 = st.tabs(
    ["Executive Overview", "City & Break-Even", "Experiment & Novelty", "Trend & Drill-down"])

with tab1:
    col_donut, col_bridge = st.columns([1, 1.25])

    with col_donut:
        share = f.hour_band.value_counts().sort_index()
        colors = {NIGHT: "#EF4444", "06-12": "#38BDF8", "12-18": "#22C55E", "18-24": "#A855F7"}
        fig_donut = go.Figure(go.Pie(
            labels=share.index, values=share.values, hole=0.62, sort=False,
            marker=dict(colors=[colors.get(b, "#64748B") for b in share.index]),
            textinfo="label+percent"))
        fig_donut.update_layout(
            title="Order Share by Hour Band", showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#F8FAFC"),
            margin=dict(t=48, b=20, l=20, r=20))
        st.plotly_chart(fig_donut, width="stretch")
        st.caption("Bridge on the right: all night orders since launch (not filtered).")

    with col_bridge:
        night_row = HOUR_BAND_DF.iloc[0]
        refund_step = -12.92 if show_refunds else 0.0
        final_val = -34.44 if show_refunds else -21.52

        measures = ["absolute", "relative", "relative", "relative", "total"]
        labels = ["Net Revenue", "Rider Cost", "Packaging", "Store Overhead", "Night Margin"]
        values = [
            night_row["net_revenue"],
            -night_row["rider"],
            -night_row["packaging"],
            -night_row["store"],
            final_val,
        ]
        if show_refunds:
            measures.insert(4, "relative")
            labels.insert(4, "Refund Impact")
            values.insert(4, refund_step)

        fig_bridge = go.Figure(
            go.Waterfall(
                orientation="v",
                measure=measures,
                x=labels,
                y=values,
                text=[
                    f"{v:+.1f}" if 0 < i < len(values) - 1 else f"{v:.1f}"
                    for i, v in enumerate(values)
                ],
                textposition="outside",
                connector=dict(line=dict(color="#475569")),
                increasing=dict(marker=dict(color="#22C55E")),
                decreasing=dict(marker=dict(color="#EF4444")),
                totals=dict(marker=dict(color="#F97316")),
            )
        )
        fig_bridge.update_layout(
            title="Night Order Unit Economics Bridge (INR / order)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#F8FAFC"),
            yaxis_title="INR per order",
            margin=dict(t=48, b=20, l=20, r=20),
        )
        st.plotly_chart(fig_bridge, width="stretch")

with tab2:
    col_city, col_be = st.columns([1.35, 1])

    with col_city:
        night = f[f.hour_band == NIGHT].groupby("city").margin.mean().sort_values(ascending=False)
        if night.empty:
            st.info("Select the night hour band and weeks since launch to compare cities.")
        else:
            fig_city = go.Figure(go.Bar(
                x=night.index, y=night.values,
                marker_color=["#22C55E" if v >= 0 else "#EF4444" for v in night.values],
                text=[f"INR {v:.2f}" for v in night.values], textposition="outside"))
            fig_city.update_layout(
                title="Night Margin per Order by City (INR)",
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#F8FAFC"), margin=dict(t=48, b=20, l=20, r=20))
            st.plotly_chart(fig_city, width="stretch")

    with col_be:
        fig_be = go.Figure(
            data=[
                go.Bar(
                    name="Actual",
                    x=["Orders / Store / Night"],
                    y=[32.7],
                    marker_color="#38BDF8",
                    text=["32.7"],
                    textposition="outside",
                ),
                go.Bar(
                    name="Break-Even Needed",
                    x=["Orders / Store / Night"],
                    y=[47.2],
                    marker_color="#F59E0B",
                    text=["47.2"],
                    textposition="outside",
                ),
            ]
        )
        fig_be.update_layout(
            barmode="group",
            title="Night Break-Even Volume Gap (32.7 vs 47.2)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#F8FAFC"),
            yaxis=dict(range=[0, 58]),
            margin=dict(t=48, b=20, l=20, r=20),
        )
        st.plotly_chart(fig_be, width="stretch")

with tab3:
    col_adj, col_lift = st.columns([1, 1.4])

    with col_adj:
        fig_adj = go.Figure(
            data=[
                go.Bar(
                    x=ADJUSTED_EFFECTS_DF["metric"],
                    y=ADJUSTED_EFFECTS_DF["adjusted_effect"],
                    marker_color=["#EF4444", "#F59E0B"],
                    text=[f"{v:.2f}" for v in ADJUSTED_EFFECTS_DF["adjusted_effect"]],
                    textposition="outside",
                )
            ]
        )
        fig_adj.update_layout(
            title="Free minus Control, INR per Assigned User (8 weeks)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#F8FAFC"),
            yaxis=dict(zeroline=True, zerolinecolor="#64748B", range=[-20, 4]),
            margin=dict(t=48, b=20, l=20, r=20),
        )
        st.plotly_chart(fig_adj, width="stretch")

    with col_lift:
        fig_lift = go.Figure()
        fig_lift.add_trace(
            go.Scatter(
                x=WEEKLY_DF["week"],
                y=WEEKLY_DF["control"],
                mode="lines+markers",
                name="Control (INR 25 fee)",
                line=dict(color="#94A3B8", width=2.5),
            )
        )
        fig_lift.add_trace(
            go.Scatter(
                x=WEEKLY_DF["week"],
                y=WEEKLY_DF["free_delivery"],
                mode="lines+markers",
                name="Free Delivery (INR 0 fee)",
                line=dict(color="#22C55E", width=3),
            )
        )
        fig_lift.update_layout(
            title="Weekly Night Orders per User (Directional Raw Lift)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#F8FAFC"),
            yaxis_title="Orders per user",
            margin=dict(t=48, b=20, l=20, r=20),
        )
        st.plotly_chart(fig_lift, width="stretch")

    st.dataframe(ADJUSTED_EFFECTS_DF, width="stretch", hide_index=True)
    st.dataframe(WEEKLY_DF, width="stretch", hide_index=True)

with tab4:
    weekly = summarise(f, "week")
    metric = st.selectbox("Weekly metric", weekly.columns, index=3)
    st.line_chart(weekly[metric])

    by = st.radio("Break down by", ["hour_band", "city", "experiment_group"], horizontal=True)
    st.dataframe(summarise(f, by), width="stretch")

    st.subheader("Drill down: city, store, day, order")
    city_name = st.selectbox("1. City", sorted(f.city.unique()))
    in_city = f[f.city == city_name]
    st.dataframe(summarise(in_city, "store_id"), width="stretch")
    store = st.selectbox("2. Store", sorted(in_city.store_id.unique()))
    in_store = in_city[in_city.store_id == store].assign(day=lambda d: d.created_ist.dt.date)
    days = summarise(in_store, "day")
    st.dataframe(days, width="stretch")
    day = st.selectbox("3. Day", days.index)
    cols = ["order_id", "created_ist", "hour_band", "experiment_group", "gmv",
            "refund_amt", "on_time", "margin"]
    st.dataframe(in_store[in_store.day == day][cols].sort_values("created_ist"),
                 width="stretch", hide_index=True)