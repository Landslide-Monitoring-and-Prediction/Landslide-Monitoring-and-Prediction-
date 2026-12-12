from datetime import date
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from location_service import get_nearby_reports
from utils.geo_lookup import (
    DISTRICTS_77,
    load_nepal_grid_and_db,
    match_hexagon_tile,
    resolve_place_coordinates,
)
from utils.ml_engine import RAW_FEATURES, assess_combined_risk, load_model
from utils.ml_visuals import display_combined_risk_assessment, display_model_evaluation
from utils.rainfall_incident_analysis import render_historical_rainfall_trends
from utils.rainfall_service import fetch_historical_rainfall, fetch_recent_rainfall

st.set_page_config(
    page_title="Landslide Risk Predictor",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ Landslide Risk Checker (पहिरो जोखिम जाँच)")
st.write(
    "Select your district or type your village name to check today's landslide risk, "
    "what is causing it, safety precautions, and local rainfall trends."
)


@st.cache_resource(show_spinner="Loading Nepal terrain grid & ML model...")
def get_assets():
    model_data = load_model()
    df, grid = load_nepal_grid_and_db()
    return model_data, df, grid


@st.cache_data(ttl=1800, show_spinner=False)
def cached_recent_rainfall(lat: float, lon: float) -> dict:
    return fetch_recent_rainfall(lat, lon, past_days=14, forecast_days=3)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_historical_rainfall(lat: float, lon: float, year: int) -> pd.DataFrame:
    start_date = f"{year}-01-01"
    today = date.today()
    end_date = today.isoformat() if year >= today.year else f"{year}-12-31"
    return fetch_historical_rainfall(lat, lon, start_date, end_date)


model_data, df, grid = get_assets()

# ==========================================
# 1. LOCATION & RAINFALL INPUTS
# ==========================================
district_list = list(DISTRICTS_77.keys())
default_idx = district_list.index("Sindhupalchok (सिन्धुपाल्चोक)")

col1, col2 = st.columns([1.2, 1.0])

with col1:
    selected_district = st.selectbox(
        "📍 Step 1: Select District (जिल्ला छान्नुहोस्)",
        district_list,
        index=default_idx,
    )
    custom_place = st.text_input(
        "🏘️ Optional: Specific Village / Place Name (गाउँ वा ठाउँको नाम)",
        placeholder="e.g., Melamchi, Mugling, Jure, Burtibang...",
    )

with col2:
    weather_mode = st.radio(
        "🌦️ Step 2: Weather Data (मौसमको अवस्था)",
        [
            "🛰️ Use Live Local Rainfall (Automatic)",
            "🧪 Test Heavy Rain Scenario (What-If)",
        ],
    )
    sim_today_mm = 0.0
    sim_7d_mm = 0.0
    if "Test" in weather_mode:
        sc1, sc2 = st.columns(2)
        with sc1:
            sim_today_mm = st.slider("Test Today's Rain (mm)", 0.0, 150.0, 65.0, step=5.0)
        with sc2:
            sim_7d_mm = st.slider("Test Past 7-Day Rain (mm)", 0.0, 350.0, 160.0, step=10.0)

if st.button("🔍 Check Landslide Risk (जोखिम जाँच गर्नुहोस्)", type="primary"):
    lat, lon, checked_name, warn_msg = resolve_place_coordinates(selected_district, custom_place)
    st.session_state["risk_checked_target"] = {
        "lat": lat,
        "lon": lon,
        "name": checked_name,
        "warn": warn_msg,
    }

if "risk_checked_target" not in st.session_state:
    lat0, lon0 = DISTRICTS_77[selected_district]
    st.session_state["risk_checked_target"] = {
        "lat": lat0,
        "lon": lon0,
        "name": selected_district,
        "warn": None,
    }

target = st.session_state["risk_checked_target"]
lat, lon, checked_name = target["lat"], target["lon"], target["name"]

if target.get("warn"):
    st.warning(f"⚠️ {target['warn']}")

st.info(f"📌 Active Location: **{checked_name}** (`{lat:.4f}, {lon:.4f}`)")

# ==========================================
# 2. MATCH HEXAGON TILE & FETCH RAINFALL
# ==========================================
tile_row = match_hexagon_tile(lat, lon, grid, df)

if tile_row is None:
    st.warning("⚠️ Location is outside Nepal's hexagon grid coverage.")
else:
    missing_raw = [
        f for f in RAW_FEATURES if pd.isna(pd.to_numeric(tile_row.get(f), errors="coerce"))
    ]
    if missing_raw:
        st.warning(f"⚠️ Incomplete terrain data for this border tile ({missing_raw}).")
    else:
        for f in RAW_FEATURES + ["Sum incidentno", "Inventory_COUNT", "Sum deathno"]:
            if f in tile_row:
                val = pd.to_numeric(tile_row[f], errors="coerce")
                tile_row[f] = 0.0 if pd.isna(val) else float(val)

        # Fetch live or simulated rainfall
        recent_rain = None
        if "Live" in weather_mode:
            try:
                with st.spinner("Fetching live Open-Meteo rainfall data..."):
                    recent_rain = cached_recent_rainfall(lat, lon)
                rainfall_summary = recent_rain
                rainfall_source = "Open-Meteo Live"
            except Exception as exc:
                st.warning(
                    f"⚠️ Could not reach Open-Meteo live weather ({exc}). Falling back to dry baseline."
                )
                rainfall_summary = {
                    "today_rain_mm": 0.0,
                    "rain_7d_mm": 0.0,
                    "rain_14d_mm": 0.0,
                    "forecast_next_24h_mm": 0.0,
                }
                rainfall_source = "Offline Baseline"
        else:
            rainfall_summary = {
                "today_rain_mm": sim_today_mm,
                "rain_7d_mm": max(sim_7d_mm, sim_today_mm),
                "rain_14d_mm": max(sim_7d_mm, sim_today_mm) * 1.25,
                "forecast_next_24h_mm": sim_today_mm,
            }
            rainfall_source = "Simulated Scenario"

        # Check nearby verified community reports (safe fallback if offline)
        nearby_verified_count = 0
        try:
            nearby_verified_count = len(get_nearby_reports(lat, lon, radius=20))
        except Exception:
            nearby_verified_count = 0

        assessment = assess_combined_risk(
            tile_row=tile_row,
            rainfall_summary=rainfall_summary,
            nearby_verified_count=nearby_verified_count,
        )

        # ==========================================
        # 3. DISPLAY RISK, PRECAUTIONS, SHAP & CONFIDENCE
        # ==========================================
        display_combined_risk_assessment(
            assessment=assessment,
            location_name=checked_name,
            rainfall_source=rainfall_source,
            rainfall_summary=rainfall_summary,
        )

        st.divider()

        # ==========================================
        # 4. LOCATION RAINFALL & HISTORICAL TRENDS
        # ==========================================
        st.subheader(f"🌧️ Rainfall Trends for {checked_name}")

        tab_recent, tab_hist, tab_eval = st.tabs(
            [
                "🌦️ Recent & Upcoming Rain",
                "📈 Past Rainfall Trends",
                "📐 Model Accuracy & Details",
            ]
        )

        with tab_recent:
            if recent_rain is not None and not recent_rain["daily_df"].empty:
                rdf = recent_rain["daily_df"]
                rc1, rc2, rc3, rc4 = st.columns(4)
                rc1.metric("Today's Rainfall", f"{recent_rain['today_rain_mm']:.1f} mm")
                rc2.metric("Past 7-Day Total", f"{recent_rain['rain_7d_mm']:.1f} mm")
                rc3.metric("Past 14-Day Total", f"{recent_rain['rain_14d_mm']:.1f} mm")
                rc4.metric("Next 3-Day Forecast", f"{recent_rain['forecast_3d_mm']:.1f} mm")

                fig, ax = plt.subplots(figsize=(8.5, 3.6))
                colors = ["#f4a261" if is_fc else "#2a9d8f" for is_fc in rdf["is_forecast"]]
                ax.bar(rdf["date"].dt.strftime("%m-%d"), rdf["rainfall_mm"], color=colors)
                ax.set_xlabel("Date (Teal = Observed Past 14d, Orange = 3-Day Forecast)")
                ax.set_ylabel("Rainfall (mm)")
                plot_name = " ".join(
                    checked_name.encode("ascii", "ignore").decode("ascii").replace("()", "").split()
                )
                ax.set_title(f"Daily Observed & Forecast Rainfall - {plot_name}")
                plt.xticks(rotation=30)
                ax.grid(axis="y", alpha=0.25)
                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)
            else:
                st.info("Select 'Use Live Local Rainfall' above to see the 14-day local rain chart.")

        with tab_hist:
            current_year = date.today().year
            year_options = list(range(current_year, 2014, -1))
            hist_year = st.selectbox(
                "Select Year for Historical Trend",
                year_options,
                index=min(1, len(year_options) - 1),
                key="predict_hist_year",
            )
            try:
                with st.spinner(f"Fetching {hist_year} historical rainfall for {checked_name}..."):
                    hist_df = cached_historical_rainfall(lat, lon, hist_year)
                render_historical_rainfall_trends(
                    rainfall_df=hist_df,
                    location_label=f"{checked_name} ({hist_year})",
                    tile_mean_annual_mm=assessment["tile_stats"]["mean_annual_rainfall"],
                )
            except Exception as exc:
                st.warning(f"Could not fetch historical rainfall trends: {exc}")

        with tab_eval:
            display_model_evaluation(model_data["evaluation_metrics"], model_data=model_data)
