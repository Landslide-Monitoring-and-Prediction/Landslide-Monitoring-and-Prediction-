
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from scipy.stats import spearmanr

from utils.rainfall_service import (
    fetch_incident_window_rainfall,
    summarize_historical_trends,
)

BASE_DIR = Path(__file__).resolve().parent.parent

REQUIRED_COLUMNS = [
    "GRID_ID",
    "MeanRainfall_MEAN",
    "Sum incidentno",
    "Slope_MEAN",
    "ELEV_MEAN",
]


@st.cache_data(show_spinner=False)
def load_rainfall_incident_dataset() -> pd.DataFrame:
    """Load Nepal hexagon tile data with rainfall and landslide metrics."""

    file_path = BASE_DIR / "geospatial_data" / "LandslideDatabase.xlsx"

    df = pd.read_excel(
        file_path,
        sheet_name="hexagon tiles",
        na_values=["<Null>"],
    )

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]

    if missing:
        raise ValueError(
            f"Dataset is missing required columns: {', '.join(missing)}"
        )

    numeric_cols = [
        "MeanRainfall_MIN",
        "MeanRainfall_MAX",
        "MeanRainfall_MEAN",
        "Sum incidentno",
        "Inventory_COUNT",
        "Sum deathno",
        "Sum affectedno",
        "Sum houseaffec",
        "Slope_MEAN",
        "ELEV_MEAN",
        "Susceptibility_MEAN",
    ]

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=REQUIRED_COLUMNS).copy()

    df["Terrain Zone"] = pd.cut(
        df["ELEV_MEAN"],
        bins=[-np.inf, 500, 1500, 3000, 4500, np.inf],
        labels=[
            "Terai / Lowlands (<500m)",
            "Lower Mid-Hills (500–1500m)",
            "Upper Mid-Hills (1500–3000m)",
            "High Mountains (3000–4500m)",
            "High Himalayas (>4500m)",
        ],
    )

    return df


def _safe_correlation(x: pd.Series, y: pd.Series) -> float | None:
    """Return Pearson correlation when enough valid variation exists."""

    data = pd.concat([x, y], axis=1).dropna()

    if len(data) < 2:
        return None

    if data.iloc[:, 0].nunique() < 2 or data.iloc[:, 1].nunique() < 2:
        return None

    value = data.iloc[:, 0].corr(data.iloc[:, 1])

    return float(value) if pd.notna(value) else None


def _format_correlation(value: float | None) -> str:
    return f"{value:+.3f}" if value is not None else "N/A"


