import streamlit as st
from firebase_manager import read_data, update_status
st.set_page_config(
    page_title="Verify Reports",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ Landslide Report Verification")
st.caption("Review and verify pending landslide reports.")
data = read_data()

if data:
    pending_reports = [
        report for report in data.values()
        if report.get("status") == "Pending"
    ]
else:
    pending_reports = []

st.subheader(f"⏳ Pending Reports: {len(pending_reports)}")

if not pending_reports:
    st.success("No pending reports to verify!")

else:
    for report in pending_reports:
        st.divider()

        st.write("**Report ID:**", report.get("id"))
        st.write("**Location:**", report.get("location"))
        st.write("**Date:**", report.get("date"))
        st.write("**Severity:**", report.get("severity"))
        st.write("**Description:**", report.get("description"))
        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "✅ Approve",
                key=f"approve_{report.get('id')}"
            ):
                update_status(report["id"], "Verified")
                st.success("Report verified!")
                st.rerun()

        with col2:
            if st.button(
                "❌ Reject",
                key=f"reject_{report.get('id')}"
            ):
                update_status(report["id"], "Rejected")
                st.warning("Report rejected.")
                st.rerun()