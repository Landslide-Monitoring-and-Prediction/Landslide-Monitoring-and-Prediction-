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
        height : 30vh;
        background-image : url("https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQnx8KgI9P7Gbu-bdgHXf86TsEsDINE_3iezkgPI4gjFBoKgyLKaS9aKHo&s=10");
        background-size : cover;
        background-position: center;
        display: flex;
        flex-direction: column;
        justify-content: center;
        padding-left: 10px;
        gap : 0px;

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
<div class = "hero">
    <h1> Welcome To </h1>
    <h1> Landslide Monitor App </h1>
    <p> Track, explore and report landslide information across Nepal </p> 
</div>
""", unsafe_allow_html = True)
data = read_data()

if isinstance(data, dict) and data:
    clean_records = {
        k: v for k, v in data.items()
        if isinstance(v, dict)
    }

    dataDF = pd.DataFrame.from_dict(
        clean_records, orient="index"
    ).reset_index(drop=True)

else:
    dataDF = pd.DataFrame()

if not dataDF.empty:
    total = len(dataDF)
    verified = (dataDF["status"] == "Verified").sum()
    pending = (dataDF["status"] == "Pending").sum()
    rejected = (dataDF["status"] == "Rejected").sum()

else:
    dataDF = pd.DataFrame()

if not dataDF.empty and "status" in dataDF.columns:
    total = len(dataDF)
    verified = int((dataDF["status"] == "Verified").sum())
    pending = int((dataDF["status"] == "Pending").sum())
else:
    total = len(dataDF)
    verified = 0
    pending = 0
    rejected = 0
col1,col2,col3,col4 = st.columns(4)
with col1:
    st.markdown(f":blue[📋 {total}]")
    st.write("**Total Report**")
with col2:
    st.markdown(f":green[✅ {verified}]")
    st.write("**Verified**")
with col3:
    st.markdown(f":yellow[⌛ {pending}]")
    st.write("**Pending**")
with col4:
    st.markdown(f":red[❌{rejected}]")
    st.write("**Rejected**")
# DAILY SUMMARY

st.divider()
st.subheader("📅 Daily Summary")

daily_count = today_report()

st.metric("Today's Landslide Reports", daily_count)


# DISTRICT-WISE SUMMARY

st.divider()
st.subheader("🗺️ District-wise Summary")

district_data = get_district_summary()

if district_data:
    districtDF = pd.DataFrame(
        list(district_data.items()),
        columns=["District", "Reports"]
    )

    st.bar_chart(districtDF.set_index("District"),horizontal=True)

else:
    st.info("No district information available.")


# HIGH SEVERITY REPORTS

st.divider()
st.subheader("🚨 High-Severity Reports")

high_reports = get_high_severity_reports()

if high_reports:
    highDF = pd.DataFrame(high_reports)
    st.dataframe(highDF, use_container_width=True)

else:
    st.success("No high-severity reports found.")


# ALL REPORTS

st.divider()
st.subheader("📋 All Landslide Reports")

st.dataframe(dataDF, use_container_width=True)