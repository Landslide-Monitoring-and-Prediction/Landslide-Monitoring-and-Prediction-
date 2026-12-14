import streamlit as st
from firebase_manager import read_data, update_status, admin_login
st.set_page_config(
    page_title="Verify Reports",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ Landslide Report Verification")
st.caption("Review and verify pending landslide reports.")
# ADMIN LOGIN
if "admin_user" not in st.session_state:
    st.session_state["admin_user"] = None

if st.session_state["admin_user"] is None:

    st.subheader("🔐 Admin Login")

    email = st.text_input("Admin Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        try:
            user = admin_login(email, password)
            st.session_state["admin_user"] = user
            st.success("Admin login successful!")
            st.rerun()

        except Exception as e:
            st.error(f"Login error: {e}")

    st.stop()

# LOGGED-IN ADMIN
st.success("Authenticated administrator")

if st.button("Logout"):
    st.session_state["admin_user"] = None
    st.rerun()
    
data = read_data()

if data:
    pending_reports = [
        report for report in data.values()
        if isinstance(report, dict) and report.get("status") == "Pending"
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
                update_status(report["id"], "Verified", st.session_state["admin_user"]["idToken"])
                st.success("Report verified!")
                st.rerun()

        with col2:
            if st.button(
                "❌ Reject",
                key=f"reject_{report.get('id')}"
            ):
                update_status(report["id"], "Rejected" , st.session_state["admin_user"]["idToken"])
                st.warning("Report rejected.")
                st.rerun()