def render_historical_rainfall_trends(
    rainfall_df: pd.DataFrame,
    location_label: str,
    tile_mean_annual_mm: float | None = None,
) -> None:
    """Render historical rainfall charts and summary statistics."""

    summary = summarize_historical_trends(rainfall_df)

    daily_df = summary["daily_df"]
    monthly_df = summary["monthly_df"]
    yearly_df = summary["yearly_df"]

    if daily_df.empty:
        st.info("No historical rainfall records available for the selected range.")
        return

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Total Rainfall (Selected Range)",
            f"{summary['total_mm']:,.1f} mm",
        )

    with c2:
        st.metric(
            "Monsoon Share (Jun–Sep)",
            f"{summary['monsoon_pct']:.1f}%",
            delta=f"{summary['monsoon_mm']:,.0f} mm",
            delta_color="off",
        )

    with c3:
        st.metric(
            "Peak Single-Day Rain",
            f"{summary['max_day_mm']:.1f} mm",
            delta=summary["max_day_date"] or "",
            delta_color="off",
        )

    with c4:
        st.metric(
            "Rainy Days / Heavy Rain Days",
            f"{summary['wet_days']} / {summary['heavy_rain_days']}",
        )

    if (
        tile_mean_annual_mm is not None
        and np.isfinite(tile_mean_annual_mm)
        and not yearly_df.empty
    ):
        avg_annual = float(yearly_df["total_rainfall_mm"].mean())
        difference = avg_annual - tile_mean_annual_mm

        st.caption(
            f"For **{location_label}**, average yearly rainfall in these years "
            f"is **{avg_annual:,.1f} mm/year**, compared with the long-term "
            f"local average of **{tile_mean_annual_mm:,.1f} mm/year** "
            f"({difference:+.1f} mm/year)."
        )

    col_monthly, col_daily = st.columns(2)

    safe_label = (
        location_label.encode("ascii", "ignore")
        .decode("ascii")
        .replace("()", "")
        .strip()
    )
    safe_label = " ".join(safe_label.split()) or "Selected Location"

    with col_monthly:
        fig, ax = plt.subplots(figsize=(6.2, 4.0))

        num_years = max(1, daily_df["year"].nunique())
        monthly_plot = monthly_df.copy()
        monthly_plot["avg_monthly_mm"] = (
            monthly_plot["rainfall_mm"] / num_years
        )

        bar_colors = [
            "#1d3557" if is_monsoon else "#8ecae6"
            for is_monsoon in monthly_plot["is_monsoon"]
        ]

        ax.bar(
            monthly_plot["month"],
            monthly_plot["avg_monthly_mm"],
            color=bar_colors,
        )
        ax.set_xlabel("Month")
        ax.set_ylabel(
            "Mean Monthly Rainfall (mm)"
            if num_years > 1
            else "Monthly Rainfall (mm)"
        )
        ax.set_title(f"Monthly Rainfall Pattern - {safe_label}")
        ax.grid(axis="y", alpha=0.25)

        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    with col_daily:
        fig, ax = plt.subplots(figsize=(6.2, 4.0))

        ax.bar(
            daily_df["date"],
            daily_df["rainfall_mm"],
            color="#90be6d",
            alpha=0.65,
            width=1.5,
        )

        ax2 = ax.twinx()
        ax2.plot(
            daily_df["date"],
            daily_df["rolling_7d_mm"],
            color="#d62828",
            linewidth=1.5,
        )

        ax.set_xlabel("Date")
        ax.set_ylabel("Daily Rainfall (mm)")
        ax2.set_ylabel("7-Day Rolling Rainfall (mm)")
        ax.set_title("Daily Rainfall and 7-Day Rolling Total")
        ax.grid(alpha=0.2)

        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    if len(yearly_df) > 1:
        st.markdown("##### Year-by-Year Rainfall Summary")

        st.dataframe(
            yearly_df.rename(
                columns={
                    "year": "Year",
                    "total_rainfall_mm": "Total Rainfall (mm)",
                    "wet_days": "Rainy Days (>=1 mm)",
                    "heavy_days": "Heavy Rain Days (>=30 mm)",
                    "max_day_mm": "Peak Day (mm)",
                }
            ),
            hide_index=True,
            width="stretch",
        )

    with st.expander("View Monthly Breakdown Table"):
        st.dataframe(
            monthly_df[
                ["month", "rainfall_mm", "wet_days", "max_day_mm"]
            ].rename(
                columns={
                    "month": "Month",
                    "rainfall_mm": "Total Rainfall (mm)",
                    "wet_days": "Rainy Days (>=1 mm)",
                    "max_day_mm": "Max Single Day (mm)",
                }
            ),
            hide_index=True,
            width="stretch",
        )


