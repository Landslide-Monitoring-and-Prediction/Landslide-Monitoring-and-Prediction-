import streamlit as st
import pandas as pd

from firebase_manager import read_data
from report_summaries import (
    today_report,
    get_district_summary,
    get_high_severity_reports
)

st.markdown("""
<style>
    .hero {
        height: 30vh;
        background-image: url("https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQnx8KgI9P7Gbu-bdgHXf86TsEsDINE_3iezkgPI4gjFBoKgyLKaS9aKHo&s=10");
        background-size: cover;
        background-position: center;
        display: flex;
        flex-direction: column;
        justify-content: center;
        padding-left: 20px;
        gap: 0;
    }

    .hero h1 {
        color: white;
        padding: 0;
        font-size: 25px;
        line-height: 1.8;
    }

    .hero p {
        color: white;
        font-size: 15px;
        padding: 0;
        line-height: 1.8;
    }
</style>

<div class="hero">
    <h1>Welcome To</h1>
    <h1>Landslide Monitor App</h1>
    <p>Track, explore and report landslide information across Nepal</p>
</div>
""", unsafe_allow_html=True)


try:
    data = read_data()

    if isinstance(data, dict):
        clean_records = {
            key: value
            for key, value in data.items()
            if isinstance(value, dict)
        }

        dataDF = pd.DataFrame.from_dict(
            clean_records,
            orient="index"
        ).reset_index(drop=True)
    else:
        dataDF = pd.DataFrame()

except Exception as e:
    st.error(f"Unable to load reports: {e}")
    dataDF = pd.DataFrame()


total = len(dataDF)

if not dataDF.empty and "status" in dataDF.columns:
    statuses = dataDF["status"].fillna("").astype(str).str.strip()

    verified = int((statuses == "Verified").sum())
    pending = int((statuses == "Pending").sum())
    rejected = int((statuses == "Rejected").sum())

else:
    verified = 0
    pending = 0
    rejected = 0


col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f":blue[📋 {total}]")
    st.write("**Total Reports**")

with col2:
    st.markdown(f":green[✅ {verified}]")
    st.write("**Verified**")

with col3:
    st.markdown(f":orange[⌛ {pending}]")
    st.write("**Pending**")

with col4:
    st.markdown(f":red[❌ {rejected}]")
    st.write("**Rejected**")


st.divider()
st.subheader("📅 Daily Summary")

try:
    daily_count = today_report()
    st.metric("Today's Landslide Reports", daily_count)
except Exception as e:
    st.warning(f"Daily summary is unavailable: {e}")


st.divider()
st.subheader("🗺️ District-wise Summary")

try:
    district_data = get_district_summary()

    if district_data:
        districtDF = pd.DataFrame(
            list(district_data.items()),
            columns=["District", "Reports"]
        )

        st.bar_chart(
            districtDF.set_index("District"),
            horizontal=True
        )
    else:
        st.info("No district information available.")

except Exception as e:
    st.warning(f"District summary is unavailable: {e}")


st.divider()
st.subheader("🚨 High-Severity Reports")

try:
    high_reports = get_high_severity_reports()

    if high_reports:
        highDF = pd.DataFrame(high_reports)
        st.dataframe(highDF, use_container_width=True)
    else:
        st.success("No high-severity reports found.")

except Exception as e:
    st.warning(f"High-severity reports are unavailable: {e}")


st.divider()
st.subheader("📋 All Landslide Reports")

if not dataDF.empty:
    st.dataframe(dataDF, use_container_width=True)
else:
    st.info("No landslide reports available.")
