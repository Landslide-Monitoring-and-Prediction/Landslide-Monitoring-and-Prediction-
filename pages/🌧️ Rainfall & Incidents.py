from utils.rainfall_service import fetch_historical_rainfall
from utils.rainfall_incident_analysis import (
    render_historical_rainfall_trends,
    render_rainfall_incident_comparison,
)
from utils.geo_lookup import (
    DISTRICTS_77,
    load_nepal_grid_and_db,
    match_hexagon_tile,
    resolve_place_coordinates,
)
import streamlit as st
import pandas as pd
from datetime import date
from pathlib import Path
import sys


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


st.set_page_config(
    page_title="Rainfall & Landslide Analysis",
    page_icon="🌧️",
    layout="wide",
)

st.title("🌧️ Rainfall Trends & Landslide Comparison")
st.write(
    "Check past rainfall patterns for any district or village in Nepal, and explore how rainfall "
    "relates to recorded landslides across the country."
)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_range_rainfall(lat: float, lon: float, start_str: str, end_str: str) -> pd.DataFrame:
    return fetch_historical_rainfall(lat, lon, start_str, end_str)


@st.cache_resource(show_spinner=False)
def get_grid_and_db():
    return load_nepal_grid_and_db()


tab_trends, tab_compare = st.tabs(
    [
        "📈 Past Rainfall Trends",
        "📊 Rainfall vs. Landslides",
    ]
)

with tab_trends:
    st.subheader("Check Past Rainfall for Any Place in Nepal")
    district_list = list(DISTRICTS_77.keys())
    default_idx = district_list.index("Sindhupalchok (सिन्धुपाल्चोक)")

    c1, c2, c3, c4 = st.columns([1.2, 1.0, 0.7, 0.7])
    with c1:
        selected_district = st.selectbox(
            "Select District",
            district_list,
            index=default_idx,
            key="rain_page_district",
        )
    with c2:
        custom_place = st.text_input(
            "Optional Village / Place",
            placeholder="e.g., Pokhara, Melamchi, Jomsom...",
            key="rain_page_place",
        )
    current_year = date.today().year
    years = list(range(2015, current_year + 1))
    with c3:
        start_year = st.selectbox(
            "From Year", years, index=max(0, len(years) - 3))
    with c4:
        end_year = st.selectbox("To Year", years, index=max(0, len(years) - 2))

    if start_year > end_year:
        st.error("'From Year' must be less than or equal to 'To Year'.")
    else:
        lat, lon, loc_label, warn_msg = resolve_place_coordinates(
            selected_district, custom_place)
        if warn_msg:
            st.warning(warn_msg)

        start_str = f"{start_year}-01-01"
        end_str = (
            date.today().isoformat(
            ) if end_year >= current_year else f"{end_year}-12-31"
        )

        df_db, grid = get_grid_and_db()
        tile = match_hexagon_tile(lat, lon, grid, df_db)
        tile_mean_rain = (
            float(pd.to_numeric(tile.get("MeanRainfall_MEAN"), errors="coerce"))
            if tile
            else None
        )

        try:
            with st.spinner(f"Loading rainfall records for {loc_label} ({start_str} to {end_str})..."):
                rain_df = cached_range_rainfall(lat, lon, start_str, end_str)
            render_historical_rainfall_trends(
                rainfall_df=rain_df,
                location_label=f"{loc_label} ({start_year}–{end_year})",
                tile_mean_annual_mm=tile_mean_rain if not pd.isna(
                    tile_mean_rain) else None,
            )
        except Exception as exc:
            st.error(f"Could not load rainfall records right now: {exc}")

with tab_compare:
    render_rainfall_incident_comparison()
