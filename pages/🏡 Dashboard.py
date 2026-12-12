import streamlit as st
import pandas as pd
from firebase_manager import read_data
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
    clean_records = {k: v for k, v in data.items() if isinstance(v, dict)}
    dataDF = pd.DataFrame.from_dict(clean_records, orient="index").reset_index(drop=True)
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
col1,col2,col3 = st.columns(3)
with col1:
    st.markdown(f":blue[📋 {total}]")
    st.write("**Total Report**")
with col2:
    st.markdown(f":green[✅ {verified}]")
    st.write("**Verified**")
with col3:
    st.markdown(f":yellow[⌛ {pending}]")
    st.write("**Pending**")
st.dataframe(dataDF, use_container_width = True)