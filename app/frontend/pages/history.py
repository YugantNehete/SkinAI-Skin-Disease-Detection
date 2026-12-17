
import streamlit as st
import requests
import pandas as pd
import math

from pathlib import Path
from collections import Counter


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

BACKEND_URL = "http://127.0.0.1:8001"
PROJECT_ROOT = Path(__file__).resolve().parents[3]


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Patient History | SkinAI",
    page_icon="🗂️",
    layout="wide"
)


# ============================================================
# SHARED DESIGN AND NAVIGATION
# ============================================================

from app.frontend.style import (
    apply_skinai_style,
    sidebar_navigation,
    page_header,
    medical_disclaimer,
    footer
)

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
    """
    Validate confidence as a percentage between 0 and 100.
    Invalid, non-finite and missing values return None.
    """

    if value is None or isinstance(value, bool):
        return None

    try:
        confidence = float(value)

        if not math.isfinite(confidence):
            return None

        if not 0 <= confidence <= 100:
            return None

        return confidence

    except (TypeError, ValueError, OverflowError):
        return None


def safe_text(value, default="N/A"):
    """Safely convert values into display text."""

    if value is None:
        return default

    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass

    try:
        value = str(value).strip()
    except Exception:
        return default

    return value if value else default


def safe_record_value(record, *fields, default=None):
    """Return the first available value from a dictionary."""

    if not isinstance(record, dict):
        return default

    for field in fields:
        value = record.get(field)

        if value is not None:
            return value

    return default


def get_image_file(image_path):
    """
    Resolve an image path relative to the project root
    or use an existing absolute path.
    """

    if not image_path:
        return None

    try:
        path = Path(
            str(image_path).replace("\\", "/")
        )

        if not path.is_absolute():
            path = PROJECT_ROOT / path

        path = path.resolve()

        if path.is_file():
            return path

    except (OSError, ValueError, TypeError):
        pass

    return None


def get_heatmap_file(analysis):
    """
    Locate the saved Grad-CAM heatmap.

    First checks paths saved by the backend.
    If unavailable, attempts the existing data/xai naming convention.
    """

    if not isinstance(analysis, dict):
        return None

    saved_heatmap_path = safe_record_value(
        analysis,
        "heatmap_path",
        "gradcam_path",
        "xai_path",
        "explanation_image_path"
    )

    if saved_heatmap_path:
        saved_file = get_image_file(saved_heatmap_path)

        if saved_file:
            return saved_file

    image_path = safe_record_value(
        analysis,
        "image_path",
        "original_image_path"
    )

    if not image_path:
        return None

    try:
        image_name = Path(
            str(image_path).replace("\\", "/")
        ).stem

        xai_directory = PROJECT_ROOT / "data" / "xai"

        possible_files = [
            xai_directory / f"{image_name}_heatmap.jpg",
            xai_directory / f"{image_name}_heatmap.jpeg",
            xai_directory / f"{image_name}_heatmap.png"
        ]

        for heatmap_file in possible_files:

            if heatmap_file.is_file():
                return heatmap_file

    except (OSError, ValueError, TypeError):
        pass

    return None


def load_patient_history(patient_id):
    """Retrieve patient history from the existing backend API."""

    try:
        patient_id = int(patient_id)

        if patient_id < 1:
            raise ValueError("Patient ID must be greater than zero.")

    except (TypeError, ValueError):
        raise ValueError("Invalid Patient ID.")

    response = requests.get(
        f"{BACKEND_URL}/patients/{patient_id}/history",
        timeout=30
    )

    if response.status_code == 200:

        try:
            data = response.json()

        except ValueError:
            raise ValueError(
                "Backend returned an invalid JSON response."
            )

        if not isinstance(data, dict):
            raise ValueError(
                "Unexpected response format from backend."
            )

        return data

    if response.status_code == 404:
        return None

    response.raise_for_status()


def get_patient_detail(history_data, history, field, default="N/A"):
    """
    Read patient information from the first history record,
    then fall back to the main API response.
    """

    if history:
        value = history[0].get(field)

        if value is not None:
            return safe_text(value, default)

    return safe_text(
        history_data.get(field),
        default
    )


def get_prediction(analysis):
    """Read prediction using supported backend field names."""

    return safe_text(
        safe_record_value(
            analysis,
            "predicted_disease",
            "prediction",
            "disease",
            "label"
        ),
        "Unknown"
    )


def get_analysis_id(analysis):
    """Read analysis ID safely."""

    return safe_text(
        safe_record_value(
            analysis,
            "analysis_id",
            "id"
        )
    )


# ============================================================
# 1. PATIENT SEARCH
# ============================================================

st.markdown("### 1. Search Patient")

saved_patient_id = st.session_state.history_patient_id

