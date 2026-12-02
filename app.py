# app.py — Individual Student Project : Streamlit Dashboard
# Author: El Halfa Samy — EFREI Paris
# Purpose: Clean, structured Streamlit app to explore two-wheel parking in GPSO.

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from typing import Tuple, List, Optional

# -----------------------------
# Page config
# -----------------------------
st.set_page_config(page_title="Two-wheel Parking — GPSO", layout="wide")
st.markdown("# Individual Student Project : Streamlit Dashboard")
st.caption("El halfa Samy — EFREI Paris")

# Intro narrative (requested in the PDF)
st.write(
    """
**Context.** This dashboard explores the distribution of two-wheel parking facilities (bicycles and motorcycles)
across Grand Paris Seine Ouest. It aims to provide a quick situational awareness on where infrastructure is concentrated.

**How to use.** Select a city, facility type, and vehicle category in the sidebar. The KPIs, map, and charts update accordingly.
Use the table and the download button at the bottom to export the filtered subset for further analysis.
"""
)

# -----------------------------
# Column helpers and constants
# -----------------------------
# Alias lists allow robust matching for FR/EN datasets.
COL_COMMUNE_ALIASES   = ["Commune", "city"]
COL_TYPE_STA_ALIASES  = ["Type de Stationnement", "facility_type"]
COL_VEHICULE_ALIASES  = ["Type de véhicule", "vehicle_type"]
COL_CAPACITY_ALIASES  = ["Nombre de places", "capacity"]
COL_STATE_ALIASES     = ["Etat", "state"]
COL_YEAR_ALIASES      = ["Année de création", "year_created"]

MAPBOX_STYLE = "open-street-map"

# -----------------------------
# Utility functions
# -----------------------------
@st.cache_data
def load_data() -> pd.DataFrame:
    """Load the cleaned CSV first; fallback to the raw file if needed."""
    for path in ["data/parking_tw_clean.csv", "stationnement-2-roues.csv"]:
        try:
            return pd.read_csv(path)
        except Exception:
            continue
    st.error("No CSV found. Please place 'data/parking_tw_clean.csv' or 'stationnement-2-roues.csv' next to this app.")
    return pd.DataFrame()

def pick(df: pd.DataFrame, aliases: List[str]) -> Optional[str]:
    """Return the first column name that exists in df among the provided aliases."""
    for name in aliases:
        if name in df.columns:
            return name
    return None