def render_rainfall_incident_comparison() -> None:
    """Compare long-term rainfall and recorded landslides across Nepal."""

    try:
        df = load_rainfall_incident_dataset()
    except Exception as error:
        st.error(f"Could not load the rainfall and landslide dataset: {error}")
        return

    if df.empty:
        st.warning("No valid rainfall and landslide records were found.")
        return

    st.subheader("Rainfall vs. Past Landslide Incidents Across Nepal")

    st.write(
        "Explore how average yearly rainfall relates to recorded landslide "
        "incidents across Nepal. Use the slope and elevation filters to "
        "compare different types of terrain."
    )

    f1, f2 = st.columns(2)

    with f1:
        min_slope = st.slider(
            "Minimum Hill Steepness Filter (°)",
            min_value=0.0,
            max_value=35.0,
            value=0.0,
            step=2.5,
            help="Increase this value to focus on steeper terrain.",
        )

    with f2:
        available_zones = df["Terrain Zone"].cat.categories.tolist()

        selected_zones = st.multiselect(
            "Elevation Regions to Include",
            options=available_zones,
            default=available_zones,
        )

    filtered = df[
        (df["Slope_MEAN"] >= min_slope)
        & df["Terrain Zone"].isin(selected_zones)
    ].copy()

    if len(filtered) < 10:
        st.warning(
            "Too few areas match these filters. Lower the steepness "
            "filter or select more elevation regions."
        )
        return

    pearson_all = _safe_correlation(
        df["MeanRainfall_MEAN"],
        df["Sum incidentno"],
    )

    pearson_filtered = _safe_correlation(
        filtered["MeanRainfall_MEAN"],
        filtered["Sum incidentno"],
    )

    spearman_filtered = None

    if (
        filtered["MeanRainfall_MEAN"].nunique() > 1
        and filtered["Sum incidentno"].nunique() > 1
    ):
        result = spearmanr(
            filtered["MeanRainfall_MEAN"],
            filtered["Sum incidentno"],
        )

        if np.isfinite(result.statistic):
            spearman_filtered = float(result.statistic)

    hilly_df = df[df["Slope_MEAN"] >= 15.0]

    pearson_hilly = _safe_correlation(
        hilly_df["MeanRainfall_MEAN"],
        hilly_df["Sum incidentno"],
    )

    m1, m2, m3, m4 = st.columns(4)

    with m1:
        st.metric("Areas Shown", f"{len(filtered):,} / {len(df):,}")

    with m2:
        st.metric(
            "Rainfall–Landslide Correlation",
            _format_correlation(pearson_filtered),
            delta=f"All Nepal: {_format_correlation(pearson_all)}",
            delta_color="off",
        )

    with m3:
        st.metric(
            "Rank Correlation",
            _format_correlation(spearman_filtered),
        )

    with m4:
        st.metric(
            "Hilly Areas Correlation (Slope >= 15°)",
            _format_correlation(pearson_hilly),
        )

    st.caption(
        "Correlation describes an association between rainfall and recorded "
        "incidents. It does not establish that rainfall alone caused the "
        "observed landslides. Terrain, reporting coverage, and other factors "
        "can also influence these patterns."
    )

    col_left, col_right = st.columns(2)

    with col_left:
        fig, ax = plt.subplots(figsize=(6.4, 4.4))

        scatter = ax.scatter(
            filtered["MeanRainfall_MEAN"],
            filtered["Sum incidentno"],
            c=filtered["Slope_MEAN"],
            cmap="YlOrRd",
            alpha=0.65,
            s=22,
            edgecolors="none",
        )

        colorbar = plt.colorbar(scatter, ax=ax)
        colorbar.set_label("Mean Slope (°)")

        ax.set_xlabel("Average Yearly Rainfall (mm)")
        ax.set_ylabel("Recorded Landslide Incidents")
        ax.set_title("Yearly Rainfall vs. Recorded Landslides")
        ax.grid(alpha=0.25)

        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    with col_right:
        rainfall_values = filtered["MeanRainfall_MEAN"]

        ranked_rainfall = rainfall_values.rank(method="first")

        filtered["Rainfall Group"] = pd.qcut(
            ranked_rainfall,
            q=min(4, len(filtered)),
            labels=False,
        )

        group_labels = {
            0: "Lowest Rainfall",
            1: "Low–Moderate Rain",
            2: "Moderate–High Rain",
            3: "Highest Rainfall",
        }

        filtered["Rainfall Group"] = filtered["Rainfall Group"].map(
            group_labels
        )

        grouped = (
            filtered.groupby("Rainfall Group", observed=True)
            .agg(
                tile_count=("GRID_ID", "count"),
                mean_rain=("MeanRainfall_MEAN", "mean"),
                avg_incidents=("Sum incidentno", "mean"),
                total_incidents=("Sum incidentno", "sum"),
                avg_deaths=("Sum deathno", "mean"),
            )
            .reset_index()
        )

        fig, ax = plt.subplots(figsize=(6.4, 4.4))

        bars = ax.bar(
            grouped["Rainfall Group"],
            grouped["avg_incidents"],
            color=["#a8dadc", "#457b9d", "#f4a261", "#e63946"][
                :len(grouped)
            ],
        )

        ax.set_xlabel("Rainfall Level Group")
        ax.set_ylabel("Average Landslides per Area")
        ax.set_title("Average Landslides by Rainfall Level")

        for bar in bars:
            height = bar.get_height()

            ax.annotate(
                f"{height:.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                fontsize=9,
            )

        plt.xticks(rotation=15)
        ax.grid(axis="y", alpha=0.25)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.markdown("##### Summary by Rainfall Level")

    st.dataframe(
        grouped.rename(
            columns={
                "Rainfall Group": "Rainfall Level",
                "tile_count": "Areas",
                "mean_rain": "Avg Yearly Rainfall (mm)",
                "avg_incidents": "Avg Landslides / Area",
                "total_incidents": "Total Landslides",
                "avg_deaths": "Avg Deaths / Area",
            }
        ).round(2),
        hide_index=True,
        width="stretch",
    )

    zone_summary = (
        df.groupby("Terrain Zone", observed=False)
        .agg(
            tiles=("GRID_ID", "count"),
            avg_slope=("Slope_MEAN", "mean"),
            avg_rain=("MeanRainfall_MEAN", "mean"),
            total_incidents=("Sum incidentno", "sum"),
            avg_incidents=("Sum incidentno", "mean"),
        )
        .reset_index()
    )

    st.markdown("##### Summary by Elevation Region")

    st.dataframe(
        zone_summary.rename(
            columns={
                "Terrain Zone": "Elevation Region",
                "tiles": "Areas",
                "avg_slope": "Avg Hill Steepness (°)",
                "avg_rain": "Avg Yearly Rainfall (mm)",
                "total_incidents": "Total Recorded Landslides",
                "avg_incidents": "Avg Landslides / Area",
            }
        ).round(2),
        hide_index=True,
        width="stretch",
    )


