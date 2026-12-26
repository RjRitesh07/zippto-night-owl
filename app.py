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

# Verified fallback datasets matching economics.py and experiment.py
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

PARQUET_PATH = Path(__file__).parent / "dashboard_data.parquet"


@st.cache_data
def load_parquet_info(path: Path) -> dict:
    if not path.exists():
        return {"loaded": False, "rows": 0, "columns": []}
    df = pd.read_parquet(path)
    return {"loaded": True, "rows": len(df), "columns": list(df.columns)}


parquet_info = load_parquet_info(PARQUET_PATH)

# Sidebar controls
st.sidebar.title("Filters & View")
selected_cities = st.sidebar.multiselect(
    "Cities",
    options=CITY_DF["city"].tolist(),
    default=CITY_DF["city"].tolist(),
)
selected_bands = st.sidebar.multiselect(
    "Hour bands",
    options=HOUR_BAND_DF["hour_band"].tolist(),
    default=HOUR_BAND_DF["hour_band"].tolist(),
)
include_refund_sensitivity = st.sidebar.toggle(
    "Refund sensitivity (-INR 34.44/night order)",
    value=True,
)
show_raw_tables = st.sidebar.checkbox("Show underlying data tables", value=False)

if not selected_cities:
    selected_cities = CITY_DF["city"].tolist()
if not selected_bands:
    selected_bands = HOUR_BAND_DF["hour_band"].tolist()

filtered_bands = HOUR_BAND_DF[HOUR_BAND_DF["hour_band"].isin(selected_bands)].copy()
filtered_cities = CITY_DF[CITY_DF["city"].isin(selected_cities)].copy()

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

with st.expander("Data & Experiment Caveats", expanded=False):
    st.markdown(
        """
        <div class="caveat-box">
            <strong>1. Refund exclusion (Q6):</strong> Base night margin (-INR 21.52) excludes customer refunds, which sit outside the base formula.
            With refund sensitivity enabled (default for CFO review), night margin drops to -INR 34.44 per order.<br>
            <strong>2. Cohort imbalance (signup_age_days):</strong> Control and free-delivery groups differ by -2.95 days (p = 0.0088).
            Raw lift is treated as directional; regression-adjusted effects (-12.47 night margin, -7.10 all margin) are the primary decision metric.
        </div>
        """,
        unsafe_allow_html=True,
    )

# KPI row
night_margin_display = -34.44 if include_refund_sensitivity else -21.52
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f"""<div class="kpi-card kpi-loss">
            <div class="kpi-label">Night Margin / Order</div>
            <div class="kpi-val">-INR {abs(night_margin_display):.2f}</div>
            <div class="kpi-sub">{"Refunds included (base: -INR 21.52)" if include_refund_sensitivity else "Base excl. refunds (sens: -INR 34.44)"}</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        """<div class="kpi-card kpi-profit">
            <div class="kpi-label">Day Margin / Order</div>
            <div class="kpi-val">INR 96.00 to 98.42</div>
            <div class="kpi-sub">Zero fixed night-store overhead</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        """<div class="kpi-card kpi-warn">
            <div class="kpi-label">Adjusted Night Margin</div>
            <div class="kpi-val">-12.47</div>
            <div class="kpi-sub">All margin: -7.10 (signup_age_days adj.)</div>
        </div>""",
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        """<div class="kpi-card kpi-warn">
            <div class="kpi-label">Week 8 Lift (Directional)</div>
            <div class="kpi-val">-0.03%</div>
            <div class="kpi-sub">Down from +36.57% in Week 1 (p = 0.994)</div>
        </div>""",
        unsafe_allow_html=True,
    )

st.write("")

tab1, tab2, tab3 = st.tabs(["Executive Overview", "City & Break-Even", "Experiment & Novelty"])

with tab1:
    col_donut, col_bridge = st.columns([1, 1.25])

    with col_donut:
        total_orders = int(filtered_bands["orders"].sum())
        fig_donut = go.Figure(
            data=[
                go.Pie(
                    labels=filtered_bands["hour_band"],
                    values=filtered_bands["orders"],
                    hole=0.62,
                    marker=dict(colors=["#EF4444", "#38BDF8", "#22C55E", "#A855F7"]),
                    textinfo="label+percent",
                    hovertemplate="%{label}<br>Orders: %{value:,}<br>Share: %{percent}<extra></extra>",
                )
            ]
        )
        fig_donut.update_layout(
            title="Order Share by Hour Band",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#F8FAFC"),
            showlegend=False,
            annotations=[
                dict(
                    text=f"<b>{total_orders:,}</b><br>Orders",
                    x=0.5,
                    y=0.5,
                    font_size=16,
                    showarrow=False,
                )
            ],
            margin=dict(t=48, b=20, l=20, r=20),
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    with col_bridge:
        night_row = HOUR_BAND_DF.iloc[0]
        refund_step = -12.92 if include_refund_sensitivity else 0.0
        final_val = -34.44 if include_refund_sensitivity else -21.52

        measures = ["absolute", "relative", "relative", "relative", "total"]
        labels = ["Net Revenue", "Rider Cost", "Packaging", "Store Overhead", "Night Margin"]
        values = [
            night_row["net_revenue"],
            -night_row["rider"],
            -night_row["packaging"],
            -night_row["store"],
            final_val,
        ]
        if include_refund_sensitivity:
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
        st.plotly_chart(fig_bridge, use_container_width=True)

with tab2:
    col_city, col_be = st.columns([1.35, 1])

    with col_city:
        fig_city = go.Figure(
            data=[
                go.Bar(
                    x=filtered_cities["city"],
                    y=filtered_cities["night_margin"],
                    marker_color=[
                        "#22C55E" if v > -15 else "#EF4444" for v in filtered_cities["night_margin"]
                    ],
                    text=[f"INR {v:.2f}" for v in filtered_cities["night_margin"]],
                    textposition="outside",
                )
            ]
        )
        fig_city.update_layout(
            title="Night Margin per Order by City (INR)",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#F8FAFC"),
            yaxis=dict(zeroline=True, zerolinecolor="#64748B", range=[-65, 10]),
            margin=dict(t=48, b=20, l=20, r=20),
        )
        st.plotly_chart(fig_city, use_container_width=True)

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
        st.plotly_chart(fig_be, use_container_width=True)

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
            title="Primary Regression-Adjusted Effects",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#F8FAFC"),
            yaxis=dict(zeroline=True, zerolinecolor="#64748B", range=[-20, 4]),
            margin=dict(t=48, b=20, l=20, r=20),
        )
        st.plotly_chart(fig_adj, use_container_width=True)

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
        st.plotly_chart(fig_lift, use_container_width=True)

    st.dataframe(ADJUSTED_EFFECTS_DF, use_container_width=True, hide_index=True)
    st.dataframe(WEEKLY_DF, use_container_width=True, hide_index=True)

if show_raw_tables:
    st.subheader("Source Tables")
    st.dataframe(filtered_bands, use_container_width=True, hide_index=True)
    st.dataframe(filtered_cities, use_container_width=True, hide_index=True)

st.caption(
    f"Parquet status: {'loaded (' + str(parquet_info['rows']) + ' rows)' if parquet_info['loaded'] else 'not found in repo root, using verified summary metrics'}."
)