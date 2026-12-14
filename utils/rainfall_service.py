
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from email.utils import parsedate_to_datetime
import time

import pandas as pd
import requests
import streamlit as st


ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
NASA_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

NEPAL_TZ = ZoneInfo("Asia/Kathmandu")


def nepal_today():
    return datetime.now(NEPAL_TZ).date()


def validate_rainfall(df):
    """Reject missing or invalid rainfall instead of treating it as zero."""

    if df.empty:
        raise ValueError("No rainfall data was returned.")

    df["rainfall_mm"] = pd.to_numeric(
        df["rainfall_mm"], errors="coerce"
    )

    if df["rainfall_mm"].isna().any():
        raise ValueError("Rainfall data contains missing or invalid values.")

    if (df["rainfall_mm"] < 0).any():
        raise ValueError("Rainfall data contains negative values.")

    return df


def make_api_request(url, params, timeout=30):
    """Request data with limited retries for rate limits."""

    for attempt in range(3):
        response = requests.get(url, params=params, timeout=timeout)

        if response.status_code != 429:
            response.raise_for_status()
            return response

        if attempt < 2:
            retry_after = response.headers.get("Retry-After")

            try:
                wait = int(retry_after) if retry_after else 5 * (attempt + 1)
            except ValueError:
                try:
                    retry_date = parsedate_to_datetime(retry_after)
                    wait = max(1, int(retry_date.timestamp() - time.time()))
                except (TypeError, ValueError, OverflowError):
                    wait = 5 * (attempt + 1)

            time.sleep(min(wait, 30))

    response.raise_for_status()


def fetch_nasa_power_rainfall(latitude, longitude, start_date, end_date):
    """Fetch daily precipitation from NASA POWER."""

    params = {
        "parameters": "PRECTOTCORR",
        "community": "AG",
        "longitude": float(longitude),
        "latitude": float(latitude),
        "start": pd.Timestamp(start_date).strftime("%Y%m%d"),
        "end": pd.Timestamp(end_date).strftime("%Y%m%d"),
        "format": "JSON",
        "time-standard": "UTC",
    }

    response = requests.get(NASA_URL, params=params, timeout=60)
    response.raise_for_status()

    data = response.json()
    values = data.get("properties", {}).get("parameter", {})
    rainfall_values = values.get("PRECTOTCORR", {})

    if not rainfall_values:
        raise ValueError("NASA POWER returned no precipitation data.")

    df = pd.DataFrame({
        "date": pd.to_datetime(
            list(rainfall_values.keys()), format="%Y%m%d"
        ),
        "rainfall_mm": list(rainfall_values.values()),
    })

    df["rainfall_mm"] = pd.to_numeric(
        df["rainfall_mm"], errors="coerce"
    ).replace(-999, float("nan"))

    df = validate_rainfall(df)

    return df.sort_values("date").reset_index(drop=True)


