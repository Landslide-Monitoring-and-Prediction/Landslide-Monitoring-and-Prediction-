
from utils.rainfall_service import (
    fetch_historical_rainfall,
    fetch_recent_rainfall,
)
from utils.rainfall_incident_analysis import render_historical_rainfall_trends
from utils.ml_visuals import (
    display_combined_risk_assessment,
    display_model_evaluation,
)
from utils.ml_engine import RAW_FEATURES, assess_combined_risk, load_model
from utils.geo_lookup import (
    DISTRICTS_77,
    load_nepal_grid_and_db,
    match_hexagon_tile,
    resolve_place_coordinates,
)
from location_service import get_nearby_reports
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


NEPAL_TZ = ZoneInfo("Asia/Kathmandu")

st.set_page_config(
    page_title="Landslide Risk Predictor",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ Landslide Risk Checker (पहिरो जोखिम जाँच)")
st.write(
    "Select your district or type your village name to check landslide "
    "susceptibility, rainfall conditions, safety precautions, and historical trends."
)


@st.cache_resource(show_spinner="Loading Nepal terrain grid and ML model...")
def get_assets():
    model_data = load_model()
    df, grid = load_nepal_grid_and_db()
    return model_data, df, grid


@st.cache_data(ttl=1800, show_spinner=False)
def cached_recent_rainfall(lat: float, lon: float) -> dict:
    return fetch_recent_rainfall(
        lat,
        lon,
        past_days=14,
        forecast_days=3,
    )


@st.cache_data(ttl=3600, show_spinner=False)
def cached_historical_rainfall(
    lat: float,
    lon: float,
    year: int,
) -> pd.DataFrame:
    start_date = f"{year}-01-01"
    today = datetime.now(NEPAL_TZ).date()
    end_date = today.isoformat() if year == today.year else f"{year}-12-31"

    return fetch_historical_rainfall(
        lat,
        lon,
        start_date,
        end_date,
    )


def validate_rainfall_summary(summary: dict) -> None:
    required_fields = [
        "today_rain_mm",
        "rain_7d_mm",
        "rain_14d_mm",
        "forecast_next_24h_mm",
    ]

    missing = [
        field for field in required_fields
        if field not in summary or summary[field] is None
    ]

    if missing:
        raise ValueError(
            f"Rainfall data is incomplete: {', '.join(missing)}"
        )

    for field in required_fields:
        try:
            value = float(summary[field])
        except (TypeError, ValueError):
            raise ValueError(f"Invalid rainfall value for {field}.")

        if not np.isfinite(value) or value < 0:
            raise ValueError(f"Invalid rainfall value for {field}.")

        summary[field] = value


try:
    model_data, df, grid = get_assets()
except Exception as exc:
    st.error(f"Could not load the model or Nepal terrain data: {exc}")
    st.stop()


district_list = list(DISTRICTS_77.keys())
default_district = "Sindhupalchok (सिन्धुपाल्चोक)"
default_idx = district_list.index(
    default_district) if default_district in district_list else 0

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
            sim_today_mm = st.slider(
                "Test Today's Rain (mm)",
                0.0,
                150.0,
                65.0,
                step=5.0,
            )

        with sc2:
            sim_7d_mm = st.slider(
                "Test Past 7-Day Rain (mm)",
                0.0,
                350.0,
                160.0,
                step=10.0,
            )


if st.button("🔍 Check Landslide Risk (जोखिम जाँच गर्नुहोस्)", type="primary"):
    try:
        lat, lon, checked_name, warn_msg = resolve_place_coordinates(
            selected_district,
            custom_place,
        )

        st.session_state["risk_checked_target"] = {
            "lat": lat,
            "lon": lon,
            "name": checked_name,
            "warn": warn_msg,
        }
    except Exception as exc:
        st.error(f"Could not resolve this location: {exc}")
        st.stop()


if "risk_checked_target" not in st.session_state:
    lat0, lon0 = DISTRICTS_77[selected_district]
    st.session_state["risk_checked_target"] = {
        "lat": lat0,
        "lon": lon0,
        "name": selected_district,
        "warn": None,
    }

target = st.session_state["risk_checked_target"]
lat = target["lat"]
lon = target["lon"]
checked_name = target["name"]

if target.get("warn"):
    st.warning(target["warn"])

st.info(f"📌 Active Location: **{checked_name}** (`{lat:.4f}, {lon:.4f}`)")


try:
    tile_row = match_hexagon_tile(lat, lon, grid, df)
except Exception as exc:
    st.error(f"Could not match this location to the terrain grid: {exc}")
    st.stop()

if tile_row is None:
    st.warning("This location is outside Nepal's hexagon grid coverage.")
    st.stop()

missing_raw = [
    feature
    for feature in RAW_FEATURES
    if pd.isna(pd.to_numeric(tile_row.get(feature), errors="coerce"))
]

if missing_raw:
    st.error(
        "Terrain data is incomplete for this location. "
        f"Missing features: {', '.join(missing_raw)}"
    )
    st.stop()

for feature in RAW_FEATURES:
    tile_row[feature] = float(pd.to_numeric(tile_row[feature], errors="raise"))

for feature in ["Sum incidentno", "Inventory_COUNT", "Sum deathno"]:
    if feature in tile_row:
        value = pd.to_numeric(tile_row[feature], errors="coerce")
        if pd.isna(value):
            st.warning(
                f"Historical field '{feature}' is missing. "
                "The model's fallback handling will be used."
            )
        else:
            tile_row[feature] = float(value)


recent_rain = None

if "Live" in weather_mode:
    try:
        with st.spinner("Fetching live Open-Meteo rainfall data..."):
            recent_rain = cached_recent_rainfall(lat, lon)

        if not isinstance(recent_rain, dict):
            raise ValueError(
                "The weather service returned an invalid response.")

        rainfall_summary = recent_rain
        validate_rainfall_summary(rainfall_summary)
        rainfall_source = "Open-Meteo Live"

    except Exception as exc:
        st.error(
            "Live rainfall data is unavailable or incomplete. "
            "A reliable risk assessment cannot be generated without it."
        )
        st.warning(f"Weather service details: {exc}")
        st.info(
            "Try again later, or select the test rainfall scenario to explore "
            "a hypothetical situation. Test results are not real-time forecasts."
        )
        st.stop()
else:
    rainfall_summary = {
        "today_rain_mm": sim_today_mm,
        "rain_7d_mm": max(sim_7d_mm, sim_today_mm),
        "rain_14d_mm": max(sim_7d_mm, sim_today_mm) * 1.25,
        "forecast_next_24h_mm": sim_today_mm,
    }
    rainfall_source = "Simulated Scenario"
    validate_rainfall_summary(rainfall_summary)


nearby_verified_count = 0
nearby_reports_available = True

try:
    nearby_reports = get_nearby_reports(lat, lon, radius=20)
    nearby_verified_count = len(nearby_reports)
except Exception:
    nearby_reports_available = False
    st.warning(
        "Nearby community reports could not be retrieved. "
        "Their contribution will not be included in this assessment."
    )


try:
    assessment = assess_combined_risk(
        tile_row=tile_row,
        rainfall_summary=rainfall_summary,
        nearby_verified_count=nearby_verified_count,
    )
except Exception as exc:
    st.error(f"Risk assessment could not be completed: {exc}")
    st.stop()


display_combined_risk_assessment(
    assessment=assessment,
    location_name=checked_name,
    rainfall_source=rainfall_source,
    rainfall_summary=rainfall_summary,
)

if not nearby_reports_available:
    st.caption(
        "Nearby verified community reports were unavailable for this assessment."
    )

if "Test" in weather_mode:
    st.warning(
        "This is a simulated rainfall scenario, not a real-time prediction "
        "or weather forecast."
    )

st.divider()
st.subheader(f"🌧️ Rainfall Trends for {checked_name}")

tab_recent, tab_hist, tab_eval = st.tabs(
    [
        "🌦️ Recent & Upcoming Rain",
        "📈 Past Rainfall Trends",
        "📐 Model Accuracy & Details",
    ]
)

with tab_recent:
    if recent_rain is not None:
        daily_df = recent_rain.get("daily_df")

        if isinstance(daily_df, pd.DataFrame) and not daily_df.empty:
            rdf = daily_df.copy()
            required_columns = {"date", "rainfall_mm", "is_forecast"}

            if not required_columns.issubset(rdf.columns):
                st.warning(
                    "The recent rainfall chart is missing required columns.")
            else:
                rc1, rc2, rc3, rc4 = st.columns(4)

                rc1.metric(
                    "Today's Rainfall",
                    f"{recent_rain['today_rain_mm']:.1f} mm",
                )
                rc2.metric(
                    "Past 7-Day Total",
                    f"{recent_rain['rain_7d_mm']:.1f} mm",
                )
                rc3.metric(
                    "Past 14-Day Total",
                    f"{recent_rain['rain_14d_mm']:.1f} mm",
                )

                forecast_3d = recent_rain.get("forecast_3d_mm")
                rc4.metric(
                    "Next 3-Day Forecast",
                    f"{forecast_3d:.1f} mm" if forecast_3d is not None else "N/A",
                )

                try:
                    fig, ax = plt.subplots(figsize=(8.5, 3.6))
                    colors = [
                        "#f4a261" if is_forecast else "#2a9d8f"
                        for is_forecast in rdf["is_forecast"]
                    ]

                    ax.bar(
                        pd.to_datetime(rdf["date"]).dt.strftime("%m-%d"),
                        rdf["rainfall_mm"],
                        color=colors,
                    )
                    ax.set_xlabel("Date (Teal = Observed, Orange = Forecast)")
                    ax.set_ylabel("Rainfall (mm)")
                    ax.set_title(
                        f"Daily Observed and Forecast Rainfall - {checked_name}")
                    plt.xticks(rotation=30)
                    ax.grid(axis="y", alpha=0.25)
                    plt.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)

                except Exception as exc:
                    st.warning(f"Could not display rainfall chart: {exc}")
        else:
            st.info("No recent rainfall chart data is available.")
    else:
        st.info(
            "Recent live rainfall data is not available in the selected "
            "simulated scenario."
        )


with tab_hist:
    current_year = datetime.now(NEPAL_TZ).year
    year_options = list(range(current_year, 2014, -1))

    hist_year = st.selectbox(
        "Select Year for Historical Trend",
        year_options,
        index=min(1, len(year_options) - 1),
        key="predict_hist_year",
    )

    try:
        with st.spinner(
            f"Fetching {hist_year} historical rainfall for {checked_name}..."
        ):
            hist_df = cached_historical_rainfall(lat, lon, hist_year)

        render_historical_rainfall_trends(
            rainfall_df=hist_df,
            location_label=f"{checked_name} ({hist_year})",
            tile_mean_annual_mm=assessment["tile_stats"]["mean_annual_rainfall"],
        )
    except Exception as exc:
        st.warning(
            f"Could not fetch or display historical rainfall trends: {exc}")


with tab_eval:
    try:
        display_model_evaluation(
            model_data["evaluation_metrics"],
            model_data=model_data,
        )
    except Exception as exc:
        st.error(f"Could not display model evaluation: {exc}")
