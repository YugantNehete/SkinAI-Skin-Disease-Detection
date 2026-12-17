
import streamlit as st
import requests
import math
import re
import pandas as pd
import sys

from pathlib import Path


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BACKEND_URL = "http://127.0.0.1:8001"


# ============================================================
# IMPORTS
# ============================================================

from app.reports.report_generator import generate_medical_report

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
    page_title="Medical Reports | SkinAI",
    page_icon="📄",
    layout="wide"
)

apply_skinai_style()
sidebar_navigation()


# ============================================================
# SESSION STATE
# ============================================================

if "report_history" not in st.session_state:
    st.session_state.report_history = None

if "report_patient_id" not in st.session_state:
    st.session_state.report_patient_id = None


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_confidence(value):
    """Validate a model confidence percentage."""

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
    """Return safe display text for missing values."""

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


def get_analysis_probabilities(analysis):
    """
    Retrieve prediction scores from a saved analysis.

    Supports prediction_probabilities and all_predictions.
    """

    if not isinstance(analysis, dict):
        return []

    probabilities = analysis.get(
        "prediction_probabilities"
    )

    if not isinstance(probabilities, list) or not probabilities:

        probabilities = analysis.get(
            "all_predictions",
            []
        )

    if not isinstance(probabilities, list):
        return []

    return [
        item for item in probabilities
        if isinstance(item, dict)
    ]


def get_probability_value(item):
    """Read a valid prediction score."""

    if not isinstance(item, dict):
        return None

    for key in ("confidence", "probability", "score"):

        value = item.get(key)

        if value is not None:

            score = safe_confidence(value)

            if score is not None:
                return score

    return None


def resolve_project_path(path):
    """Resolve an existing project or absolute file path."""

    if not path:
        return None

    try:

        path = Path(
            str(path).replace("\\", "/")
        )

        if not path.is_absolute():
            path = PROJECT_ROOT / path

        path = path.resolve()

        if path.is_file():
            return path

    except (OSError, ValueError, TypeError):
        pass

    return None


def fetch_patient_history(patient_id):
    """Fetch patient analysis history from FastAPI."""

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

    if response.status_code == 404:
        return None

    response.raise_for_status()

    try:
        data = response.json()

    except ValueError:
        raise ValueError(
            "Backend returned an invalid JSON response."
        )

    if not isinstance(data, dict):
        raise ValueError(
            "Unexpected backend response format."
        )

    return data


def find_original_image(image_path):
    """Find the original uploaded image for an analysis."""

    original_image = resolve_project_path(
        image_path
    )

    if original_image:
        return original_image

    if not image_path:
        return None

    try:

        image_name = Path(
            str(image_path).replace("\\", "/")
        ).name

        possible_path = (
            PROJECT_ROOT
            / "data"
            / "uploads"
            / "xai_original"
            / image_name
        )

        if possible_path.is_file():
            return possible_path.resolve()

    except (OSError, ValueError, TypeError):
        pass

    return None


def find_heatmap(analysis):
    """
    Find the Grad-CAM heatmap for the selected analysis.

    First checks stored heatmap paths.
    Then checks the existing data/xai filename convention.
    """

    if not isinstance(analysis, dict):
        return None

    heatmap_path = safe_record_value(
        analysis,
        "heatmap_path",
        "gradcam_path",
        "xai_path",
        "explanation_image_path"
    )

    final_heatmap = resolve_project_path(
        heatmap_path
    )

    if final_heatmap:
        return final_heatmap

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

        xai_directory = (
            PROJECT_ROOT
            / "data"
            / "xai"
        )

        possible_paths = [
            xai_directory / f"{image_name}_heatmap.jpg",
            xai_directory / f"{image_name}_heatmap.jpeg",
            xai_directory / f"{image_name}_heatmap.png"
        ]

        for possible_path in possible_paths:

            if possible_path.is_file():
                return possible_path.resolve()

    except (OSError, ValueError, TypeError):
        pass

    return None


def get_analysis_label(item, index):
    """Create a readable analysis selection label."""

    analysis_id = safe_text(
        safe_record_value(
            item,
            "analysis_id",
            "id"
        ),
        str(index + 1)
    )

    prediction = safe_text(
        safe_record_value(
            item,
            "predicted_disease",
            "prediction",
            "disease"
        ),
        "Unknown"
    )

    created_at = safe_text(
        item.get("created_at"),
        "Date unavailable"
    )

    return (
        f"Analysis #{analysis_id} | "
        f"{prediction} | {created_at}"
    )


def safe_filename_part(value):
    """Remove unsafe characters from a filename component."""

    value = safe_text(value, "Unknown")

    return re.sub(
        r"[^A-Za-z0-9_-]",
        "_",
        value
    )[:80]


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "📄 Medical Analysis Reports",
    "Generate and download professional PDF reports "
    "for current or previously saved SkinAI analyses."
)