@st.cache_data(ttl=86400, show_spinner=False)
def fetch_historical_rainfall(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
) -> pd.DataFrame:
    """Fetch historical rainfall, with NASA POWER as backup."""

    params = {
        "latitude": float(latitude),
        "longitude": float(longitude),
        "start_date": str(start_date),
        "end_date": str(end_date),
        "daily": "rain_sum",
        "timezone": "Asia/Kathmandu",
    }

    try:
        response = make_api_request(ARCHIVE_URL, params, timeout=30)
        data = response.json()

        if "daily" not in data or "time" not in data["daily"]:
            raise ValueError("Rainfall data not found in Open-Meteo response.")

        df = pd.DataFrame({
            "date": pd.to_datetime(data["daily"]["time"]),
            "rainfall_mm": data["daily"]["rain_sum"],
        })

        df["rainfall_mm"] = pd.to_numeric(
            df["rainfall_mm"], errors="coerce"
        )

        df = validate_rainfall(df)
        df = df.sort_values("date").reset_index(drop=True)
        df.attrs["source"] = "Open-Meteo"

        return df

    except (
        requests.exceptions.RequestException,
        ValueError,
        KeyError,
        TypeError,
    ) as open_meteo_error:

        try:
            df = fetch_nasa_power_rainfall(
                latitude, longitude, start_date, end_date
            )
            df.attrs["source"] = "NASA POWER fallback"
            return df

        except (
            requests.exceptions.RequestException,
            ValueError,
            KeyError,
            TypeError,
        ) as nasa_error:

            raise RuntimeError(
                "Open-Meteo failed and NASA POWER fallback also failed. "
                f"Open-Meteo: {open_meteo_error}. "
                f"NASA POWER: {nasa_error}"
            ) from nasa_error


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_recent_rainfall(
    latitude: float,
    longitude: float,
    past_days: int = 14,
    forecast_days: int = 3,
) -> dict:
    """Fetch recent observed and forecast rainfall."""

    params = {
        "latitude": float(latitude),
        "longitude": float(longitude),
        "daily": "rain_sum",
        "past_days": int(past_days),
        "forecast_days": int(forecast_days),
        "timezone": "Asia/Kathmandu",
    }

    try:
        response = make_api_request(FORECAST_URL, params, timeout=20)
        data = response.json()

        if "daily" not in data or "time" not in data["daily"]:
            raise ValueError("Recent rainfall data not found.")

        df = pd.DataFrame({
            "date": pd.to_datetime(data["daily"]["time"]),
            "rainfall_mm": pd.to_numeric(
                pd.Series(data["daily"]["rain_sum"]),
                errors="coerce",
            ),
        })

        df = validate_rainfall(df)
        df = df.sort_values("date").reset_index(drop=True)

        today_ts = pd.Timestamp(nepal_today())
        df["is_forecast"] = df["date"] > today_ts

        observed = df[~df["is_forecast"]]
        forecast = df[df["is_forecast"]]

        if observed.empty:
            raise ValueError("No observed rainfall data is available.")

        if forecast.empty:
            raise ValueError("No forecast rainfall data is available.")

        today_rows = observed[observed["date"] == today_ts]

        today_rain = (
            float(today_rows.iloc[-1]["rainfall_mm"])
            if not today_rows.empty
            else None
        )

        rain_7d = float(observed.tail(7)["rainfall_mm"].sum())
        rain_14d = float(observed.tail(14)["rainfall_mm"].sum())
        max_14d = float(observed.tail(14)["rainfall_mm"].max())

        forecast_next_24h = float(forecast.iloc[0]["rainfall_mm"])
        forecast_3d = float(forecast.head(3)["rainfall_mm"].sum())

        return {
            "daily_df": df,
            "today_rain_mm": (
                round(today_rain, 1) if today_rain is not None else None
            ),
            "rain_7d_mm": round(rain_7d, 1),
            "rain_14d_mm": round(rain_14d, 1),
            "max_daily_14d_mm": round(max_14d, 1),
            "forecast_next_24h_mm": round(forecast_next_24h, 1),
            "forecast_3d_mm": round(forecast_3d, 1),
            "source": "Open-Meteo Live",
        }

    except requests.exceptions.RequestException as e:
        raise RuntimeError(
            f"Could not fetch live rainfall data: {e}"
        ) from e

    except (KeyError, ValueError, TypeError) as e:
        raise RuntimeError(
            f"Invalid live rainfall response: {e}"
        ) from e


def fetch_incident_window_rainfall(
    latitude: float,
    longitude: float,
    incident_date: str,
    window_before: int = 7,
    window_after: int = 1,
) -> dict:
    """Fetch rainfall around a landslide incident date."""

    dt = pd.to_datetime(incident_date).date()
    start_dt = dt - timedelta(days=int(window_before))
    end_dt = min(
        nepal_today(),
        dt + timedelta(days=int(window_after)),
    )

    if start_dt > nepal_today():
        raise ValueError("Incident date is in the future.")

    df = fetch_historical_rainfall(
        latitude=latitude,
        longitude=longitude,
        start_date=start_dt.isoformat(),
        end_date=end_dt.isoformat(),
    )

    pre_mask = df["date"].dt.date < dt
    day_mask = df["date"].dt.date == dt

    event_day_mm = float(df.loc[day_mask, "rainfall_mm"].sum())
    antecedent_7d_mm = float(df.loc[pre_mask, "rainfall_mm"].sum())
    peak_window_mm = float(df["rainfall_mm"].max())

    return {
        "daily_df": df,
        "incident_date": dt.isoformat(),
        "event_day_mm": round(event_day_mm, 1),
        "antecedent_7d_mm": round(antecedent_7d_mm, 1),
        "total_window_mm": round(
            event_day_mm + antecedent_7d_mm, 1
        ),
        "peak_window_mm": round(peak_window_mm, 1),
    }


