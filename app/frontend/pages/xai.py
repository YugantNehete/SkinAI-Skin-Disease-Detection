
import streamlit as st
import sys

from pathlib import Path
from PIL import Image


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Explainable AI | SkinAI",
    page_icon="🧠",
    layout="wide"
)


# ============================================================
# SHARED DESIGN SYSTEM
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


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def resolve_file(path):

    if not path:
        return None

    try:

        file_path = Path(
            str(path).replace("\\", "/")
        )

        if not file_path.is_absolute():
            file_path = PROJECT_ROOT / file_path

        if file_path.is_file():
            return file_path

    except (OSError, ValueError, TypeError):
        pass

    return None


def safe_confidence(value):

    try:

        number = float(value)

        if not (number >= 0 and number < float("inf")):
            return 0.0

        return number

    except (ValueError, TypeError):
        return 0.0


def prepare_comparison_image(image_path, size=(500, 400)):

    """
    Fit the image inside a fixed-size canvas.
    Both images use identical dimensions without stretching.
    """

    image = Image.open(image_path).convert("RGB")

    image.thumbnail(
        size,
        Image.Resampling.LANCZOS
    )

    canvas = Image.new(
        "RGB",
        size,
        (245, 247, 250)
    )

    x = (size[0] - image.width) // 2
    y = (size[1] - image.height) // 2

    canvas.paste(image, (x, y))

    return canvas


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "🧠 Explainable Artificial Intelligence",
    "Understand and visualize the image regions that contributed "
    "to the SkinAI Vision Transformer prediction."
)


# ============================================================
# GET LATEST ANALYSIS
# ============================================================

result = st.session_state.get("last_analysis")

patient_id = st.session_state.get("last_patient_id")

if not isinstance(result, dict):

    st.info(
        "No current analysis is available. "
        "Please complete an image analysis first."
    )

    st.stop()


# ============================================================
# ANALYSIS INFORMATION
# ============================================================

prediction = result.get("prediction", "N/A")

confidence = safe_confidence(
    result.get("confidence", 0)
)

model = result.get("model", "ViT-B/16")

analysis_id = result.get("analysis_id", "N/A")


# ============================================================
# ORIGINAL IMAGE PATH
# ============================================================

original_image_path = (
    result.get("original_image_path")
    or result.get("image_path")
    or result.get("uploaded_image_path")
)

original_image = resolve_file(original_image_path)


# ============================================================
# HEATMAP PATH
# ============================================================

heatmap_path = result.get("heatmap_path")

heatmap_file = resolve_file(heatmap_path)

if heatmap_file is None and original_image_path:

    try:

        image_name = Path(
            str(original_image_path).replace("\\", "/")
        ).stem

        possible_heatmap = (
            PROJECT_ROOT
            / "data"
            / "xai"
            / f"{image_name}_heatmap.jpg"
        )

        if possible_heatmap.is_file():
            heatmap_file = possible_heatmap

    except (OSError, ValueError):
        pass


# ============================================================
# 1. ANALYSIS INFORMATION
# ============================================================

st.markdown("### 1. Analysis Information")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Patient ID",
    patient_id if patient_id else "N/A"
)

col2.metric(
    "Analysis ID",
    analysis_id
)

col3.metric(
    "AI Prediction",
    prediction
)

col4.metric(
    "Confidence",
    f"{confidence:.2f}%"
)


# ============================================================
# 2. MODEL INFORMATION
# ============================================================

st.markdown("---")
st.markdown("### 2. AI Model Information")

with st.container(border=True):

    st.markdown(f"**Model:** {model}")

    st.write(
        "SkinAI uses a Vision Transformer (ViT-B/16) "
        "for skin image classification."
    )

    st.caption(
        "The model processes the input image and produces "
        "classification scores for the supported categories."
    )


# ============================================================
# 3. ORIGINAL IMAGE AND GRAD-CAM
# ============================================================

st.markdown("---")
st.markdown("### 3. Visual Explanation")

st.write(
    "Compare the original uploaded skin image with the "
    "Grad-CAM visualization generated during analysis."
)