# ============================================================
# 1. LOAD PATIENT HISTORY
# ============================================================

st.markdown("### 1. Select Patient")

last_patient_id = st.session_state.get(
    "last_patient_id"
)

try:

    default_patient_id = (
        int(last_patient_id)
        if last_patient_id is not None
        else 10
    )

    if default_patient_id < 1:
        default_patient_id = 10

except (ValueError, TypeError):
    default_patient_id = 10


with st.form("report_patient_form"):

    patient_id = st.number_input(
        "Patient ID",
        min_value=1,
        value=default_patient_id,
        step=1
    )

    load_button = st.form_submit_button(
        "🔍 Load Patient Analyses",
        use_container_width=True,
        type="primary"
    )


if load_button:

    st.session_state.report_history = None
    st.session_state.report_patient_id = None

    try:

        with st.spinner("Loading patient records..."):

            data = fetch_patient_history(
                patient_id
            )

        if data is None:

            st.error(
                "Patient not found. Please check the Patient ID."
            )

        else:

            history = data.get("history", [])

            if not isinstance(history, list):
                raise ValueError(
                    "Patient history has an invalid format."
                )

            data["history"] = [
                item for item in history
                if isinstance(item, dict)
            ]

            st.session_state.report_history = data

            st.session_state.report_patient_id = int(
                patient_id
            )

            st.session_state.last_patient_id = int(
                patient_id
            )

            # Reset selection when changing patients.
            st.session_state.pop(
                "report_analysis_selection",
                None
            )

            st.success(
                "Patient records loaded successfully."
            )

    except requests.exceptions.ConnectionError:

        st.error(
            "Backend is offline. Start FastAPI on port 8001."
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
            f"Invalid response: {error}"
        )

    except Exception as error:

        st.error(
            f"Unexpected error: {error}"
        )


# ============================================================
# 2. GET AVAILABLE ANALYSES
# ============================================================

history_data = st.session_state.report_history

last_analysis = st.session_state.get(
    "last_analysis"
)

active_patient_id = st.session_state.report_patient_id

if isinstance(history_data, dict):

    history = history_data.get(
        "history",
        []
    )

    if not isinstance(history, list):
        history = []

    history = [
        item for item in history
        if isinstance(item, dict)
    ]

else:

    history = []


# ============================================================
# 3. ANALYSIS SELECTION
# ============================================================

selected_analysis = None

if history:

    st.divider()

    st.markdown("### 2. Select Analysis")

    analysis_options = {}

    for index, item in enumerate(history):

        label = get_analysis_label(
            item,
            index
        )

        if label in analysis_options:
            label = f"{label} | Record {index + 1}"

        analysis_options[label] = item

    labels = list(
        analysis_options.keys()
    )

    default_index = 0

    # Select the current session analysis only if it
    # belongs to the loaded patient.
    if (
        isinstance(last_analysis, dict)
        and active_patient_id is not None
        and last_patient_id is not None
        and str(active_patient_id) == str(last_patient_id)
    ):

        current_id = safe_record_value(
            last_analysis,
            "analysis_id",
            "id"
        )

        if current_id is not None:

            for index, label in enumerate(labels):

                saved_id = safe_record_value(
                    analysis_options[label],
                    "analysis_id",
                    "id"
                )

                if (
                    saved_id is not None
                    and str(saved_id) == str(current_id)
                ):

                    default_index = index
                    break

    selected_label = st.selectbox(
        "Choose an analysis for the PDF report",
        labels,
        index=default_index,
        key=f"report_analysis_selection_{active_patient_id}"
    )

    selected_analysis = analysis_options[
        selected_label
    ]

elif active_patient_id is not None:

    st.info(
        "No analysis records are available for this patient."
    )

else:

    st.info(
        "Enter a Patient ID above and load patient analyses "
        "to generate a medical report."
    )


# ============================================================
# 4. PATIENT AND ANALYSIS INFORMATION
# ============================================================

