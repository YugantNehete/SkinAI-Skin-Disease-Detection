
import streamlit as st
import requests
from pathlib import Path
import sys

# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.reports.report_generator import generate_medical_report

from app.frontend.style import (
    apply_skinai_style,
    sidebar_navigation,
    page_header,
    medical_disclaimer,
    footer
)

BACKEND_URL = "http://127.0.0.1:8001"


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
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def get_analysis_probabilities(analysis):
    """
    Retrieve prediction probabilities from a saved analysis.

    Prefer prediction_probabilities from the database API.
    Fall back to all_predictions for backward compatibility.
    """

    if not isinstance(analysis, dict):
        return []

    probabilities = analysis.get("prediction_probabilities")

    if not isinstance(probabilities, list) or not probabilities:
        probabilities = analysis.get("all_predictions", [])

    if not isinstance(probabilities, list):
        return []

    return probabilities


def resolve_project_path(path):
    """
    Resolve an existing image path relative to the project
    root or use an existing absolute path.
    """

    if not path:
        return None

    try:
        path = Path(str(path).replace("\\", "/"))

        if not path.is_absolute():
            path = PROJECT_ROOT / path

        return path.resolve() if path.is_file() else None

    except (OSError, ValueError, TypeError):
        return None


def fetch_patient_history(patient_id):
    response = requests.get(
        f"{BACKEND_URL}/patients/{int(patient_id)}/history",
        timeout=30
    )

    if response.status_code == 404:
        return None

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Unexpected backend response.")

    return data


def find_original_image(image_path):
    """
    Find the original uploaded image belonging to the
    selected analysis.
    """

    original_image = resolve_project_path(image_path)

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


def find_heatmap(heatmap_path, image_path):
    """
    Find the Grad-CAM heatmap belonging to the selected
    analysis. Never use a heatmap from another analysis.
    """

    final_heatmap = resolve_project_path(heatmap_path)

    if final_heatmap:
        return final_heatmap

    if not image_path:
        return None

    try:
        image_name = Path(
            str(image_path).replace("\\", "/")
        ).stem

        possible_paths = [
            PROJECT_ROOT / "data" / "xai" / f"{image_name}_heatmap.jpg",
            PROJECT_ROOT / "data" / "xai" / f"{image_name}_heatmap.png"
        ]

        for possible_path in possible_paths:
            if possible_path.is_file():
                return possible_path.resolve()

    except (OSError, ValueError, TypeError):
        pass

    return None


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "📄 Medical Analysis Reports",
    "Generate and download professional PDF reports "
    "for current or previously saved SkinAI analyses."
)


# ============================================================
# LOAD PATIENT HISTORY
# ============================================================

st.markdown("### 1. Select Patient")

last_patient_id = st.session_state.get("last_patient_id")

default_patient_id = (
    int(last_patient_id)
    if last_patient_id
    else 10
)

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

    try:
        with st.spinner("Loading patient records..."):

            data = fetch_patient_history(patient_id)

        if data is None:

            st.session_state.report_history = None
            st.session_state.report_patient_id = None

            st.error("Patient not found.")

        else:

            st.session_state.report_history = data
            st.session_state.report_patient_id = int(patient_id)

            st.success("Patient records loaded successfully.")

    except requests.exceptions.ConnectionError:

        st.error(
            "Backend is offline. Start FastAPI on port 8001."
        )

    except requests.exceptions.Timeout:

        st.error("Backend request timed out.")

    except requests.exceptions.RequestException as error:

        st.error(f"Backend error: {error}")

    except (ValueError, TypeError) as error:

        st.error(f"Invalid response: {error}")


# ============================================================
# GET AVAILABLE ANALYSES
# ============================================================

history_data = st.session_state.report_history

last_analysis = st.session_state.get("last_analysis")

active_patient_id = st.session_state.report_patient_id

if history_data:

    history = history_data.get("history", [])

    if not isinstance(history, list):
        history = []

else:

    history = []


# ============================================================
# ANALYSIS SELECTION
# ============================================================

selected_analysis = None