image_col, space_col, heatmap_col = st.columns(
    [1, 0.18, 1],
    gap="large"
)


# ORIGINAL IMAGE

with image_col:

    st.markdown("#### 🖼️ Original Skin Image")

    if original_image:

        try:

            original_display = prepare_comparison_image(
                original_image,
                size=(500, 400)
            )

            st.image(
                original_display,
                caption="Original analyzed image",
                width=500
            )

        except Exception as error:

            st.error(
                f"Could not display original image: {error}"
            )

    else:

        st.warning(
            "The original image path is not available "
            "in the current analysis session."
        )


# EMPTY GAP

with space_col:
    st.write("")


# GRAD-CAM HEATMAP

with heatmap_col:

    st.markdown("#### 🧠 Grad-CAM Heatmap")

    if heatmap_file:

        try:

            heatmap_display = prepare_comparison_image(
                heatmap_file,
                size=(500, 400)
            )

            st.image(
                heatmap_display,
                caption="Grad-CAM explanation",
                width=500
            )

            st.success("Grad-CAM heatmap loaded successfully.")

        except Exception as error:

            st.error(
                f"Could not display heatmap: {error}"
            )

    else:

        st.warning(
            "No saved Grad-CAM heatmap was found."
        )

        if heatmap_path:
            st.caption(f"Backend path: {heatmap_path}")


# ============================================================
# 4. UNDERSTANDING GRAD-CAM
# ============================================================

st.markdown("---")
st.markdown("### 4. How Grad-CAM Works")

with st.container(border=True):

    st.markdown(
        """
        Grad-CAM is an Explainable Artificial Intelligence technique.

        It creates a visual heatmap showing image regions that
        contributed to a selected model prediction.

        **How to understand the visualization:**

        - Brighter or warmer-colored regions generally indicate
          stronger contribution to the selected prediction.
        - Less highlighted regions have a weaker contribution
          in that visualization.
        - The heatmap helps us inspect the model's behavior.

        **Important:** Grad-CAM explains model behavior.
        It does not identify cancer, measure disease severity,
        or prove that a highlighted region is medically important.
        """
    )


# ============================================================
# 5. PREDICTION PROBABILITIES
# ============================================================

st.markdown("---")
st.markdown("### 5. Prediction Probabilities")

all_predictions = result.get(
    "all_predictions",
    []
)

if isinstance(all_predictions, list) and all_predictions:

    scores = []

    for item in all_predictions:

        if not isinstance(item, dict):
            continue

        class_name = (
            item.get("class")
            or item.get("disease")
            or item.get("label")
            or item.get("name")
            or "Unknown"
        )

        probability = (
            item.get("probability")
            if item.get("probability") is not None
            else item.get("confidence")
        )

        try:

            probability = float(probability)

            if not (probability >= 0 and probability < float("inf")):
                continue

            if 0 <= probability <= 1:
                probability *= 100

            probability = max(
                0,
                min(100, probability)
            )

            scores.append({
                "name": str(class_name),
                "score": probability
            })

        except (TypeError, ValueError):
            continue

    if scores:

        for item in scores:

            st.markdown(
                f"**{item['name']} — {item['score']:.2f}%**"
            )

            st.progress(
                item["score"] / 100
            )

    else:

        st.info("No valid prediction probabilities are available.")

else:

    st.info(
        "Prediction probability details are not available "
        "in the current analysis session."
    )


# ============================================================
# 6. ANALYSIS INTERPRETATION
# ============================================================

st.markdown("---")
st.markdown("### 6. Analysis Interpretation")

with st.container(border=True):

    st.markdown(f"**Predicted category:** {prediction}")

    st.markdown(f"**Model confidence:** {confidence:.2f}%")

    st.markdown(f"**Model:** {model}")

    st.write(
        "The prediction is generated by the trained AI model. "
        "Grad-CAM provides a visual explanation of image regions "
        "contributing to the model output."
    )


# ============================================================
# MEDICAL DISCLAIMER AND FOOTER
# ============================================================

medical_disclaimer()
footer()
