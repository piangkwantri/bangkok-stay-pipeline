"""Bangkok Short-Stay Market dashboard.

Run locally (from the repository root):
    streamlit run dashboard/app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
INCOMPLETE_SNAPSHOT = pd.Timestamp("2026-03-30")   # see README: incomplete source scrape
MIN_LISTINGS_FOR_MEDIAN = 20                         # fewer listings -> median is too noisy to show

BLUE = "#257de0"
MUTED = "#b6c2cf"
SEQUENTIAL = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
TIER_ORDER = ["Needs attention", "Watch", "Healthy", "New"]
TIER_ICON = {"Needs attention": "🔴", "Watch": "🟡", "Healthy": "🟢", "New": "⚪"}

st.set_page_config(page_title="Bangkok Short-Stay Market", page_icon="🏙️", layout="wide")


@st.cache_data
def load():
    summary = pd.read_parquet(DATA / "snapshot_summary.parquet")
    districts = pd.read_parquet(DATA / "district_snapshot.parquet")
    hosts = pd.read_parquet(DATA / "host_health.parquet")
    geo = json.loads((DATA / "districts.geojson").read_text())
    for df in (summary, districts):
        df["snapshot_date"] = pd.to_datetime(df["snapshot_date"])
    return summary, districts, hosts, geo


def last_checked() -> str:
    """Date of the latest pipeline run, written by src/export.py."""
    try:
        run = json.loads((DATA / "pipeline_run.json").read_text())
        return f" Checked for new data on {pd.Timestamp(run['checked_at']):%d %b %Y}."
    except (OSError, ValueError, KeyError):
        return ""


summary, districts, hosts, geo = load()
latest = summary["snapshot_date"].max()
cur = summary.loc[summary["snapshot_date"] == latest].iloc[0]

# ---------------------------------------------------------------- header
st.title("Bangkok Short-Stay Market")
st.caption(
    f"Quarterly snapshots of short-stay listings in Bangkok's 50 districts, "
    f"latest {latest:%d %b %Y}.{last_checked()} Built by a pipeline that runs monthly on GitHub Actions "
    "(Python → Parquet → DuckDB → dbt). "
    "Data: [Inside Airbnb](https://insideairbnb.com/get-the-data/), CC BY 4.0. "
    "[Source code](https://github.com/piangkwantri/bangkok-stay-pipeline)"
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Listings", f"{cur['listings']:,}")
k2.metric("Hosts", f"{cur['hosts']:,}")
k3.metric("Median nightly price", f"฿{cur['median_price_thb']:,.0f}")
k4.metric("Entire homes", f"{cur['share_entire_home']:.0%}")

tab_market, tab_map, tab_hosts, tab_quality = st.tabs(
    ["Market over time", "Districts", "Host health", "Data quality"]
)

# ---------------------------------------------------------------- market over time
with tab_market:
    st.subheader("Listings per snapshot")
    df = summary.copy()
    df["label"] = df["snapshot_date"].dt.strftime("%b %Y")
    colors = [MUTED if d == INCOMPLETE_SNAPSHOT else BLUE for d in df["snapshot_date"]]
    fig = go.Figure(go.Bar(
        x=df["label"], y=df["listings"], marker_color=colors,
        text=[f"{v:,}" for v in df["listings"]], textposition="outside",
        hovertemplate="%{x}<br>%{y:,} listings<extra></extra>",
    ))
    if INCOMPLETE_SNAPSHOT in set(df["snapshot_date"]):
        lbl = INCOMPLETE_SNAPSHOT.strftime("%b %Y")
        fig.add_annotation(x=lbl, y=df.loc[df["snapshot_date"] == INCOMPLETE_SNAPSHOT, "listings"].iloc[0],
                           text="Incomplete source data", showarrow=False, yshift=40,
                           font=dict(size=12))
    fig.update_layout(height=380, margin=dict(t=30, b=10, l=10, r=10), yaxis_title=None,
                      xaxis_title=None, yaxis=dict(rangemode="tozero"))
    st.plotly_chart(fig, width="stretch", theme="streamlit")
    st.caption(
        "The March 2026 snapshot (grey) is missing about half of the listings: 68% of them "
        "reappeared unchanged three months later, so it reflects a gap in data collection, "
        "not a real drop in supply."
    )
    with st.expander("Table view"):
        st.dataframe(
            df[["snapshot_date", "listings", "hosts", "median_price_thb", "new_listings",
                "removed_listings", "returned_listings"]],
            hide_index=True, width="stretch",
            column_config={"snapshot_date": st.column_config.DateColumn("Snapshot"),
                           "median_price_thb": st.column_config.NumberColumn("Median price (฿)", format="%.0f")},
        )

# ---------------------------------------------------------------- districts
with tab_map:
    metrics = {
        "Median nightly price (฿)": "median_price_thb",
        "Number of listings": "listings",
        "Average review score": "avg_review_score",
    }
    c1, c2 = st.columns(2)
    snapshots = sorted(districts["snapshot_date"].unique(), reverse=True)
    snap = c1.selectbox("Snapshot", snapshots, format_func=lambda d: pd.Timestamp(d).strftime("%d %b %Y"))
    metric_label = c2.selectbox("Measure", list(metrics))
    metric = metrics[metric_label]
    if pd.Timestamp(snap) == INCOMPLETE_SNAPSHOT:
        st.warning("This snapshot is incomplete in the source data; district figures are understated.")

    d = districts.loc[districts["snapshot_date"] == snap].copy()
    if metric != "listings":
        d.loc[d["listings"] < MIN_LISTINGS_FOR_MEDIAN, metric] = None

    # Drawn from the district shapes alone (no map tiles), so it loads fast and never breaks.
    fig = px.choropleth(
        d, geojson=geo, locations="district", featureidkey="properties.neighbourhood",
        color=metric, color_continuous_scale=SEQUENTIAL, hover_name="district",
        hover_data={"district": False, "listings": ":,", "median_price_thb": ":,.0f", "avg_review_score": ":.2f"},
        labels={"median_price_thb": "Median price (฿)", "listings": "Listings", "avg_review_score": "Avg rating"},
    )
    fig.update_geos(fitbounds="geojson", visible=False)
    fig.update_traces(marker_line_color="white", marker_line_width=1)
    fig.update_layout(height=560, margin=dict(t=0, b=0, l=0, r=0),
                      coloraxis_colorbar=dict(title=metric_label.split(" (")[0]))
    st.plotly_chart(fig, width="stretch")
    if metric != "listings":
        st.caption(f"Districts with fewer than {MIN_LISTINGS_FOR_MEDIAN} listings are left blank: too few to give a reliable figure.")
    with st.expander("Table view"):
        st.dataframe(d.sort_values("listings", ascending=False).drop(columns="snapshot_date"),
                     hide_index=True, width="stretch")

# ---------------------------------------------------------------- host health
with tab_hosts:
    st.subheader("Host Health Score")
    st.caption(
        "Score 0–100 = 40% guest rating + 30% response rate + 30% share of listings reviewed "
        "in the last 12 months. Hosts with no reviews yet are labelled New. "
        "Hosts are shown by Inside Airbnb ID only."
    )
    f1, f2 = st.columns(2)
    district_opts = ["All districts"] + sorted(hosts["main_district"].dropna().unique())
    pick_district = f1.selectbox("District", district_opts)
    pick_tiers = f2.multiselect("Tier", TIER_ORDER, default=TIER_ORDER)

    h = hosts.copy()
    if pick_district != "All districts":
        h = h[h["main_district"] == pick_district]
    h = h[h["health_tier"].isin(pick_tiers)]

    counts = h["health_tier"].value_counts()
    cols = st.columns(len(TIER_ORDER))
    for col, tier in zip(cols, TIER_ORDER):
        col.metric(f"{TIER_ICON[tier]} {tier}", f"{counts.get(tier, 0):,}")

    h = h.assign(tier=h["health_tier"].map(lambda t: f"{TIER_ICON[t]} {t}"))
    st.dataframe(
        h[["host_id", "tier", "health_score", "listings", "avg_review_score", "response_rate",
           "share_active_listings", "is_superhost", "main_district"]].sort_values("health_score"),
        hide_index=True, width="stretch", height=420,
        column_config={
            "host_id": "Host ID",
            "listings": "Listings",
            "tier": "Tier",
            "health_score": st.column_config.ProgressColumn("Health score", min_value=0, max_value=100, format="%.0f"),
            "avg_review_score": st.column_config.NumberColumn("Avg rating", format="%.2f"),
            "response_rate": st.column_config.NumberColumn("Response rate", format="percent"),
            "share_active_listings": st.column_config.NumberColumn("Active listings", format="percent"),
            "is_superhost": "Superhost",
            "main_district": "Main district",
        },
    )

# ---------------------------------------------------------------- data quality
with tab_quality:
    st.subheader("How the pipeline checks itself")
    st.markdown(
        "- **20+ dbt tests** run on every build: unique keys, valid room types, every district in the official list, positive prices.\n"
        "- **Volume alarm:** warns when a snapshot's listing count moves more than 30% from the previous one.\n"
        "- **Presence model:** tracks whether each listing is new, active, removed or returned, "
        "which separates a gap in the source from a real change in the market."
    )
    q = summary.copy()
    q["flag"] = q["pct_change_listings"].abs().gt(0.30).map({True: "⚠️ Over 30% change", False: "✓ OK"})
    q.loc[q["pct_change_listings"].isna(), "flag"] = "First snapshot"
    st.dataframe(
        q[["snapshot_date", "listings", "pct_change_listings", "removed_listings", "returned_listings",
           "share_missing_price", "flag"]],
        hide_index=True, width="stretch",
        column_config={
            "snapshot_date": st.column_config.DateColumn("Snapshot"),
            "pct_change_listings": st.column_config.NumberColumn("Change vs previous", format="percent"),
            "share_missing_price": st.column_config.NumberColumn("Missing price", format="percent"),
            "flag": "Volume check",
        },
    )