if history:

    st.divider()
    st.markdown("### 2. Select Analysis")

    analysis_options = {}

    for index, item in enumerate(history):

        analysis_id_option = item.get("analysis_id", index)

        prediction_label = item.get(
            "predicted_disease",
            "Unknown"
        )

        date_label = item.get(
            "created_at",
            "Date unavailable"
        )

        label = (
            f"Analysis #{analysis_id_option} | "
            f"{prediction_label} | {date_label}"
        )

        analysis_options[label] = item

    labels = list(analysis_options.keys())

    default_index = 0

    if last_analysis and active_patient_id == last_patient_id:

        current_id = last_analysis.get("analysis_id")

        for index, label in enumerate(labels):

            if str(
                analysis_options[label].get("analysis_id")
            ) == str(current_id):

                default_index = index
                break

    selected_label = st.selectbox(
        "Choose an analysis for the PDF report",
        labels,
        index=default_index
    )

    selected_analysis = analysis_options[selected_label]

elif active_patient_id:

    st.info("No analysis records are available for this patient.")

else:

    st.info(
        "Enter a Patient ID above and load patient analyses "
        "to generate a medical report."
    )


# ============================================================
# PATIENT AND ANALYSIS INFORMATION
# ============================================================

if selected_analysis:

    st.divider()
    st.markdown("### 3. Report Information")

    patient_name = selected_analysis.get(
        "patient_name",
        history_data.get("patient_name", "N/A")
    )

    patient_age = selected_analysis.get("age", "N/A")
    patient_gender = selected_analysis.get("gender", "N/A")

    analysis_id = selected_analysis.get("analysis_id", "N/A")

    prediction = selected_analysis.get(
        "predicted_disease",
        "Unknown"
    )

    confidence = safe_confidence(
        selected_analysis.get("confidence")
    )

    model_version = selected_analysis.get(
        "model_version",
        "N/A"
    )

    created_at = selected_analysis.get(
        "created_at",
        "N/A"
    )

    # --------------------------------------------------------
    # MATCH CURRENT SESSION DATA TO SELECTED ANALYSIS
    # --------------------------------------------------------

    current_analysis_matches = (
        last_analysis is not None
        and str(last_analysis.get("analysis_id")) == str(analysis_id)
        and str(active_patient_id) == str(last_patient_id)
    )

    # Always begin with the selected database record.
    # This prevents scores from another analysis being used.
    all_predictions = get_analysis_probabilities(
        selected_analysis
    )

    heatmap_path = selected_analysis.get("heatmap_path")

    session_image_path = None

    if current_analysis_matches:

        # Use session probabilities only when database
        # probabilities are not available.
        session_predictions = get_analysis_probabilities(
            last_analysis
        )

        if not all_predictions and session_predictions:
            all_predictions = session_predictions

        heatmap_path = (
            last_analysis.get("heatmap_path")
            or heatmap_path
        )

        session_image_path = (
            last_analysis.get("image_path")
            or last_analysis.get("original_image_path")
        )

        if not prediction or prediction == "Unknown":
            prediction = last_analysis.get(
                "prediction",
                prediction
            )

        confidence = safe_confidence(
            last_analysis.get("confidence", confidence)
        )

    # Final validation
    if not isinstance(all_predictions, list):
        all_predictions = []

    # --------------------------------------------------------
    # FIND ORIGINAL IMAGE
    # --------------------------------------------------------

    saved_image_path = selected_analysis.get("image_path")

    final_original_image = find_original_image(
        saved_image_path or session_image_path
    )

    # --------------------------------------------------------
    # FIND GRAD-CAM HEATMAP
    # --------------------------------------------------------

    final_heatmap = find_heatmap(
        heatmap_path,
        saved_image_path or session_image_path
    )

    # --------------------------------------------------------
    # PATIENT INFORMATION
    # --------------------------------------------------------

    st.markdown("#### 👤 Patient Information")

    p1, p2, p3 = st.columns(3)

    p1.metric("Patient ID", active_patient_id)
    p2.metric("Patient Name", patient_name)
    p3.metric("Age", patient_age)

    st.write("**Gender:**", patient_gender)

    # --------------------------------------------------------
    # ANALYSIS INFORMATION
    # --------------------------------------------------------

    st.markdown("#### 🔬 AI Analysis Information")

    a1, a2, a3, a4 = st.columns(4)

    a1.metric("Analysis ID", analysis_id)
    a2.metric("Prediction", prediction)
    a3.metric("Confidence", f"{confidence:.2f}%")
    a4.metric("Model", model_version)

    st.write("**Analysis Date:**", created_at)

    # --------------------------------------------------------
    # PREDICTION PROBABILITY PREVIEW
    # --------------------------------------------------------

    st.markdown("#### 📊 Prediction Probabilities")

    if all_predictions:

        st.success(
            f"{len(all_predictions)} prediction scores loaded "
            "for this analysis."
        )

        for item in all_predictions:

            if not isinstance(item, dict):
                continue

            class_name = item.get("class", "Unknown")

            score = safe_confidence(
                item.get("confidence", 0)
            )

            st.write(
                f"**{class_name}:** {score:.4f}%"
            )

            st.progress(
                max(0.0, min(1.0, score / 100.0))
            )

    else:

        st.info(
            "Prediction probabilities are unavailable for "
            "this older analysis. New analyses will save "
            "all eight class probabilities."
        )

    # --------------------------------------------------------
    # IMAGE AVAILABILITY
    # --------------------------------------------------------

    st.markdown("#### 🖼️ Analysis Images")

    image_col1, image_col2 = st.columns(2)

    with image_col1:

        st.markdown("**Original Uploaded Image**")

        if final_original_image:

            st.success("Original image found.")

            st.image(
                str(final_original_image),
                use_container_width=True
            )

        else:

            st.warning(
                "Original image could not be located for this analysis."
            )

    with image_col2:

        st.markdown("**Grad-CAM Explainability Heatmap**")

        if final_heatmap:

            st.success("Grad-CAM heatmap found.")

            st.image(
                str(final_heatmap),
                use_container_width=True
            )

        else:

            st.info(
                "No saved Grad-CAM heatmap was found for this analysis."
            )

    # --------------------------------------------------------
    # REPORT PREVIEW
    # --------------------------------------------------------

    st.divider()
    st.markdown("### 4. PDF Report Preview")

    st.write("Your SkinAI medical report will include:")

    preview_sections = [
        "Patient details",
        "Analysis ID and analysis date",
        "Predicted skin condition",
        "AI confidence score",
        "Model version",
        "Prediction probabilities, when available",
    ]

    if final_original_image:
        preview_sections.append("Original uploaded skin image")

    if final_heatmap:
        preview_sections.append("Grad-CAM explainability heatmap")

    preview_sections.extend([
        "Medical recommendations and condition-specific guidance",
        "Treatment and prevention information",
        "Educational medicine guidance (not a prescription)",
        "Verified medical reference links",
        "Clinical review information",
        "Medical disclaimer",
    ])

    for section in preview_sections:
        st.write(f"✓ {section}")

    st.caption(
        "Medical recommendations are educational guidance based "
        "on the predicted category. AI predictions are not confirmed "
        "diagnoses, and medicine information is not a prescription."
    )

    st.caption(
        "The original image and heatmap are selected using "
        "the stored image path for the selected analysis."
    )

    # --------------------------------------------------------
    # GENERATE PDF
    # --------------------------------------------------------

    st.divider()
    st.markdown("### 5. Generate Medical Report")

    if st.button(
        "📄 Generate Medical Report",
        type="primary",
        use_container_width=True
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

            report_filename = (
                f"SkinAI_Report_Patient_{active_patient_id}_"
                f"Analysis_{analysis_id}.pdf"
            )

            report_path = (
                report_directory
                / report_filename
            )

            with st.spinner("Generating PDF report..."):

                generated_path = generate_medical_report(
                    output_path=report_path,
                    patient_id=active_patient_id,
                    patient_name=patient_name,
                    patient_age=patient_age,
                    patient_gender=patient_gender,
                    prediction=prediction,
                    confidence=confidence,
                    all_predictions=all_predictions,
                    heatmap_path=final_heatmap,
                    original_image_path=final_original_image,
                    model_version=model_version,
                    analysis_id=analysis_id,
                    analysis_date=created_at
                )

            generated_file = Path(generated_path)

            if not generated_file.is_file():

                st.error(
                    "The report generator did not create "
                    "the expected PDF file."
                )

            else:

                st.success(
                    "Medical report generated successfully!"
                )

                with open(generated_file, "rb") as pdf_file:

                    pdf_bytes = pdf_file.read()

                st.download_button(
                    label="⬇️ Download PDF Report",
                    data=pdf_bytes,
                    file_name=generated_file.name,
                    mime="application/pdf",
                    use_container_width=True
                )

                st.caption(
                    f"Saved location: {generated_file}"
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
