import streamlit as st 
from datetime import date
from firebase_manager import create_data
from geocoding import get_coordinate
from ai_assistant import extract_landslide_info,get_missing_info,get_questions,convert_date,collect_missing_info,validate_report
from duplicate_detector import find_duplicates
import uuid

# PAGE DESIGN
st.set_page_config(
    page_title="Report a Landslide",
    page_icon="⛰️",
    layout="centered"
)

st.title("⛰️ Report a Landslide")
st.caption("Help us monitor landslide incidents across Nepal.")

st.divider()

# USER REPORT
st.title("REPORT AN INCIDENT")
st.subheader("🤖 AI-Assisted Reporting")
user_message = st.text_area(
    "Describe what happened:",
    placeholder="Example: Yesterday, heavy rainfall caused a landslide in Mugling, Chitwan. The road is partially blocked."
)
ai_pressed = st.button("Extract Report Details")


# AI EXTRACTION

if ai_pressed:
    if not user_message.strip():
        st.warning("Please describe the landslide first.")
    else:
        with st.spinner("AI is analyzing your report..."):
            st.session_state["ai_result"]= extract_landslide_info(user_message)
        st.session_state["report_submitted"] = False
        st.session_state["report_id"] = None
        st.session_state["review_saved"] = False

if "ai_result" in st.session_state:
    result = st.session_state["ai_result"]
    missing = get_missing_info(result)
    # st.write("Current result:", result)
    # st.write("Still missing:", missing)

    if missing:
        st.warning("Some information is missing. Please provide it.")
        with st.form("missing_info_form"):
            answers = {}
            for field in missing:
                answers[field] = st.text_input(f"Enter {field.replace('_', ' ').title()}")
            submitted = st.form_submit_button("Save Information")

            if submitted:
                for field, value in answers.items():
                    result[field] = value.strip() if value.strip() else None
                st.session_state["ai_result"] = result
                st.rerun()

    else:
        converted_date = convert_date(result["date"])

        if converted_date is not None:
            result["date"] = converted_date

        errors = validate_report(result)

        if errors:
            st.error("Please correct the following information:")

            for error in errors:
                st.write("❌", error)

            with st.form("correct_errors_form"):
                corrected = {}

                for field in ["location", "district", "date", "severity", "description"]:
                    if any(field in error.lower() for error in errors):
                        corrected[field] = st.text_input(
                            f"Correct {field.replace('_', ' ').title()}",
                            value=str(result.get(field) or "")
                        )

                correct_pressed = st.form_submit_button("Check Again")

                if correct_pressed:
                    for field, value in corrected.items():
                        result[field] = value.strip()

                    st.session_state["ai_result"] = result
                    st.rerun()

        else:
            st.success("All required information is available!")
            st.subheader("📝 Review Your Report")
            st.write("Check the extracted information and correct it if necessary")

            with st.form("review_report_form"):
                location = st.text_input("Location" , value = result["location"])
                district = st.text_input("District" , value = result["district"])
                report_date = st.date_input ("Date of occurence" , value = date.fromisoformat(result["date"]),min_value = date(2000,1,1) , max_value = date.today() )
                severity = st.selectbox("Severity", ["High", "Medium", "Low", "Unknown"], index=["High", "Medium", "Low", "Unknown"].index(result["severity"]))
                description = st.text_area("Description",value=result["description"])
                review_pressed = st.form_submit_button("Save Changes")

            if review_pressed:
                result["location"] = location.strip()
                result["district"] = district.strip()
                result["date"] = report_date.isoformat()
                result["severity"] = severity
                result["description"] = description.strip()

                errors = validate_report(result)

                if errors:
                    st.error("Please correct the following information:")

                    for error in errors:
                        st.write("❌", error)

                    with st.form("correct_errors_form"):
                        corrected = {}

                        for field in ["location", "district", "date", "description"]:
                            if any(field in error.lower() for error in errors):
                                corrected[field] = st.text_input(
                                    f"Correct {field.replace('_', ' ').title()}",
                                    value=str(result.get(field) or "")
                                )

                        correct_pressed = st.form_submit_button("Check Again")

                        if correct_pressed:
                            for field, value in corrected.items():
                                result[field] = value.strip()

                            st.session_state["ai_result"] = result
                            st.rerun()

                else:
                    st.success("All required information is available!")

            st.json(result)

            if not st.session_state.get("report_submitted", False) and not st.session_state.get("duplicate_review", False):

                confirm_pressed = st.button("Confirm & Submit Report")

                if confirm_pressed:

                    coordinates = get_coordinate(
                        result["location"],
                        result["district"]
                    )

                    if coordinates is None:
                        st.error("Location not found! Please check the location and district.")

                    else:
                        report_id = "SA" + uuid.uuid4().hex[:8].upper()

                        new_report = {
                            "id": report_id,
                            "location": result["location"],
                            "district": result["district"],
                            "latitude": coordinates["latitude"],
                            "longitude": coordinates["longitude"],
                            "date": result["date"],
                            "severity": result["severity"],
                            "description": result["description"],
                            "status": "Pending"
                        }

                        try:
                            duplicates = find_duplicates(new_report)

                            new_report["possible_duplicate"] = len(duplicates) > 0
                            new_report["duplicate_matches"] = [
                                report["id"] for report in duplicates
                            ]
                            if duplicates:
                                st.session_state["pending_report"] = new_report
                                st.session_state["duplicate_candidates"] = duplicates
                                st.session_state["duplicate_review"] = True
                                st.rerun()

                            else:
                                create_data(report_id, new_report)
                                st.session_state["report_submitted"] = True
                                st.session_state["report_id"] = report_id
                                st.success("Your report was successfully submitted!")

                        except Exception as e:
                            st.error(f"Submission failed: {e}")

            if st.session_state.get("duplicate_review", False):
                st.warning("⚠️ Possible duplicate reports found!")

                st.write("Please review these existing reports before submitting.")

                duplicates = st.session_state["duplicate_candidates"]

                for report in duplicates:
                    st.markdown(f"**Report ID:** {report.get('id')}")
                    st.write("Location:", report.get("location"))
                    st.write("Date:", report.get("date"))
                    st.write("Description:", report.get("description"))
                    st.divider()

                col1, col2 = st.columns(2)

                with col1:
                    submit_anyway = st.button("Submit Anyway")

                with col2:
                    cancel_submission = st.button("Cancel")

                if submit_anyway:
                    pending_report = st.session_state["pending_report"]

                    try:
                        create_data(pending_report["id"], pending_report)

                        st.session_state["report_submitted"] = True
                        st.session_state["report_id"] = pending_report["id"]
                        st.session_state["duplicate_review"] = False

                        st.success("Report submitted with a duplicate warning!")

                        st.rerun()

                    except Exception as e:
                        st.error(f"Firebase submission failed: {e}")

                if cancel_submission:
                    st.session_state["duplicate_review"] = False
                    st.session_state["pending_report"] = None
                    st.session_state["duplicate_candidates"] = []
                    st.info("Submission cancelled.")

            # SUCCESS MESSAGE

            if st.session_state.get("report_submitted", False):

                st.success("Your report was successfully submitted!")

                st.write("Report ID:", st.session_state.get("report_id"))
                st.info("Your report is awaiting verification.")