def ensure_lat_lon(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure latitude/longitude exist; build them from 'geo_point_2d' if necessary."""
    if {"latitude", "longitude"}.issubset(df.columns):
        return df
    if "geo_point_2d" in df.columns:
        latlon = df["geo_point_2d"].astype(str).str.split(",", n=1, expand=True)
        if latlon.shape[1] == 2:
            df["latitude"]  = pd.to_numeric(latlon[0].str.strip().str.replace(",", "."), errors="coerce")
            df["longitude"] = pd.to_numeric(latlon[1].str.strip().str.replace(",", "."), errors="coerce")
    return df

def add_vehicle_simple(df: pd.DataFrame, col_vehicle: Optional[str]) -> pd.DataFrame:
    """Create a simple categorical split: 'Moto' vs 'Vélo/Autres'."""
    if col_vehicle and col_vehicle in df.columns:
        df["vehicle_simple"] = np.where(
            df[col_vehicle].astype(str).str.contains("moto", case=False, na=False),
            "Moto",
            "Vélo/Autres",
        )
    else:
        df["vehicle_simple"] = "Vélo/Autres"
    return df

def build_filters(df: pd.DataFrame,
                  col_city: Optional[str],
                  col_fac: Optional[str],
                  col_vehicle: Optional[str],
                  col_year: Optional[str]) -> Tuple[pd.DataFrame, dict]:
    """Render sidebar filters and return filtered dataframe + current selections."""
    st.sidebar.header("Filters")

    # City filter
    if col_city:
        city_opts = ["All"] + sorted(df[col_city].dropna().unique().tolist())
        sel_city = st.sidebar.selectbox("Commune", city_opts, index=0)
    else:
        sel_city = "All"

    # Facility type filter
    if col_fac:
        fac_opts = ["All"] + sorted(df[col_fac].dropna().unique().tolist())
        sel_fac = st.sidebar.selectbox("Facility type", fac_opts, index=0)
    else:
        sel_fac = "All"

    # Vehicle type filter (simplified category)
    veh_opts = ["All"] + sorted(df["vehicle_simple"].dropna().unique().tolist())
    sel_veh = st.sidebar.selectbox("Vehicle type", veh_opts, index=0)

    # Year filter (if available)
    if col_year and df[col_year].notna().any():
        years = df[col_year].dropna().astype(int)
        y_min, y_max = int(years.min()), int(years.max())
        y_from, y_to = st.sidebar.slider("Year created", y_min, y_max, (y_min, y_max))
    else:
        y_from, y_to = None, None

    # Apply filters
    f = df.copy()
    if sel_city != "All" and col_city:
        f = f[f[col_city] == sel_city]
    if sel_fac != "All" and col_fac:
        f = f[f[col_fac] == sel_fac]
    if sel_veh != "All":
        f = f[f["vehicle_simple"] == sel_veh]
    if y_from is not None and y_to is not None and col_year:
        f = f[(f[col_year].fillna(0).astype(int) >= y_from) & (f[col_year].fillna(0).astype(int) <= y_to)]

    selections = {
        "city": sel_city,
        "facility": sel_fac,
        "vehicle": sel_veh,
        "year_range": (y_from, y_to),
    }
    return f, selections

# -----------------------------
# Visualization helpers
# -----------------------------

def render_kpis(f: pd.DataFrame, col_capacity: Optional[str]) -> None:
    """Display key metrics at the top of the dashboard."""
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Sites (rows)", len(f))
    with col2:
        n_geo = f[["latitude", "longitude"]].dropna().shape[0] if {"latitude", "longitude"} <= set(f.columns) else 0
        st.metric("Sites with GPS", n_geo)
    with col3:
        cap_total = int(f[col_capacity].sum()) if col_capacity else 0
        st.metric("Total capacity", f"{cap_total:,}")
    with col4:
        cap_med = float(f[col_capacity].median()) if col_capacity else float("nan")
        st.metric("Median capacity/site", "–" if np.isnan(cap_med) else f"{cap_med:.1f}")


def render_map(f: pd.DataFrame,
               col_city: Optional[str],
               col_fac: Optional[str],
               col_vehicle: Optional[str]) -> None:
    """Render the interactive map using Plotly Mapbox."""
    st.subheader("Geographic distribution")
    if {"latitude", "longitude"} <= set(f.columns):
        geo = f.dropna(subset=["latitude", "longitude"]).copy()
        if len(geo) > 7000:
            geo = geo.sample(7000, random_state=42)  # keep it snappy
        hover_cols = [c for c in [col_city, col_fac, col_vehicle, "capacity", "Nombre de places"] if c in geo.columns]
        fig_map = px.scatter_mapbox(
            geo, lat="latitude", lon="longitude",
            color="vehicle_simple", hover_data=hover_cols, zoom=11, height=520
        )
        fig_map.update_traces(marker=dict(size=7, opacity=0.7))
        fig_map.update_layout(mapbox_style=MAPBOX_STYLE, margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig_map, use_container_width=True)
    else:
        st.info("No GPS columns available to display a map.")


def render_breakdowns(f: pd.DataFrame,
                      col_city: Optional[str],
                      col_fac: Optional[str],
                      col_capacity: Optional[str]) -> None:
    """Render bar charts and histogram breakdowns."""
    st.markdown("### Breakdown")
    c1, c2 = st.columns(2)

    with c1:
        if col_city:
            topc = (
                f[col_city].value_counts().head(10)
                .rename_axis("Commune").reset_index(name="Sites")
            )
            fig = px.bar(topc, x="Commune", y="Sites", title="Top 10 communes by sites", text_auto=True)
            fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), xaxis_title="", yaxis_title="Sites")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.write("No 'Commune' column.")

    with c2:
        if col_fac:
            tc = (
                f[col_fac].value_counts()
                .rename_axis("Facility type").reset_index(name="Sites")
            )
            fig2 = px.bar(tc, x="Facility type", y="Sites", title="Facility types", text_auto=True)
            fig2.update_layout(margin=dict(l=10, r=10, t=40, b=10), xaxis_title="", yaxis_title="Sites")
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.write("No facility type column.")

    if col_capacity:
        fig3 = px.histogram(f, x=col_capacity, nbins=30, title="Capacity distribution")
        fig3.update_layout(margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig3, use_container_width=True)


def render_vehicle_pie(f: pd.DataFrame) -> None:
    """Render the Moto vs Vélo/Autres pie (donut) chart."""
    st.subheader("Vehicle Type Share")
    if "vehicle_simple" in f.columns and not f.empty:
        pie_df = (
            f["vehicle_simple"].value_counts().rename_axis("Vehicle").reset_index(name="Sites")
        )
        pie_fig = px.pie(
            pie_df,
            names="Vehicle",
            values="Sites",
            title="Share of parking facilities by vehicle category",
            hole=0.35,
            color="Vehicle",
            color_discrete_map={"Moto": "#0070FF", "Vélo/Autres": "#00AA50"},
        )
        pie_fig.update_traces(textposition="inside", textinfo="percent+label")
        pie_fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(pie_fig, use_container_width=True)
    else:
        st.info("No vehicle type information available for the current filters.")

def render_city_vehicle_stacked(f: pd.DataFrame, col_city: Optional[str]) -> None:
    """Render a stacked bar of Sites by city and vehicle_simple."""
    st.subheader("City × Vehicle Type (stacked)")
    if col_city and "vehicle_simple" in f.columns and not f.empty:
        ct = (
            f.groupby([col_city, "vehicle_simple"]).size().reset_index(name="Sites")
        )
        fig = px.bar(
            ct, x=col_city, y="Sites", color="vehicle_simple",
            title="Sites by city and vehicle category (stacked)", text_auto=True
        )
        fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), xaxis_title="", yaxis_title="Sites")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Not enough information to draw the stacked bar.")

def render_filtered_table_and_download(f: pd.DataFrame,
                                       col_city: Optional[str],
                                       col_fac: Optional[str],
                                       col_vehicle: Optional[str],
                                       col_capacity: Optional[str],
                                       col_year: Optional[str]) -> None:
    """Display filtered dataframe and provide CSV download."""
    st.markdown("### Filtered Data")
    st.write(f"Rows: {len(f)}")
    st.dataframe(f)

    csv = f.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="Download filtered data as CSV",
        data=csv,
        file_name="filtered_two_wheel_parking.csv",
        mime="text/csv",
    )

# -----------------------------
# Main app
# -----------------------------

def main():
    # Load and prepare data
    df = load_data().copy()
    if df.empty:
        return

    # Column resolution (handles FR/EN naming)
    col_city  = pick(df, COL_COMMUNE_ALIASES)
    col_fac   = pick(df, COL_TYPE_STA_ALIASES)
    col_veh   = pick(df, COL_VEHICULE_ALIASES)
    col_cap   = pick(df, COL_CAPACITY_ALIASES)
    col_year  = pick(df, COL_YEAR_ALIASES)

    # Ensure GPS and derived categories
    df = ensure_lat_lon(df)
    df = add_vehicle_simple(df, col_veh)

    # Build filters and get filtered frame
    f, selections = build_filters(df, col_city, col_fac, col_veh, col_year)
    st.write(f"**Rows after filters:** {len(f)}")

    # KPIs
    render_kpis(f, col_cap)
    st.markdown("---")

    # Map
    render_map(f, col_city, col_fac, col_veh)
    st.markdown("---")

    # Breakdowns
    render_breakdowns(f, col_city, col_fac, col_cap)
    st.markdown("---")

    # Pie chart (4th visualization)
    render_vehicle_pie(f)
    st.markdown("---")

    # Stacked bar chart city × vehicle
    render_city_vehicle_stacked(f, col_city)
    st.markdown("---")

    # Show filtered data and download button
    render_filtered_table_and_download(f, col_city, col_fac, col_veh, col_cap, col_year)

    st.markdown("---")
    st.caption("Data: Grand Paris Seine Ouest — Two-wheel parking locations")


if __name__ == "__main__":
    main()

st.markdown("### Data Quality & Limitations")
st.info(
    "This open dataset may contain missing or inconsistent fields. "
    "Some rows lack GPS coordinates or capacity values and are excluded from the map or specific charts. "
    "Column names can vary across exports; the app resolves FR/EN labels and reconstructs latitude/longitude from 'geo_point_2d'. "
    "Results reflect available records only and do not necessarily represent total installed capacity."
)

st.markdown("### Key Insights & Next Steps")
st.success(
    "- Parking infrastructure is not evenly distributed; some cities dominate the supply.\n"
    "- The vehicle mix (motorcycle vs bicycle/other) varies by city; stacked bars highlight local orientation.\n"
    "- Capacity distribution suggests many small sites with fewer high-capacity locations.\n"
)