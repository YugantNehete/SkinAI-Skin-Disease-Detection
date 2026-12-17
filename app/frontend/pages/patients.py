
import streamlit as st
import requests
import math

from app.frontend.style import (
    apply_skinai_style,
    sidebar_navigation,
    page_header,
    medical_disclaimer,
    footer
)


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

BACKEND_URL = "http://127.0.0.1:8001"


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


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_response_json(response):
    try:
        data = response.json()

        if isinstance(data, dict):
            return data

        return {}

    except (ValueError, TypeError):
        return {}


def safe_text(value, default="N/A"):
    if value is None:
        return default

    try:
        result = str(value).strip()

        if not result or result.lower() in {
            "none",
            "null",
            "nan"
        }:
            return default

        return result

    except Exception:
        return default


def safe_confidence(value):
    if value is None or isinstance(value, bool):
        return None

    try:
        number = float(value)

        if not math.isfinite(number):
            return None

        if number < 0 or number > 100:
            return None

        return number

    except (ValueError, TypeError, OverflowError):
        return None


def get_patient_id(data):
    if not isinstance(data, dict):
        return None

    patient_id = data.get(
        "id",
        data.get("patient_id")
    )

    if patient_id is None:

        patient_data = data.get("patient")

        if isinstance(patient_data, dict):
            patient_id = patient_data.get(
                "id",
                patient_data.get("patient_id")
            )

    try:
        if patient_id is not None:
            return int(patient_id)

    except (ValueError, TypeError, OverflowError):
        return None

    return None


def get_history_records(data):
    if not isinstance(data, dict):
        return []

    history = data.get("history", [])

    if not isinstance(history, list):
        return []

    return [
        item for item in history
        if isinstance(item, dict)
    ]


def get_patient_information(data, patient_id):
    patient_data = data.get("patient")

    if not isinstance(patient_data, dict):
        patient_data = {}

    return {
        "patient_id": data.get(
            "patient_id",
            patient_data.get("id", patient_id)
        ),
        "name": data.get(
            "patient_name",
            patient_data.get("name", "N/A")
        ),
        "age": data.get(
            "age",
            patient_data.get("age", "N/A")
        ),
        "gender": data.get(
            "gender",
            patient_data.get("gender", "N/A")
        )
    }


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "Patient Management",
    "Register patients, find existing records, and manage patient information."
)


# ============================================================
# SESSION STATE
# ============================================================

if "search_patient_id" not in st.session_state:
    st.session_state["search_patient_id"] = int(
        st.session_state.get("last_patient_id", 10)
    )

if "patient_search_result" not in st.session_state:
    st.session_state["patient_search_result"] = None