if saved_patient_id is None:
    saved_patient_id = st.session_state.get(
        "last_patient_id",
        10
    )

try:
    saved_patient_id = int(saved_patient_id)

    if saved_patient_id < 1:
        saved_patient_id = 10

except (TypeError, ValueError):
    saved_patient_id = 10


with st.form("patient_history_search"):

    patient_id_input = st.number_input(
        "Enter Patient ID",
        min_value=1,
        value=saved_patient_id,
        step=1
    )

    search_button = st.form_submit_button(
        "🔍 View Patient History",
        use_container_width=True,
        type="primary"
    )


if search_button:

    # Clear old data before loading another patient.
    st.session_state.history_data = None
    st.session_state.history_patient_id = None

    try:

        with st.spinner("Loading patient history..."):

            data = load_patient_history(patient_id_input)

        if data is None:

            st.error(
                "Patient not found. Please check the Patient ID."
            )

        else:

            st.session_state.history_data = data

            st.session_state.history_patient_id = int(
                patient_id_input
            )

            st.session_state.last_patient_id = int(
                patient_id_input
            )

            # Clear filters from the previously selected patient.
            st.session_state.pop(
                "history_prediction_filter",
                None
            )

            st.session_state.pop(
                "history_search_text",
                None
            )

            st.success(
                "Patient history loaded successfully."
            )

    except requests.exceptions.ConnectionError:

        st.error(
            "Backend server is not running. "
            "Start FastAPI on port 8001."
        )

    except requests.exceptions.Timeout:

        st.error(
            "Backend request timed out. Please try again."
        )

    except requests.exceptions.RequestException as error:

        st.error(
            f"Backend error: {error}"
        )

    except (ValueError, TypeError) as error:

        st.error(
            f"Invalid history response: {error}"
        )

    except Exception as error:

        st.error(
            f"Unexpected error: {error}"
        )


# ============================================================
# CLEAR HISTORY
# ============================================================

if st.button(
    "🧹 Clear History",
    key="clear_history_button"
):

    st.session_state.history_data = None
    st.session_state.history_patient_id = None

    st.session_state.pop(
        "history_prediction_filter",
        None
    )

    st.session_state.pop(
        "history_search_text",
        None
    )

    st.rerun()


# ============================================================
# 2. DISPLAY PATIENT HISTORY
# ============================================================

history_data = st.session_state.history_data


