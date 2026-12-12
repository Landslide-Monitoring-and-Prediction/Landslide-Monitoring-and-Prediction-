
import streamlit as st
import pandas as pd

from utils.rainfall_service import fetch_historical_rainfall


st.set_page_config(
    page_title="Historical Rainfall",
    layout="wide"
)

st.title("Historical Rainfall Analysis")

# Kathmandu coordinates for testing
latitude = 27.7172
longitude = 85.3240

# Fetch rainfall data
with st.spinner("Fetching historical rainfall data..."):

    rainfall = fetch_historical_rainfall(
        latitude=latitude,
        longitude=longitude,
        start_date="2025-01-01",
        end_date="2025-12-31"
    )



# # Calculate monthly rainfall
# rainfall["month"] = rainfall["date"].dt.month

# monthly_rainfall = (
#     rainfall.groupby("month", sort=True)["rainfall_mm"]
#     .sum()
#     .reset_index()
# )

# # Convert month numbers to names AFTER grouping
# monthly_rainfall["month"] = monthly_rainfall["month"].apply(
#     lambda x: pd.Timestamp(2025, x, 1).strftime("%B")
# )

# ==========================================
# MONTHLY RAINFALL CALCULATION
# ==========================================

# Extract month number
rainfall["month_num"] = rainfall["date"].dt.month

# Calculate monthly totals and include all 12 months
monthly_rainfall = (
    rainfall.groupby("month_num")["rainfall_mm"]
    .sum()
    .reindex(range(1, 13), fill_value=0)
    .reset_index()
)

# Create actual dates for chronological chart ordering
monthly_rainfall["date"] = pd.to_datetime(
    "2025-" + monthly_rainfall["month_num"].astype(str).str.zfill(2) + "-01"
)

# Create month names for the table
monthly_rainfall["month"] = monthly_rainfall["date"].dt.strftime("%B")

# Display summary
total_rainfall = rainfall["rainfall_mm"].sum()

wet_days = (rainfall["rainfall_mm"] > 0).sum()

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Rainfall",
    f"{total_rainfall:.1f} mm"
)

col2.metric(
    "Average Daily Rainfall",
    f"{rainfall['rainfall_mm'].mean():.2f} mm"
)

col3.metric(
    "Rainy Days",
    f"{wet_days} days"
)

# ==========================================
# MONTHLY RAINFALL CHART
# ==========================================


st.subheader("Monthly Rainfall Trends")

# Use month abbreviations as labels
chart_data = monthly_rainfall.set_index("month_num")[
    ["rainfall_mm"]
]

chart_data.index = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
]

st.bar_chart(
    chart_data,
    x_label="Month",
    y_label="Rainfall (mm)"
)


# Display monthly data
st.subheader("Monthly Rainfall Records")

st.dataframe(
    monthly_rainfall.rename(columns={
        "month": "Month",
        "rainfall_mm": "Total Rainfall (mm)"
    }),
    hide_index=True,
    use_container_width=True
)
