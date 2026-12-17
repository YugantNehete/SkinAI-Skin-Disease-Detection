
import streamlit as st
import requests
import pandas as pd

from pathlib import Path
from collections import Counter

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
    page_title="Patient History | SkinAI",
    page_icon="🗂️",
    layout="wide"
)

BACKEND_URL = "http://127.0.0.1:8001"
PROJECT_ROOT = Path(__file__).resolve().parents[3]


# ============================================================
# SHARED DESIGN AND NAVIGATION
# ============================================================

apply_skinai_style()
sidebar_navigation()

page_header(
    "🗂️ Patient History",
    "Review previous skin analyses, AI predictions, confidence scores and Explainable AI results."
)


# ============================================================
# SESSION STATE
# ============================================================

if "history_data" not in st.session_state:
    st.session_state.history_data = None

if "history_patient_id" not in st.session_state:
    st.session_state.history_patient_id = None


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_confidence(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def get_image_file(image_path):
    if not image_path:
        return None

    try:
        path = Path(str(image_path).replace("\\", "/"))

        if not path.is_absolute():
            path = PROJECT_ROOT / path

        if path.is_file():
            return path

    except (OSError, ValueError):
        pass

    return None


def load_patient_history(patient_id):
    response = requests.get(
        f"{BACKEND_URL}/patients/{int(patient_id)}/history",
        timeout=30
    )

    if response.status_code == 200:
        data = response.json()

        if not isinstance(data, dict):
            raise ValueError("Unexpected response from backend.")

        return data

    if response.status_code == 404:
        return None

    response.raise_for_status()


# ============================================================
# PATIENT SEARCH
# ============================================================

st.markdown("### 1. Search Patient")

with st.form("patient_history_search"):

    patient_id_input = st.number_input(
        "Enter Patient ID",
        min_value=1,
        value=int(st.session_state.history_patient_id or 10),
        step=1
    )

    search_button = st.form_submit_button(
        "🔍 View Patient History",
        use_container_width=True,
        type="primary"
    )


if search_button:

    try:
        with st.spinner("Loading patient history..."):

            data = load_patient_history(patient_id_input)

        if data is None:

            st.session_state.history_data = None
            st.session_state.history_patient_id = None

            st.error(
                "Patient not found. Please check the Patient ID."
            )

        else:

            st.session_state.history_data = data
            st.session_state.history_patient_id = int(
                patient_id_input
            )

            st.success("Patient history loaded successfully.")

    except requests.exceptions.ConnectionError:

        st.error(
            "Backend server is not running. "
            "Start FastAPI on port 8001."
        )

    except requests.exceptions.Timeout:

        st.error("Backend request timed out. Please try again.")

    except requests.exceptions.RequestException as error:

        st.error(f"Backend error: {error}")

    except (ValueError, TypeError) as error:

        st.error(f"Invalid history response: {error}")


# ============================================================
# CLEAR HISTORY
# ============================================================

if st.button("🧹 Clear History"):

    st.session_state.history_data = None
    st.session_state.history_patient_id = None

    st.rerun()


# ============================================================
# DISPLAY PATIENT HISTORY
# ============================================================

history_data = st.session_state.history_data


if isinstance(history_data, dict):

    history = history_data.get("history", [])

    if not isinstance(history, list):
        history = []

    total_analyses = history_data.get(
        "total_analyses",
        len(history)
    )

    selected_patient_id = st.session_state.history_patient_id


    # ========================================================
    # PATIENT INFORMATION
    # ========================================================

    st.markdown("---")
    st.markdown("### 2. Patient Information")

    if history:

        patient_name = history[0].get(
            "patient_name",
            history_data.get("patient_name", "N/A")
        )

        patient_age = history[0].get("age", "N/A")
        patient_gender = history[0].get("gender", "N/A")

    else:

        patient_name = history_data.get("patient_name", "N/A")
        patient_age = "N/A"
        patient_gender = "N/A"

    p1, p2, p3, p4 = st.columns(4)

    p1.metric("Patient ID", selected_patient_id or "N/A")
    p2.metric("Patient Name", patient_name)
    p3.metric("Age", patient_age)
    p4.metric("Gender", patient_gender)


    # ========================================================
    # ANALYSIS SUMMARY
    # ========================================================

    st.markdown("---")
    st.markdown("### 3. Analysis Summary")

    confidence_values = [
        safe_confidence(item.get("confidence"))
        for item in history
        if safe_confidence(item.get("confidence")) is not None
    ]

    average_confidence = (
        sum(confidence_values) / len(confidence_values)
        if confidence_values else 0
    )

    predictions = [
        item.get("predicted_disease", "Unknown")
        for item in history
    ]

    prediction_counts = Counter(predictions)

    most_common_prediction = (
        prediction_counts.most_common(1)[0][0]
        if prediction_counts else "N/A"
    )

    s1, s2, s3 = st.columns(3)

    s1.metric("Total Analyses", total_analyses)

    s2.metric(
        "Average Confidence",
        f"{average_confidence:.2f}%"
    )

    s3.metric(
        "Most Frequent Prediction",
        most_common_prediction
    )


    # ========================================================
    # PREDICTION DISTRIBUTION
    # ========================================================

    st.markdown("### 4. Patient Prediction Summary")

    if prediction_counts:

        prediction_df = pd.DataFrame(
            prediction_counts.items(),
            columns=["Prediction", "Number of Analyses"]
        )

        prediction_df = prediction_df.sort_values(
            "Number of Analyses",
            ascending=False
        )

        st.bar_chart(
            prediction_df.set_index("Prediction"),
            use_container_width=True
        )

    else:

        st.info("No prediction statistics are available.")


    # ========================================================
    # ANALYSIS HISTORY AND FILTERS
    # ========================================================

    st.markdown("---")
    st.markdown("### 5. Previous Analysis Records")

    if not history:

        st.info(
            "No analysis records are available for this patient."
        )

    else:

        available_predictions = sorted(set(predictions))

        filter_col, search_col = st.columns(2)

        with filter_col:

            selected_prediction = st.selectbox(
                "Filter by Prediction",
                ["All Predictions"] + available_predictions
            )

        with search_col:

            search_text = st.text_input(
                "Search Analysis",
                placeholder="Search prediction or analysis ID..."
            )

        filtered_history = []

        for item in history:

            prediction = str(
                item.get("predicted_disease", "Unknown")
            )

            analysis_id = str(
                item.get("analysis_id", "")
            )

            if (
                selected_prediction != "All Predictions"
                and prediction != selected_prediction
            ):
                continue

            if search_text.strip():

                search_value = search_text.strip().lower()

                if (
                    search_value not in prediction.lower()
                    and search_value not in analysis_id.lower()
                ):
                    continue

            filtered_history.append(item)


        st.caption(
            f"Showing {len(filtered_history)} of "
            f"{len(history)} analysis records."
        )


        # ====================================================
        # ANALYSIS RECORD CARDS
        # ====================================================

        for index, analysis in enumerate(filtered_history):

            analysis_id = analysis.get("analysis_id", "N/A")

            prediction = analysis.get(
                "predicted_disease",
                "Unknown"
            )

            confidence = analysis.get("confidence", "N/A")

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
                f"🔬 Analysis #{analysis_id} | {prediction}",
                expanded=(index == 0)
            ):

                c1, c2, c3 = st.columns(3)

                c1.metric("Analysis ID", analysis_id)

                confidence_number = safe_confidence(confidence)

                c2.metric(
                    "Confidence",
                    (
                        f"{confidence_number:.2f}%"
                        if confidence_number is not None
                        else "N/A"
                    )
                )

                c3.metric("Model", model_version)

                st.write("**Prediction:**", prediction)
                st.write("**Analysis Date:**", created_at)


                # --------------------------------------------
                # ORIGINAL IMAGE
                # --------------------------------------------

                image_file = get_image_file(image_path)

                if image_file:

                    st.markdown("#### 🖼️ Original Skin Image")

                    col1, col2, col3 = st.columns([1, 2, 1])

                    with col2:

                        st.image(
                            str(image_file),
                            caption="Analyzed Skin Image",
                            width=350
                        )

                elif image_path:

                    st.caption(
                        "Original image file could not be found."
                    )


                # --------------------------------------------
                # XAI HEATMAP
                # --------------------------------------------

                if image_path:

                    image_name = Path(
                        str(image_path).replace("\\", "/")
                    ).stem

                    heatmap_file = (
                        PROJECT_ROOT
                        / "data"
                        / "xai"
                        / f"{image_name}_heatmap.jpg"
                    )

                    if heatmap_file.is_file():

                        st.markdown(
                            "#### 🧠 Explainable AI Heatmap"
                        )

                        col1, col2, col3 = st.columns([1, 2, 1])

                        with col2:

                            st.image(
                                str(heatmap_file),
                                caption="Grad-CAM Heatmap",
                                width=350
                            )

                    else:

                        st.caption(
                            "No saved XAI heatmap was found for this record."
                        )


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