if isinstance(history_data, dict):

    history = history_data.get("history", [])

    if not isinstance(history, list):
        history = []

    # Keep only valid dictionary records.
    history = [
        item for item in history
        if isinstance(item, dict)
    ]

    total_analyses = history_data.get(
        "total_analyses",
        len(history)
    )

    try:
        total_analyses = int(total_analyses)

        if total_analyses < 0:
            total_analyses = len(history)

    except (TypeError, ValueError, OverflowError):
        total_analyses = len(history)

    selected_patient_id = (
        st.session_state.history_patient_id
    )

    # ========================================================
    # 3. PATIENT INFORMATION
    # ========================================================

    st.markdown("---")
    st.markdown("### 2. Patient Information")

    patient_name = get_patient_detail(
        history_data,
        history,
        "patient_name"
    )

    patient_age = get_patient_detail(
        history_data,
        history,
        "age"
    )

    patient_gender = get_patient_detail(
        history_data,
        history,
        "gender"
    )

    p1, p2, p3, p4 = st.columns(4)

    p1.metric(
        "Patient ID",
        safe_text(selected_patient_id)
    )

    p2.metric(
        "Patient Name",
        patient_name
    )

    p3.metric(
        "Age",
        patient_age
    )

    p4.metric(
        "Gender",
        patient_gender
    )

    # ========================================================
    # 4. ANALYSIS SUMMARY
    # ========================================================

    st.markdown("---")
    st.markdown("### 3. Analysis Summary")

    confidence_values = []

    for item in history:

        confidence = safe_confidence(
            item.get("confidence")
        )

        if confidence is not None:
            confidence_values.append(confidence)

    average_confidence = (
        sum(confidence_values) / len(confidence_values)
        if confidence_values
        else None
    )

    predictions = [
        get_prediction(item)
        for item in history
    ]

    prediction_counts = Counter(predictions)

    most_common_prediction = (
        prediction_counts.most_common(1)[0][0]
        if prediction_counts
        else "N/A"
    )

    s1, s2, s3 = st.columns(3)

    s1.metric(
        "Total Analyses",
        total_analyses
    )

    s2.metric(
        "Average Model Confidence",
        (
            f"{average_confidence:.2f}%"
            if average_confidence is not None
            else "N/A"
        )
    )

    s3.metric(
        "Most Frequent AI Prediction",
        most_common_prediction
    )

    if confidence_values:

        st.caption(
            f"Average calculated from {len(confidence_values)} "
            f"valid model confidence value(s)."
        )

    st.caption(
        "Confidence values represent model outputs and should not "
        "be interpreted as the probability of having a disease."
    )

    # ========================================================
    # 5. PREDICTION DISTRIBUTION
    # ========================================================

    st.markdown("---")
    st.markdown("### 4. Patient Prediction Summary")

    if prediction_counts:

        prediction_df = pd.DataFrame(
            prediction_counts.items(),
            columns=[
                "Prediction",
                "Number of Analyses"
            ]
        )

        prediction_df = prediction_df.sort_values(
            "Number of Analyses",
            ascending=False
        )

        st.bar_chart(
            prediction_df.set_index("Prediction"),
            use_container_width=True
        )

        st.caption(
            "This chart summarizes AI predictions recorded "
            "for this patient. It does not represent confirmed diagnoses."
        )

    else:

        st.info(
            "No prediction statistics are available."
        )

    # ========================================================
    # 6. ANALYSIS HISTORY AND FILTERS
    # ========================================================

    st.markdown("---")
    st.markdown("### 5. Previous Analysis Records")

    if not history:

        st.info(
            "No analysis records are available for this patient."
        )

    else:

        available_predictions = sorted(
            set(predictions)
        )

        filter_col, search_col = st.columns(2)

        with filter_col:

            selected_prediction = st.selectbox(
                "Filter by Prediction",
                ["All Predictions"] + available_predictions,
                key="history_prediction_filter"
            )

        with search_col:

            search_text = st.text_input(
                "Search Analysis",
                placeholder="Search prediction or analysis ID...",
                key="history_search_text"
            )

        filtered_history = []

        search_value = search_text.strip().lower()

        for item in history:

            prediction = get_prediction(item)

            analysis_id = get_analysis_id(item)

            if (
                selected_prediction != "All Predictions"
                and prediction != selected_prediction
            ):
                continue

            if search_value:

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

        if not filtered_history:

            st.info(
                "No analysis records match the selected filters."
            )

        # ====================================================
        # 7. ANALYSIS RECORD CARDS
        # ====================================================

        for index, analysis in enumerate(filtered_history):

            analysis_id = get_analysis_id(analysis)

            prediction = get_prediction(analysis)

            confidence = safe_confidence(
                analysis.get("confidence")
            )

            model_version = safe_text(
                analysis.get("model_version")
            )

            created_at = safe_text(
                analysis.get("created_at")
            )

            image_path = safe_record_value(
                analysis,
                "image_path",
                "original_image_path"
            )

            with st.expander(
                f"🔬 Analysis #{analysis_id} | {prediction}",
                expanded=(index == 0)
            ):

                # --------------------------------------------
                # ANALYSIS DETAILS
                # --------------------------------------------

                st.markdown("#### Analysis Details")

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Analysis ID",
                    analysis_id
                )

                c2.metric(
                    "Model Confidence",
                    (
                        f"{confidence:.2f}%"
                        if confidence is not None
                        else "N/A"
                    )
                )

                c3.metric(
                    "Model Version",
                    model_version
                )

                st.write(
                    "**AI Prediction:**",
                    prediction
                )

                st.write(
                    "**Analysis Date:**",
                    created_at
                )

                st.caption(
                    "The AI prediction and confidence score are "
                    "informational model outputs, not a confirmed "
                    "medical diagnosis."
                )

                # --------------------------------------------
                # IMAGE FILES
                # --------------------------------------------

                image_file = get_image_file(image_path)

                heatmap_file = get_heatmap_file(analysis)

                if image_file or heatmap_file:

                    st.markdown(
                        "#### 🖼️ Analysis Images"
                    )

                    image_col1, image_col2 = st.columns(
                        2,
                        gap="large"
                    )

                    # Original image.
                    with image_col1:

                        if image_file:

                            st.image(
                                str(image_file),
                                caption="Original Analyzed Image",
                                width=350
                            )

                        else:

                            st.info(
                                "Original image is not available."
                            )

                    # Grad-CAM heatmap.
                    with image_col2:

                        if heatmap_file:

                            st.image(
                                str(heatmap_file),
                                caption="Grad-CAM Heatmap",
                                width=350
                            )

                        else:

                            st.info(
                                "No saved XAI heatmap was found "
                                "for this analysis."
                            )

                    if heatmap_file:

                        st.caption(
                            "Grad-CAM highlights image regions that "
                            "may have influenced the model's prediction. "
                            "It does not identify or confirm a disease."
                        )

                else:

                    st.info(
                        "No original image or XAI heatmap is available "
                        "for this analysis record."
                    )


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