def render_incident_rainfall_events(
    incidents_df: pd.DataFrame,
) -> None:
    """Compare dated incident reports with observed antecedent rainfall."""

    st.subheader(
        "Event-Level Comparison: Reported Incidents vs. Antecedent Rainfall"
    )

    st.write(
        "Explore recorded community landslide incidents alongside observed "
        "rainfall on the incident date and during the preceding seven days."
    )

    if incidents_df.empty:
        st.info("No dated incident reports available to match with rainfall.")
        return

    required = ["latitude", "longitude", "date"]
    missing = [col for col in required if col not in incidents_df.columns]

    if missing:
        st.warning(
            f"Incident data is missing required fields: {', '.join(missing)}"
        )
        return

    valid = incidents_df.copy()

    valid["latitude"] = pd.to_numeric(
        valid["latitude"], errors="coerce"
    )
    valid["longitude"] = pd.to_numeric(
        valid["longitude"], errors="coerce"
    )

    valid["parsed_date"] = pd.to_datetime(
        valid["date"],
        errors="coerce",
    )

    valid = valid.dropna(
        subset=["latitude", "longitude", "parsed_date"]
    ).copy()

    valid["date_str"] = valid["parsed_date"].dt.strftime("%Y-%m-%d")

    valid = valid[
        valid["latitude"].between(-90, 90)
        & valid["longitude"].between(-180, 180)
    ].copy()

    if valid.empty:
        st.info("No incidents with valid coordinates and dates were found.")
        return

    if "location" in valid.columns:
        locations = valid["location"].fillna("Unknown location").astype(str)
    else:
        locations = pd.Series(
            "Unknown location",
            index=valid.index,
        )

    if "severity" in valid.columns:
        severity = valid["severity"].fillna("Unknown").astype(str)
    else:
        severity = pd.Series("Unknown", index=valid.index)

    valid["label"] = (
        locations
        + " ("
        + valid["date_str"]
        + " — "
        + severity
        + ")"
    )

    selected_label = st.selectbox(
        "Select a Reported Landslide Incident",
        valid["label"].tolist(),
    )

    row = valid[valid["label"] == selected_label].iloc[0]

    try:
        event_rain = fetch_incident_window_rainfall(
            latitude=float(row["latitude"]),
            longitude=float(row["longitude"]),
            incident_date=row["date_str"],
            window_before=7,
            window_after=1,
        )
    except Exception as error:
        st.warning(
            f"Could not fetch observed rainfall for this incident: {error}"
        )
        return

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Incident Date", event_rain["incident_date"])

    with c2:
        st.metric(
            "Event-Day Rainfall",
            f"{event_rain['event_day_mm']:.1f} mm",
        )

    with c3:
        st.metric(
            "7-Day Antecedent Rainfall",
            f"{event_rain['antecedent_7d_mm']:.1f} mm",
        )

    with c4:
        st.metric(
            "Peak Day in Window",
            f"{event_rain['peak_window_mm']:.1f} mm",
        )

    win_df = event_rain["daily_df"]

    if not win_df.empty:
        fig, ax = plt.subplots(figsize=(8.0, 3.4))

        colors = [
            "#d62828"
            if pd.Timestamp(day).strftime("%Y-%m-%d")
            == event_rain["incident_date"]
            else "#457b9d"
            for day in win_df["date"]
        ]

        ax.bar(
            win_df["date"].dt.strftime("%m-%d"),
            win_df["rainfall_mm"],
            color=colors,
        )

        ax.set_xlabel("Date (Red = Reported Incident Date)")
        ax.set_ylabel("Daily Rainfall (mm)")
        ax.set_title(
            f"Rainfall Around {row.get('location', 'Selected')} "
            f"({event_rain['incident_date']})"
        )
        ax.grid(axis="y", alpha=0.25)

        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)


if __name__ == "__main__":
    st.set_page_config(
        page_title="Rainfall and Landslide Analysis",
        layout="wide",
    )
    st.title("Rainfall vs. Landslide Incidents")
    render_rainfall_incident_comparison()
