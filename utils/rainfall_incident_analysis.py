from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from scipy.stats import spearmanr

from utils.rainfall_service import (
    fetch_incident_window_rainfall,
    summarize_historical_trends,
)

BASE_DIR = Path(__file__).resolve().parent.parent


@st.cache_data(show_spinner=False)
def load_rainfall_incident_dataset() -> pd.DataFrame:
    """Load Nepal hexagon tile data with rainfall, terrain, and historical landslide metrics."""
    df = pd.read_excel(
        BASE_DIR / "geospatial_data" / "LandslideDatabase.xlsx",
        sheet_name="hexagon tiles",
        na_values=["<Null>"],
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

    df = df.dropna(subset=["MeanRainfall_MEAN", "Sum incidentno", "Slope_MEAN", "ELEV_MEAN"]).copy()
    df["Terrain Zone"] = pd.cut(
        df["ELEV_MEAN"],
        bins=[0, 500, 1500, 3000, 4500, 9000],
        labels=[
            "Terai / Lowlands (<500m)",
            "Lower Mid-Hills (500–1500m)",
            "Upper Mid-Hills (1500–3000m)",
            "High Mountains (3000–4500m)",
            "High Himalayas (>4500m)",
        ],
    )
    return df


def render_historical_rainfall_trends(
    rainfall_df: pd.DataFrame,
    location_label: str,
    tile_mean_annual_mm: float | None = None,
) -> None:
    """Render historical monthly, daily, and rolling 7-day rainfall trend charts."""
    summary = summarize_historical_trends(rainfall_df)
    daily_df = summary["daily_df"]
    monthly_df = summary["monthly_df"]
    yearly_df = summary["yearly_df"]

    if daily_df.empty:
        st.info("No historical rainfall records available for the selected range.")
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Rainfall (Selected Range)", f"{summary['total_mm']:,.1f} mm")
    with c2:
        st.metric("Monsoon Share (Jun–Sep)", f"{summary['monsoon_pct']:.1f}%", delta=f"{summary['monsoon_mm']:,.0f} mm", delta_color="off")
    with c3:
        st.metric("Peak Single-Day Rain", f"{summary['max_day_mm']:.1f} mm", delta=summary["max_day_date"] or "", delta_color="off")
    with c4:
        st.metric("Rainy Days (>=1 mm) / Heavy (>=30 mm)", f"{summary['wet_days']} / {summary['heavy_rain_days']}")

    if tile_mean_annual_mm and not yearly_df.empty:
        avg_annual = float(yearly_df["total_rainfall_mm"].mean())
        diff = avg_annual - tile_mean_annual_mm
        st.caption(
            f"For **{location_label}**, average yearly rainfall in these years is "
            f"**{avg_annual:,.1f} mm/year** compared to the long-term local average of "
            f"**{tile_mean_annual_mm:,.1f} mm/year** ({diff:+.1f} mm/year)."
        )

    # Monthly bar chart highlighting monsoon months
    col_m, col_d = st.columns(2)

    safe_plot_label = location_label.encode("ascii", "ignore").decode("ascii").replace("()", "").strip()
    safe_plot_label = " ".join(safe_plot_label.split())

    with col_m:
        fig, ax = plt.subplots(figsize=(6.2, 4.0))
        num_years = max(1, daily_df["year"].nunique())
        monthly_plot = monthly_df.copy()
        monthly_plot["avg_monthly_mm"] = monthly_plot["rainfall_mm"] / num_years
        bar_colors = ["#1d3557" if m else "#8ecae6" for m in monthly_plot["is_monsoon"]]
        ax.bar(monthly_plot["month"], monthly_plot["avg_monthly_mm"], color=bar_colors)
        ax.set_xlabel("Month")
        ax.set_ylabel("Mean Monthly Rainfall (mm)" if num_years > 1 else "Monthly Rainfall (mm)")
        ax.set_title(f"Monthly Rainfall Pattern - {safe_plot_label} (Dark = Monsoon)")
        ax.grid(axis="y", alpha=0.25)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    with col_d:
        fig, ax = plt.subplots(figsize=(6.2, 4.0))
        ax.bar(daily_df["date"], daily_df["rainfall_mm"], color="#90be6d", alpha=0.65, width=1.5, label="Daily Rainfall (mm)")
        ax2 = ax.twinx()
        ax2.plot(daily_df["date"], daily_df["rolling_7d_mm"], color="#d62828", linewidth=1.5, label="7-Day Rolling Sum (mm)")
        ax.set_xlabel("Date")
        ax.set_ylabel("Daily Rain (mm)")
        ax2.set_ylabel("7-Day Total Rain (mm)", color="#d62828")
        ax.set_title("Daily Rain & 7-Day Running Total")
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
            monthly_df[["month", "rainfall_mm", "wet_days", "max_day_mm"]].rename(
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
    """Compare long-term rainfall with recorded landslide incidents across Nepal."""
    df = load_rainfall_incident_dataset()

    st.subheader("Rainfall vs. Past Landslide Incidents Across Nepal")
    st.write(
        "See how average yearly rainfall compares with past recorded landslides across Nepal. "
        "Use the slope and elevation filters below—heavy rain mainly triggers landslides on steeper "
        "hills and mountains, while flat Terai plains rarely suffer landslides even in heavy rain."
    )

    f1, f2 = st.columns(2)
    with f1:
        min_slope = st.slider(
            "Minimum Hill Steepness Filter (°)",
            min_value=0.0,
            max_value=35.0,
            value=0.0,
            step=2.5,
            help="Set to 10° or 15° to focus on hilly and mountain areas rather than flat plains.",
        )
    with f2:
        selected_zones = st.multiselect(
            "Elevation Regions to Include",
            options=list(df["Terrain Zone"].cat.categories),
            default=list(df["Terrain Zone"].cat.categories),
        )

    filtered = df[(df["Slope_MEAN"] >= min_slope) & (df["Terrain Zone"].isin(selected_zones))].copy()
    if len(filtered) < 10:
        st.warning("Too few areas match this filter. Please lower the steepness filter or select more regions.")
        return

    pearson_all = float(df["MeanRainfall_MEAN"].corr(df["Sum incidentno"]))
    pearson_filt = float(filtered["MeanRainfall_MEAN"].corr(filtered["Sum incidentno"]))
    spearman_filt = float(spearmanr(filtered["MeanRainfall_MEAN"], filtered["Sum incidentno"]).statistic)
    hilly_df = df[df["Slope_MEAN"] >= 15.0]
    pearson_hilly = float(hilly_df["MeanRainfall_MEAN"].corr(hilly_df["Sum incidentno"]))

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Areas Shown", f"{len(filtered):,} / {len(df):,}")
    with m2:
        st.metric("Rainfall–Landslide Link", f"{pearson_filt:+.3f}", delta=f"All Nepal: {pearson_all:+.3f}", delta_color="off")
    with m3:
        st.metric("Rank Trend Match", f"{spearman_filt:+.3f}")
    with m4:
        st.metric("Hilly Areas Link (Slope >= 15°)", f"{pearson_hilly:+.3f}")

    st.caption(
        "A positive number closer to +1 means areas with more rain also had more landslides. "
        "When flat plains are excluded, the link between rainfall and landslides becomes much clearer."
    )

    c_left, c_right = st.columns(2)

    with c_left:
        fig, ax = plt.subplots(figsize=(6.4, 4.4))
        sc = ax.scatter(
            filtered["MeanRainfall_MEAN"],
            filtered["Sum incidentno"],
            c=filtered["Slope_MEAN"],
            cmap="YlOrRd",
            alpha=0.65,
            s=22,
            edgecolors="none",
        )
        cbar = plt.colorbar(sc, ax=ax)
        cbar.set_label("Hill Steepness (°)")
        ax.set_xlabel("Average Yearly Rainfall (mm)")
        ax.set_ylabel("Recorded Landslide Incidents")
        ax.set_title("Yearly Rainfall vs. Landslides (Color = Steepness)")
        ax.grid(alpha=0.25)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    with c_right:
        filtered["Rainfall Group"] = pd.qcut(
            filtered["MeanRainfall_MEAN"],
            q=4,
            labels=[
                "Lowest Rainfall",
                "Low–Moderate Rain",
                "Moderate–High Rain",
                "Highest Rainfall",
            ],
            duplicates="drop",
        )
        grouped = (
            filtered.groupby("Rainfall Group", observed=False)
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
            grouped["Rainfall Group"].astype(str),
            grouped["avg_incidents"],
            color=["#a8dadc", "#457b9d", "#f4a261", "#e63946"][: len(grouped)],
        )
        ax.set_xlabel("Rainfall Level Group")
        ax.set_ylabel("Average Landslides per Area")
        ax.set_title("Average Landslides by Rainfall Level")
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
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


def render_incident_rainfall_events(incidents_df: pd.DataFrame) -> None:
    """Compare dated landslide incident reports with actual antecedent Open-Meteo rainfall."""
    st.subheader("Event-Level Comparison: Reported Incidents vs. Antecedent Rainfall")
    st.write(
        "Inspect recorded community landslide incidents alongside the actual observed rainfall "
        "on the incident date and over the 7 days preceding the event (fetched from Open-Meteo)."
    )

    if incidents_df.empty:
        st.info("No dated incident reports available to match with rainfall.")
        return

    valid = incidents_df.dropna(subset=["latitude", "longitude", "date"]).copy()
    valid["date_str"] = pd.to_datetime(valid["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    valid = valid.dropna(subset=["date_str"])
    if valid.empty:
        st.info("No incidents with valid coordinates and dates found.")
        return

    valid["label"] = (
        valid["location"].astype(str)
        + " ("
        + valid["date_str"]
        + " — "
        + valid.get("severity", "Unknown").astype(str)
        + ")"
    )

    selected_label = st.selectbox("Select a Reported Landslide Incident", valid["label"].tolist())
    row = valid[valid["label"] == selected_label].iloc[0]

    try:
        event_rain = fetch_incident_window_rainfall(
            latitude=float(row["latitude"]),
            longitude=float(row["longitude"]),
            incident_date=row["date_str"],
            window_before=7,
            window_after=1,
        )
    except Exception as e:
        st.warning(f"Could not fetch Open-Meteo rainfall for this incident window: {e}")
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Incident Date", event_rain["incident_date"])
    with c2:
        st.metric("Event-Day Rainfall", f"{event_rain['event_day_mm']:.1f} mm")
    with c3:
        st.metric("7-Day Antecedent Rainfall", f"{event_rain['antecedent_7d_mm']:.1f} mm")
    with c4:
        st.metric("Peak Day in Window", f"{event_rain['peak_window_mm']:.1f} mm")

    win_df = event_rain["daily_df"]
    if not win_df.empty:
        fig, ax = plt.subplots(figsize=(8.0, 3.4))
        colors = [
            "#d62828" if d.strftime("%Y-%m-%d") == event_rain["incident_date"] else "#457b9d"
            for d in win_df["date"]
        ]
        ax.bar(win_df["date"].dt.strftime("%m-%d"), win_df["rainfall_mm"], color=colors)
        ax.set_xlabel("Date (Red = Reported Incident Date)")
        ax.set_ylabel("Daily Rainfall (mm)")
        ax.set_title(f"Rainfall Window Around {row['location']} Incident ({event_rain['incident_date']})")
        ax.grid(axis="y", alpha=0.25)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)


if __name__ == "__main__":
    st.set_page_config(page_title="Rainfall and Landslide Analysis", layout="wide")
    st.title("Rainfall vs. Landslide Incidents")
    render_rainfall_incident_comparison()
