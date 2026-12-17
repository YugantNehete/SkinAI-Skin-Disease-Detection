
import streamlit as st
import requests

from app.frontend.style import (
    apply_skinai_style,
    sidebar_navigation,
    page_header,
    medical_disclaimer,
    footer
)

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Patients | SkinAI",
    page_icon="👤",
    layout="wide"
)

apply_skinai_style()
sidebar_navigation()

BACKEND_URL = "http://127.0.0.1:8001"

# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "Patient Management",
    "Register patients, find existing records, and manage patient information."
)

# ============================================================
# TWO SIDE-BY-SIDE SECTIONS
# ============================================================

register_col, search_col = st.columns(2, gap="large")

# ============================================================
# REGISTER NEW PATIENT
# ============================================================

with register_col:

    st.markdown("### ➕ Register New Patient")

    with st.container(border=True):

        st.caption("Enter details to register a new patient.")

        name = st.text_input(
            "Patient Name",
            placeholder="Enter full name",
            key="patient_name"
        )

        age = st.number_input(
            "Age",
            min_value=1,
            max_value=120,
            value=25,
            key="patient_age"
        )

        gender = st.selectbox(
            "Gender",
            ["Male", "Female", "Other"],
            key="patient_gender"
        )

        st.write("")

        if st.button(
            "➕ Register Patient",
            type="primary",
            use_container_width=True,
            key="register_patient_button"
        ):

            if not name.strip():
                st.error("Please enter the patient's name.")

            else:
                try:
                    response = requests.post(
                        f"{BACKEND_URL}/patients",
                        json={
                            "name": name.strip(),
                            "age": age,
                            "gender": gender
                        },
                        timeout=10
                    )

                    if response.status_code in [200, 201]:

                        data = response.json()

                        new_patient_id = data.get("id")

                        if new_patient_id is None:
                            new_patient_id = data.get("patient_id")

                        if new_patient_id is None:
                            patient_data = data.get("patient")

                            if isinstance(patient_data, dict):
                                new_patient_id = patient_data.get("id")

                        st.success("Patient registered successfully!")

                        if new_patient_id is not None:
                            st.info(f"Patient ID: {new_patient_id}")
                        else:
                            st.warning(
                                "Patient saved, but Patient ID was not returned."
                            )
                            st.json(data)

                    else:
                        st.error(
                            f"Unable to register patient. "
                            f"Server returned {response.status_code}."
                        )

                        try:
                            st.json(response.json())
                        except Exception:
                            st.write(response.text)

                except requests.exceptions.ConnectionError:
                    st.error(
                        "Backend server is not running. "
                        "Please start FastAPI on port 8001."
                    )

                except Exception as error:
                    st.error(f"An error occurred: {str(error)}")


# ============================================================
# FIND EXISTING PATIENT
# ============================================================

with search_col:

    st.markdown("### 🔎 Find Existing Patient")

    with st.container(border=True):

        st.caption(
            "Enter a Patient ID to view patient information "
            "and previous analysis records."
        )

        patient_id = st.number_input(
            "Patient ID",
            min_value=1,
            value=10,
            step=1,
            key="search_patient_id"
        )

        search_patient = st.button(
            "🔎 Search Patient",
            type="primary",
            use_container_width=True,
            key="search_patient_button"
        )

    # ========================================================
    # SEARCH ACTION
    # ========================================================

    if search_patient:

        try:
            response = requests.get(
                f"{BACKEND_URL}/patients/{patient_id}/history",
                timeout=30
            )

            if response.status_code == 200:

                data = response.json()

                patient_name = data.get("patient_name", "N/A")
                patient_age = data.get("age", "N/A")
                patient_gender = data.get("gender", "N/A")

                returned_patient_id = data.get(
                    "patient_id",
                    patient_id
                )

                history = data.get("history", [])

                total_analyses = data.get(
                    "total_analyses",
                    len(history)
                )

                st.success("Patient found successfully.")

                # PATIENT INFORMATION

                st.markdown("### 👤 Patient Information")

                col1, col2 = st.columns(2)

                with col1:
                    st.metric("Patient ID", returned_patient_id)
                    st.metric("Name", patient_name)

                with col2:
                    st.metric("Age", patient_age)
                    st.metric("Gender", patient_gender)

                # ANALYSIS HISTORY

                st.markdown("### 📋 Analysis History")

                if not history:
                    st.info(
                        "This patient has no analysis records yet."
                    )

                else:
                    st.success(
                        f"{total_analyses} analysis record(s) found."
                    )

                    for analysis in history:

                        analysis_id = analysis.get(
                            "analysis_id",
                            "N/A"
                        )

                        disease = analysis.get(
                            "predicted_disease",
                            "Pending"
                        )

                        confidence = analysis.get("confidence")

                        model_version = analysis.get(
                            "model_version",
                            "N/A"
                        )

                        created_at = analysis.get(
                            "created_at",
                            "N/A"
                        )

                        image_path = analysis.get("image_path")

                        with st.expander(
                            f"Analysis #{analysis_id} — {disease}"
                        ):

                            info_col1, info_col2 = st.columns(2)

                            with info_col1:
                                st.write("**Prediction:**")
                                st.write(disease)

                                st.write("**Model:**")
                                st.write(model_version)

                            with info_col2:
                                st.write("**Confidence:**")

                                if confidence is not None:
                                    st.write(
                                        f"{float(confidence):.2f}%"
                                    )
                                else:
                                    st.write("N/A")

                                st.write("**Date:**")
                                st.write(created_at)

                            if image_path:
                                st.write("**Image Path:**")
                                st.code(image_path, language=None)

            elif response.status_code == 404:

                st.warning(
                    "Patient not found. Please check the Patient ID."
                )

            else:
                st.error(
                    f"Unable to retrieve patient. "
                    f"Server returned {response.status_code}."
                )

                try:
                    st.json(response.json())
                except Exception:
                    st.write(response.text)

        except requests.exceptions.ConnectionError:
            st.error(
                "Backend server is not running. "
                "Please start FastAPI on port 8001."
            )

        except Exception as error:
            st.error(f"An error occurred: {str(error)}")


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

medical_disclaimer()

# ============================================================
# FOOTER
# ============================================================

footer()