if selected_analysis and isinstance(history_data, dict):

    st.divider()

    st.markdown("### 3. Report Information")

    # --------------------------------------------------------
    # PATIENT INFORMATION
    # --------------------------------------------------------

    patient_name = safe_text(
        safe_record_value(
            selected_analysis,
            "patient_name",
            default=history_data.get("patient_name")
        )
    )

    patient_age = safe_text(
        safe_record_value(
            selected_analysis,
            "age",
            default=history_data.get("age")
        )
    )

    patient_gender = safe_text(
        safe_record_value(
            selected_analysis,
            "gender",
            default=history_data.get("gender")
        )
    )

    analysis_id = safe_text(
        safe_record_value(
            selected_analysis,
            "analysis_id",
            "id"
        )
    )

    prediction = safe_text(
        safe_record_value(
            selected_analysis,
            "predicted_disease",
            "prediction",
            "disease"
        ),
        "Unknown"
    )

    confidence = safe_confidence(
        selected_analysis.get("confidence")
    )

    model_version = safe_text(
        selected_analysis.get("model_version")
    )

    created_at = safe_text(
        selected_analysis.get("created_at")
    )

    # --------------------------------------------------------
    # MATCH CURRENT SESSION DATA TO SELECTED ANALYSIS
    # --------------------------------------------------------

    current_analysis_matches = (
        isinstance(last_analysis, dict)
        and active_patient_id is not None
        and last_patient_id is not None
        and str(active_patient_id) == str(last_patient_id)
        and safe_record_value(
            last_analysis,
            "analysis_id",
            "id"
        ) is not None
        and safe_record_value(
            selected_analysis,
            "analysis_id",
            "id"
        ) is not None
        and str(
            safe_record_value(
                last_analysis,
                "analysis_id",
                "id"
            )
        ) == str(
            safe_record_value(
                selected_analysis,
                "analysis_id",
                "id"
            )
        )
    )

    # --------------------------------------------------------
    # PREDICTION SCORES
    # --------------------------------------------------------

    all_predictions = get_analysis_probabilities(
        selected_analysis
    )

    if current_analysis_matches:

        session_predictions = get_analysis_probabilities(
            last_analysis
        )

        if not all_predictions and session_predictions:
            all_predictions = session_predictions

        session_confidence = safe_confidence(
            last_analysis.get("confidence")
        )

        if session_confidence is not None:
            confidence = session_confidence

        if prediction == "Unknown":

            prediction = safe_text(
                safe_record_value(
                    last_analysis,
                    "prediction",
                    "predicted_disease"
                ),
                prediction
            )

    # --------------------------------------------------------
    # IMAGE PATHS
    # --------------------------------------------------------

    image_path = safe_record_value(
        selected_analysis,
        "image_path",
        "original_image_path"
    )

    if not image_path and current_analysis_matches:

        image_path = safe_record_value(
            last_analysis,
            "original_image_path",
            "image_path"
        )

    final_original_image = find_original_image(
        image_path
    )

    final_heatmap = find_heatmap(
        selected_analysis
    )

    # If the database record has no heatmap path, use
    # the current session only for the matching analysis.
    if not final_heatmap and current_analysis_matches:

        final_heatmap = resolve_project_path(
            safe_record_value(
                last_analysis,
                "heatmap_path",
                "gradcam_path",
                "xai_path"
            )
        )

    # ========================================================
    # 5. PATIENT DETAILS
    # ========================================================

    st.markdown("#### 👤 Patient Information")

    p1, p2, p3 = st.columns(3)

    p1.metric(
        "Patient ID",
        active_patient_id
    )

    p2.metric(
        "Patient Name",
        patient_name
    )

    p3.metric(
        "Age",
        patient_age
    )

    st.write(
        "**Gender:**",
        patient_gender
    )

    # ========================================================
    # 6. ANALYSIS DETAILS
    # ========================================================

    st.markdown("#### 🔬 AI Analysis Information")

    a1, a2, a3, a4 = st.columns(4)

    a1.metric(
        "Analysis ID",
        analysis_id
    )

    a2.metric(
        "Prediction",
        prediction
    )

    a3.metric(
        "Model Confidence",
        (
            f"{confidence:.2f}%"
            if confidence is not None
            else "N/A"
        )
    )

    a4.metric(
        "Model",
        model_version
    )

    st.write(
        "**Analysis Date:**",
        created_at
    )

    # ========================================================
    # 7. PREDICTION SCORE PREVIEW
    # ========================================================

    st.markdown("#### 📊 Prediction Score Breakdown")

    valid_predictions = []

    for item in all_predictions:

        class_name = safe_text(
            safe_record_value(
                item,
                "class",
                "class_name",
                "disease",
                "prediction",
                "label"
            ),
            "Unknown"
        )

        score = get_probability_value(
            item
        )

        if score is None:
            continue

        valid_predictions.append(
            {
                "class": class_name,
                "confidence": score
            }
        )

    valid_predictions.sort(
        key=lambda item: item["confidence"],
        reverse=True
    )

    if valid_predictions:

        for item in valid_predictions:

            score = item["confidence"]

            st.write(
                f"**{item['class']}:** {score:.4f}%"
            )

            st.progress(
                max(
                    0.0,
                    min(1.0, score / 100.0)
                )
            )

    else:

        st.info(
            "Prediction scores are unavailable for this analysis."
        )

    st.caption(
        "These are model output scores, not confirmed disease probabilities."
    )

    # ========================================================
    # 8. IMAGE AVAILABILITY
    # ========================================================

    st.markdown("#### 🖼️ Analysis Images")

    image_col1, image_col2 = st.columns(
        2,
        gap="large"
    )

    with image_col1:

        st.markdown("**Original Uploaded Image**")

        if final_original_image:

            st.image(
                str(final_original_image),
                caption="Original Analyzed Skin Image",
                use_container_width=True
            )

        else:

            st.info(
                "Original image could not be located for this analysis."
            )

    with image_col2:

        st.markdown("**Grad-CAM Explainability Heatmap**")

        if final_heatmap:

            st.image(
                str(final_heatmap),
                caption="Grad-CAM Heatmap",
                use_container_width=True
            )

        else:

            st.info(
                "No saved Grad-CAM heatmap was found for this analysis."
            )

    # ========================================================
    # 9. REPORT PREVIEW
    # ========================================================

    st.divider()

    st.markdown("### 4. PDF Report Preview")

    st.write(
        "Your SkinAI educational report will include:"
    )

    preview_sections = [
        "Patient details",
        "Analysis ID and analysis date",
        "Predicted skin condition",
        "AI model confidence score, when available",
        "Model version",
        "Prediction score breakdown, when available"
    ]

    if final_original_image:
        preview_sections.append(
            "Original uploaded skin image"
        )

    if final_heatmap:
        preview_sections.append(
            "Grad-CAM explainability heatmap"
        )

    preview_sections.extend([
        "Medical recommendations and condition-specific guidance",
        "Treatment and prevention information",
        "Educational medicine guidance (not a prescription)",
        "Medical reference information, when available",
        "Medical disclaimer"
    ])

    for section in preview_sections:

        st.write(
            f"✓ {section}"
        )

    st.caption(
        "Medical recommendations are educational guidance based "
        "on the predicted category. AI predictions are not confirmed "
        "diagnoses, and medicine information is not a prescription."
    )

    # ========================================================
    # 10. GENERATE PDF
    # ========================================================

    st.divider()

    st.markdown("### 5. Generate Medical Report")

    if st.button(
        "📄 Generate Medical Report",
        type="primary",
        use_container_width=True,
        key="generate_medical_report_button"
    ):

        try:

            report_directory = (
                PROJECT_ROOT
                / "data"
                / "reports"
            )

            report_directory.mkdir(
                parents=True,
                exist_ok=True
            )

            safe_patient_id = safe_filename_part(
                active_patient_id
            )

            safe_analysis_id = safe_filename_part(
                analysis_id
            )

            report_filename = (
                f"SkinAI_Report_Patient_{safe_patient_id}_"
                f"Analysis_{safe_analysis_id}.pdf"
            )

            report_path = (
                report_directory
                / report_filename
            )

            with st.spinner(
                "Generating PDF report..."
            ):

                generated_path = generate_medical_report(
                    output_path=report_path,
                    patient_id=active_patient_id,
                    patient_name=patient_name,
                    patient_age=patient_age,
                    patient_gender=patient_gender,
                    prediction=prediction,

                    # Keep missing confidence as None.
                    # Do not incorrectly convert it to 0.0.
                    confidence=confidence,

                    all_predictions=all_predictions,
                    heatmap_path=final_heatmap,
                    original_image_path=final_original_image,
                    model_version=model_version,
                    analysis_id=analysis_id,
                    analysis_date=created_at
                )

            if generated_path is None:
                generated_path = report_path

            generated_file = Path(
                generated_path
            )

            if not generated_file.is_absolute():

                generated_file = (
                    PROJECT_ROOT / generated_file
                )

            generated_file = generated_file.resolve()

            if not generated_file.is_file():

                st.error(
                    "The report generator did not create "
                    "the expected PDF file."
                )

            elif generated_file.stat().st_size == 0:

                st.error(
                    "The generated PDF file is empty. "
                    "Please check the report generator."
                )

            else:

                with open(
                    generated_file,
                    "rb"
                ) as pdf_file:

                    pdf_bytes = pdf_file.read()

                if not pdf_bytes.startswith(b"%PDF-"):

                    st.error(
                        "The generated file does not appear "
                        "to be a valid PDF document."
                    )

                else:

                    st.success(
                        "Medical report generated successfully!"
                    )

                    st.download_button(
                        label="⬇️ Download PDF Report",
                        data=pdf_bytes,
                        file_name=generated_file.name,
                        mime="application/pdf",
                        use_container_width=True,
                        key="download_medical_report_button"
                    )

                    st.caption(
                        f"Saved location: {generated_file}"
                    )

        except PermissionError:

            st.error(
                "Permission denied while saving the PDF. "
                "Close the report if it is open in another program "
                "and try again."
            )

        except Exception as error:

            st.error(
                f"Unable to generate report: {error}"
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