def summarize_historical_trends(rainfall_df: pd.DataFrame) -> dict:
    """Compute monthly, annual, rolling, and monsoon statistics."""

    if rainfall_df.empty:
        return {
            "daily_df": rainfall_df.copy(),
            "monthly_df": pd.DataFrame(),
            "yearly_df": pd.DataFrame(),
            "total_mm": 0.0,
            "mean_daily_mm": 0.0,
            "wet_days": 0,
            "heavy_rain_days": 0,
            "max_day_mm": 0.0,
            "max_day_date": None,
            "monsoon_mm": 0.0,
            "monsoon_pct": 0.0,
        }

    df = rainfall_df.copy()

    if "date" not in df or "rainfall_mm" not in df:
        raise ValueError("Rainfall data is missing required columns.")

    df["date"] = pd.to_datetime(df["date"])
    df = validate_rainfall(df)

    df = df.sort_values("date").reset_index(drop=True)

    df["rolling_7d_mm"] = df["rainfall_mm"].rolling(
        window=7, min_periods=1
    ).sum()

    df["year"] = df["date"].dt.year
    df["month_num"] = df["date"].dt.month

    month_names = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ]

    monthly = (
        df.groupby("month_num")
        .agg(
            rainfall_mm=("rainfall_mm", "sum"),
            wet_days=("rainfall_mm", lambda s: int((s >= 1.0).sum())),
            max_day_mm=("rainfall_mm", "max"),
        )
        .reindex(range(1, 13), fill_value=0.0)
        .reset_index()
    )

    monthly["month"] = [
        month_names[m - 1] for m in monthly["month_num"]
    ]
    monthly["is_monsoon"] = monthly["month_num"].isin([6, 7, 8, 9])

    yearly = (
        df.groupby("year")
        .agg(
            total_rainfall_mm=("rainfall_mm", "sum"),
            wet_days=("rainfall_mm", lambda s: int((s >= 1.0).sum())),
            heavy_days=("rainfall_mm", lambda s: int((s >= 30.0).sum())),
            max_day_mm=("rainfall_mm", "max"),
        )
        .reset_index()
    )

    total_mm = float(df["rainfall_mm"].sum())

    monsoon_mm = float(
        df.loc[
            df["month_num"].isin([6, 7, 8, 9]),
            "rainfall_mm",
        ].sum()
    )

    monsoon_pct = (
        round((monsoon_mm / total_mm) * 100.0, 1)
        if total_mm > 0
        else 0.0
    )

    max_idx = df["rainfall_mm"].idxmax()
    max_day_mm = float(df.loc[max_idx, "rainfall_mm"])
    max_day_date = df.loc[max_idx, "date"].strftime("%Y-%m-%d")

    return {
        "daily_df": df,
        "monthly_df": monthly,
        "yearly_df": yearly,
        "total_mm": round(total_mm, 1),
        "mean_daily_mm": round(float(df["rainfall_mm"].mean()), 2),
        "wet_days": int((df["rainfall_mm"] >= 1.0).sum()),
        "heavy_rain_days": int((df["rainfall_mm"] >= 30.0).sum()),
        "max_day_mm": round(max_day_mm, 1),
        "max_day_date": max_day_date,
        "monsoon_mm": round(monsoon_mm, 1),
        "monsoon_pct": monsoon_pct,
    }