if "patient_search_result_id" not in st.session_state:
    st.session_state["patient_search_result_id"] = None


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

        st.caption(
            "Enter details to register a new patient."
        )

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
            step=1,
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

            cleaned_name = name.strip()

            if not cleaned_name:

                st.error(
                    "Please enter the patient's name."
                )

            elif len(cleaned_name) > 150:

                st.error(
                    "Patient name must not exceed 150 characters."
                )

            else:

                try:

                    response = requests.post(
                        f"{BACKEND_URL}/patients",
                        json={
                            "name": cleaned_name,
                            "age": int(age),
                            "gender": gender
                        },
                        timeout=15
                    )

                    if response.status_code in [200, 201]:

                        data = safe_response_json(response)

                        new_patient_id = get_patient_id(data)

                        st.success(
                            "Patient registered successfully!"
                        )

                        if new_patient_id is not None:

                            st.session_state["last_patient_id"] = (
                                new_patient_id
                            )

                            st.session_state["search_patient_id"] = (
                                new_patient_id
                            )

                            st.session_state[
                                "patient_search_result"
                            ] = None

                            st.session_state[
                                "patient_search_result_id"
                            ] = None

                            st.info(
                                f"New Patient ID: {new_patient_id}"
                            )

                        else:

                            st.warning(
                                "Patient was registered, but the "
                                "server did not return a recognizable "
                                "Patient ID."
                            )

                            if data:
                                st.json(data)

                    else:

                        st.error(
                            "Unable to register patient. "
                            f"Server returned HTTP {response.status_code}."
                        )

                        error_data = safe_response_json(response)

                        if error_data:
                            st.json(error_data)

                        else:
                            st.write(response.text[:1000])

                except requests.exceptions.Timeout:

                    st.error(
                        "Registration request timed out. "
                        "Please check the backend and try again."
                    )

                except requests.exceptions.ConnectionError:

                    st.error(
                        "Backend server is not running. "
                        "Please start FastAPI on port 8001."
                    )

                except requests.exceptions.RequestException as error:

                    st.error(
                        f"Network error: {str(error)}"
                    )

                except Exception as error:

                    st.error(
                        f"An unexpected error occurred: {str(error)}"
                    )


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

        st.session_state["patient_search_result"] = None
        st.session_state["patient_search_result_id"] = None

        try:

            response = requests.get(
                f"{BACKEND_URL}/patients/{int(patient_id)}/history",
                timeout=30
            )

            if response.status_code == 200:

                data = safe_response_json(response)

                if not data:

                    st.error(
                        "The backend returned an invalid or empty response."
                    )

                else:

                    history = get_history_records(data)

                    patient_info = get_patient_information(
                        data,
                        int(patient_id)
                    )

                    total_analyses = data.get(
                        "total_analyses",
                        len(history)
                    )

                    try:
                        total_analyses = max(
                            0,
                            int(total_analyses)
                        )
                    except (ValueError, TypeError, OverflowError):
                        total_analyses = len(history)

                    result = {
                        "patient": patient_info,
                        "history": history,
                        "total_analyses": total_analyses
                    }

                    st.session_state[
                        "patient_search_result"
                    ] = result

                    st.session_state[
                        "patient_search_result_id"
                    ] = int(patient_id)

                    st.session_state["last_patient_id"] = int(
                        patient_id
                    )

            elif response.status_code == 404:

                st.warning(
                    "Patient not found. Please check the Patient ID."
                )

            else:

                st.error(
                    "Unable to retrieve patient. "
                    f"Server returned HTTP {response.status_code}."
                )

                error_data = safe_response_json(response)

                if error_data:
                    st.json(error_data)

                else:
                    st.write(response.text[:1000])

        except requests.exceptions.Timeout:

            st.error(
                "Patient search timed out. Please try again."
            )

        except requests.exceptions.ConnectionError:

            st.error(
                "Backend server is not running. "
                "Please start FastAPI on port 8001."
            )

        except requests.exceptions.RequestException as error:

            st.error(
                f"Network error: {str(error)}"
            )

        except Exception as error:

            st.error(
                f"An unexpected error occurred: {str(error)}"
            )


# ============================================================
# DISPLAY SEARCH RESULTS
# ============================================================

search_result = st.session_state.get(
    "patient_search_result"
)

search_result_id = st.session_state.get(
    "patient_search_result_id"
)

if (
    isinstance(search_result, dict)
    and search_result_id == int(patient_id)
):

    patient_info = search_result["patient"]
    history = search_result["history"]
    total_analyses = search_result["total_analyses"]

    st.divider()

    st.success(
        "Patient found successfully."
    )

    # ========================================================
    # PATIENT INFORMATION
    # ========================================================

    st.markdown("### 👤 Patient Information")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Patient ID",
            safe_text(patient_info["patient_id"])
        )

    with col2:
        st.metric(
            "Name",
            safe_text(patient_info["name"])
        )

    with col3:
        st.metric(
            "Age",
            safe_text(patient_info["age"])
        )

    with col4:
        st.metric(
            "Gender",
            safe_text(patient_info["gender"])
        )

    # ========================================================
    # ANALYSIS HISTORY
    # ========================================================

    st.markdown("### 📋 Analysis History")

    if not history:

        st.info(
            "This patient has no analysis records yet."
        )

    else:

        st.success(
            f"{total_analyses} analysis record(s) found."
        )

        for analysis_number, analysis in enumerate(
            history,
            start=1
        ):

            analysis_id = safe_text(
                analysis.get("analysis_id"),
                f"Record {analysis_number}"
            )

            disease = safe_text(
                analysis.get(
                    "predicted_disease",
                    analysis.get(
                        "prediction",
                        analysis.get("disease", "Pending")
                    )
                ),
                "Pending"
            )

            confidence = safe_confidence(
                analysis.get("confidence")
            )

            model_version = safe_text(
                analysis.get("model_version")
            )

            created_at = safe_text(
                analysis.get("created_at")
            )

            image_path = safe_text(
                analysis.get("image_path"),
                ""
            )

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

                    st.write("**Model Confidence:**")

                    if confidence is not None:

                        st.write(
                            f"{confidence:.2f}%"
                        )

                    else:

                        st.write("N/A")

                    st.write("**Date:**")
                    st.write(created_at)

                if image_path:

                    st.write("**Image Path:**")

                    st.code(
                        image_path,
                        language=None
                    )

                st.caption(
                    "AI predictions are informational and are "
                    "not confirmed medical diagnoses."
                )


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

st.divider()
medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
