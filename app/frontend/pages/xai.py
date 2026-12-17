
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

    """
    Resolve an image path safely.

    Supports absolute paths and paths relative to
    the SkinAI project directory.
    """

    if not path:
        return None

    try:

        file_path = Path(
            str(path).replace("\\", "/")
        )

        if not file_path.is_absolute():

            file_path = PROJECT_ROOT / file_path

        file_path = file_path.resolve()

        if file_path.is_file():

            return file_path

    except (OSError, ValueError, TypeError):

        pass

    return None


def safe_confidence(value):

    """
    Convert confidence to a safe numeric value.

    SkinAI backend confidence values are displayed
    as percentages.
    """

    try:

        number = float(value)

        if not (number >= 0 and number < float("inf")):

            return 0.0

        return max(
            0.0,
            min(100.0, number)
        )

    except (ValueError, TypeError):

        return 0.0


def prepare_comparison_image(
    image_path,
    size=(500, 400)
):

    """
    Fit an image inside a fixed-size canvas.

    Both original image and heatmap receive identical
    canvas dimensions without stretching the image.
    """

    with Image.open(image_path) as source:

        image = source.convert("RGB")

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

    canvas.paste(
        image,
        (x, y)
    )

    return canvas


def get_prediction_probability(item):

    """
    Read a prediction probability from the backend.

    IMPORTANT:
    SkinAI's stored prediction values are already
    percentages. Do not multiply values below 1 by 100.

    Example:
        99.60  -> 99.60%
        0.2812 -> 0.2812%
        0.0666 -> 0.0666%
    """

    probability = (
        item.get("probability")
        if item.get("probability") is not None
        else item.get("confidence")
    )

    try:

        probability = float(probability)

        if not (
            probability >= 0
            and probability < float("inf")
        ):

            return None

        return max(
            0.0,
            min(100.0, probability)
        )

    except (ValueError, TypeError):

        return None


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

prediction = result.get(
    "prediction",
    "N/A"
)

confidence = safe_confidence(
    result.get("confidence", 0)
)

model = result.get(
    "model",
    "ViT-B/16"
)

analysis_id = result.get(
    "analysis_id",
    "N/A"
)


# ============================================================
# ORIGINAL IMAGE PATH
# ============================================================

original_image_path = (
    result.get("original_image_path")
    or result.get("image_path")
    or result.get("uploaded_image_path")
)

original_image = resolve_file(
    original_image_path
)


# ============================================================
# HEATMAP PATH
# ============================================================

heatmap_path = result.get(
    "heatmap_path"
)

heatmap_file = resolve_file(
    heatmap_path
)


# ------------------------------------------------------------
# FALLBACK HEATMAP SEARCH
# ------------------------------------------------------------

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

    except (OSError, ValueError, TypeError):

        pass


# ============================================================
# 1. ANALYSIS INFORMATION
# ============================================================

st.markdown("### 1. Analysis Information")

col1, col2, col3, col4 = st.columns(
    4,
    gap="medium"
)

col1.metric(
    "Patient ID",
    str(patient_id) if patient_id else "N/A"
)

col2.metric(
    "Analysis ID",
    str(analysis_id)
)

col3.metric(
    "AI Prediction",
    str(prediction)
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

    st.markdown(
        f"**Model:** {model}"
    )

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

# Two equal-width columns.
# The normal Streamlit column gap separates the images.

image_col, heatmap_col = st.columns(
    [1, 1],
    gap="large"
)


# ============================================================
# ORIGINAL IMAGE
# ============================================================

with image_col:

    st.markdown(
        "#### 🖼️ Original Skin Image"
    )

    if original_image:

        try:

            original_display = prepare_comparison_image(
                original_image,
                size=(500, 400)
            )

            st.image(
                original_display,
                caption="Original analyzed image",
                width="stretch"
            )

        except Exception as error:

            st.error(
                f"Could not display original image: {error}"
            )

    else:

        st.warning(
            "The original image could not be located. "
            "Please perform a new image analysis."
        )

        if original_image_path:

            st.caption(
                f"Stored image path: {original_image_path}"
            )


# ============================================================
# GRAD-CAM HEATMAP
# ============================================================

with heatmap_col:

    st.markdown(
        "#### 🧠 Grad-CAM Heatmap"
    )

    if heatmap_file:

        try:

            heatmap_display = prepare_comparison_image(
                heatmap_file,
                size=(500, 400)
            )

            st.image(
                heatmap_display,
                caption="Grad-CAM explanation",
                width="stretch"
            )

            st.success(
                "Grad-CAM heatmap loaded successfully."
            )

        except Exception as error:

            st.error(
                f"Could not display heatmap: {error}"
            )

    else:

        st.warning(
            "No saved Grad-CAM heatmap was found."
        )

        if heatmap_path:

            st.caption(
                f"Backend heatmap path: {heatmap_path}"
            )

        st.info(
            "A new analysis may be required if the heatmap "
            "was not generated or saved successfully."
        )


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

        probability = get_prediction_probability(
            item
        )

        if probability is None:

            continue

        scores.append(
            {
                "name": str(class_name),
                "score": probability
            }
        )


    if scores:

        # Sort from highest to lowest probability.

        scores.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        for item in scores:

            st.markdown(
                f"**{item['name']} — {item['score']:.4f}%**"
            )

            st.progress(
                item["score"] / 100
            )

    else:

        st.info(
            "No valid prediction probabilities are available."
        )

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

    st.markdown(
        f"**Predicted category:** {prediction}"
    )

    st.markdown(
        f"**Model confidence:** {confidence:.2f}%"
    )

    st.markdown(
        f"**Model:** {model}"
    )

    st.write(
        "The prediction is generated by the trained AI model. "
        "Grad-CAM provides a visual explanation of image regions "
        "contributing to the model output."
    )

    st.caption(
        "Model confidence represents the model's output score. "
        "It does not establish diagnostic certainty."
    )


# ============================================================
# MEDICAL DISCLAIMER AND FOOTER
# ============================================================

medical_disclaimer()

footer()
