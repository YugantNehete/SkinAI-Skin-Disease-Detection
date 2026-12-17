
from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape
from urllib.parse import urlparse
import math
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    HRFlowable,
    KeepTogether
)

# Reuse the existing SkinAI medical knowledge database.
from app.chatbot.treatment_knowledge import (
    CONDITION_GUIDANCE,
    get_medicine_guidance,
    MEDICAL_SOURCES
)


# ============================================================
# SKINAI REPORT DESIGN
# ============================================================

PRIMARY = colors.HexColor("#24558A")
DARK = colors.HexColor("#172B43")
LIGHT_BLUE = colors.HexColor("#EAF2F9")
LIGHT_GREY = colors.HexColor("#F3F5F7")
BORDER = colors.HexColor("#D5DDE5")
TEXT = colors.HexColor("#263445")
MUTED = colors.HexColor("#68788A")

WARNING_BG = colors.HexColor("#FFF5E5")
WARNING_BORDER = colors.HexColor("#D99B38")

DANGER_BG = colors.HexColor("#FDECEC")
DANGER_BORDER = colors.HexColor("#C94444")


# ============================================================
# MEDICAL CATEGORY SAFETY
# ============================================================

MALIGNANT_CATEGORIES = [
    "Malignant adnexal epithelial proliferations - Follicular",
    "Malignant epidermal proliferations",
    "Malignant melanocytic proliferations (Melanoma)"
]


# ============================================================
# SAFE TEXT AND NUMBER HELPERS
# ============================================================

def safe_text(value, default="N/A"):
    """Escape dynamic text before inserting it into a ReportLab Paragraph."""

    if value is None:
        value = default

    value = str(value).strip()

    if not value:
        value = default

    return escape(value)


def clean_medical_text(value):
    """Remove basic Markdown formatting from medical knowledge text."""

    if value is None:
        return ""

    value = str(value)

    value = re.sub(
        r"^#{1,6}\s*",
        "",
        value,
        flags=re.MULTILINE
    )

    value = value.replace("**", "")
    value = value.replace("__", "")
    value = value.replace("*", "")

    return value.strip()


def safe_number(value, minimum=None, maximum=None):
    """Convert a value to a finite number within optional limits."""

    try:
        if isinstance(value, bool):
            return None

        number = float(value)

        if not math.isfinite(number):
            return None

        if minimum is not None and number < minimum:
            return None

        if maximum is not None and number > maximum:
            return None

        return number

    except (TypeError, ValueError, OverflowError):
        return None


def safe_image_path(image_path):
    """Return a valid image path or None."""

    if not image_path:
        return None

    try:
        path = Path(image_path)

        if path.is_file():
            return path

    except (TypeError, ValueError, OSError):
        pass

    return None


def is_valid_https_url(url):
    """Allow only valid HTTPS medical reference URLs."""

    if not isinstance(url, str):
        return False

    url = url.strip()

    if not url or any(char in url for char in ("\n", "\r", "\t")):
        return False

    try:
        parsed = urlparse(url)

        return (
            parsed.scheme.lower() == "https"
            and bool(parsed.netloc)
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
        )

    except Exception:
        return False


# ============================================================
# IMAGE HANDLING
# ============================================================

def add_report_image(
    story,
    image_path,
    heading,
    description=None
):
    """
    Add an image to the PDF without stopping report generation
    when an image is unavailable.
    """

    image_file = safe_image_path(image_path)

    if image_file is None:
        return False

    try:
        report_image = Image(str(image_file))

        report_image._restrictSize(
            64 * mm,
            64 * mm
        )

        content = [
            Paragraph(
                safe_text(heading),
                ParagraphStyle(
                    "ImageHeading",
                    fontName="Helvetica-Bold",
                    fontSize=10,
                    textColor=PRIMARY,
                    spaceAfter=5
                )
            ),
            report_image
        ]

        if description:
            content.append(
                Paragraph(
                    safe_text(description),
                    ParagraphStyle(
                        "ImageDescription",
                        fontSize=8,
                        leading=11,
                        textColor=MUTED,
                        spaceBefore=4
                    )
                )
            )

        story.append(KeepTogether(content))
        story.append(Spacer(1, 5 * mm))

        return True

    except Exception:
        story.append(
            Paragraph(
                f"{safe_text(heading)} could not be embedded.",
                ParagraphStyle(
                    "ImageError",
                    fontSize=9,
                    textColor=MUTED
                )
            )
        )

        return False


# ============================================================
# TABLE HELPER
# ============================================================

def create_information_table(rows):

    table = Table(
        rows,
        colWidths=[
            55 * mm,
            105 * mm
        ],
        repeatRows=0
    )

    table.setStyle(
        TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),

            ("BACKGROUND", (0, 0), (0, -1), LIGHT_BLUE),

            ("TEXTCOLOR", (0, 0), (0, -1), DARK),
            ("TEXTCOLOR", (1, 0), (1, -1), TEXT),

            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (1, 0), (1, -1), "Helvetica"),

            ("FONTSIZE", (0, 0), (-1, -1), 9),

            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),

            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
        ])
    )

    return table


# ============================================================
# PROBABILITY NORMALIZATION
# ============================================================

def get_prediction_rows(all_predictions):
    """
    Convert prediction scores into PDF table rows.

    Supports list and dictionary formats.

    Backend values are treated as percentages. They are not
    multiplied by 100 again.
    """

    styles = getSampleStyleSheet()

    rows = [
        [
            Paragraph(
                "<b>Prediction Category</b>",
                styles["Normal"]
            ),
            Paragraph(
                "<b>Model Score</b>",
                styles["Normal"]
            )
        ]
    ]

    prediction_items = []

    if isinstance(all_predictions, list):

        for item in all_predictions:

            if not isinstance(item, dict):
                continue

            disease = (
                item.get("disease")
                or item.get("prediction")
                or item.get("class")
                or item.get("class_name")
                or "Unknown"
            )

            probability = item.get("probability")

            if probability is None:
                probability = item.get("confidence")

            if probability is None:
                probability = item.get("score")

            prediction_items.append(
                (disease, probability)
            )

    elif isinstance(all_predictions, dict):

        prediction_items = list(
            all_predictions.items()
        )

    valid_predictions = []

    for disease, probability in prediction_items:

        probability = safe_number(
            probability,
            minimum=0,
            maximum=100
        )

        if probability is None:
            continue

        valid_predictions.append(
            (str(disease), probability)
        )

    # Highest model score first.
    valid_predictions.sort(
        key=lambda item: item[1],
        reverse=True
    )

    for disease, probability in valid_predictions:

        rows.append([
            Paragraph(
                safe_text(disease),
                styles["Normal"]
            ),
            f"{probability:.4f}%"
        ])

    return rows


# ============================================================
# MEDICAL RECOMMENDATIONS
# ============================================================

def add_medical_recommendations(
    story,
    prediction,
    styles
):
    """
    Add condition-specific educational information.

    This section does not prescribe medication or dosage.
    """

    prediction = str(prediction or "").strip()

    story.append(
        Paragraph(
            "5. Medical Recommendations and Guidance",
            styles["heading"]
        )
    )

    # --------------------------------------------------------
    # CONDITION INFORMATION
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Condition-Specific Treatment Information",
            styles["subheading"]
        )
    )

    condition_data = None

    if isinstance(CONDITION_GUIDANCE, dict):
        condition_data = CONDITION_GUIDANCE.get(prediction)

    if isinstance(condition_data, dict):

        treatment_text = clean_medical_text(
            condition_data.get("treatment", "")
        )

    else:
        treatment_text = ""

    if treatment_text:

        story.append(
            Paragraph(
                safe_text(treatment_text),
                styles["normal"]
            )
        )

    else:

        story.append(
            Paragraph(
                "Specific treatment information is not available "
                "for this prediction category. A qualified "
                "dermatologist should assess the lesion and "
                "determine appropriate care.",
                styles["normal"]
            )
        )

    story.append(Spacer(1, 3 * mm))

    # --------------------------------------------------------
    # PREVENTION
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Prevention and Skin Care",
            styles["subheading"]
        )
    )

    if isinstance(condition_data, dict):

        prevention_text = clean_medical_text(
            condition_data.get("prevention", "")
        )

    else:
        prevention_text = ""

    if prevention_text:

        story.append(
            Paragraph(
                safe_text(prevention_text),
                styles["normal"]
            )
        )

    else:

        story.append(
            Paragraph(
                "Maintain general skin protection and seek "
                "professional advice for new, changing, painful "
                "or persistent skin lesions.",
                styles["normal"]
            )
        )

    story.append(Spacer(1, 3 * mm))

    # --------------------------------------------------------
    # MEDICINE INFORMATION
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Medicine Information",
            styles["subheading"]
        )
    )

    try:

        medicine_text = get_medicine_guidance(
            prediction
        )

        medicine_text = clean_medical_text(
            medicine_text
        )

        medicine_text = re.sub(
            r"^Medicine information\s*",
            "",
            medicine_text,
            count=1,
            flags=re.IGNORECASE
        ).strip()

    except Exception:

        medicine_text = ""

    if medicine_text:

        story.append(
            Paragraph(
                safe_text(medicine_text),
                styles["normal"]
            )
        )

    else:

        story.append(
            Paragraph(
                "Specific medicine information is not available "
                "for this prediction category. Medication decisions "
                "must be made by a qualified healthcare professional.",
                styles["normal"]
            )
        )

    story.append(Spacer(1, 3 * mm))

    medicine_safety_note = (
        "<b>Medicine safety:</b> This section provides educational "
        "information only. It is not a prescription or a "
        "recommendation to start, stop or change medication. "
        "A healthcare professional should assess the patient "
        "before medication is used."
    )

    medicine_safety_table = Table(
        [[
            Paragraph(
                medicine_safety_note,
                styles["warning"]
            )
        ]],
        colWidths=[160 * mm]
    )

    medicine_safety_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), WARNING_BG),
            ("BOX", (0, 0), (-1, -1), 0.6, WARNING_BORDER),

            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),

            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
        ])
    )

    story.append(medicine_safety_table)
    story.append(Spacer(1, 4 * mm))

    # --------------------------------------------------------
    # MALIGNANT CATEGORY WARNING
    # --------------------------------------------------------

    is_malignant = prediction in MALIGNANT_CATEGORIES

    if is_malignant:

        warning = (
            "<b>IMPORTANT - PROMPT SPECIALIST ASSESSMENT</b><br/><br/>"
            "This AI result belongs to a malignant prediction category. "
            "It does not confirm cancer, but it requires prompt "
            "assessment by a qualified dermatologist or appropriate "
            "specialist. Do not delay professional evaluation or "
            "attempt self-treatment based on this report."
        )

        warning_table = Table(
            [[
                Paragraph(
                    warning,
                    styles["warning"]
                )
            ]],
            colWidths=[160 * mm]
        )

        warning_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), DANGER_BG),
                ("BOX", (0, 0), (-1, -1), 0.8, DANGER_BORDER),
                ("LINEBEFORE", (0, 0), (0, -1), 4, DANGER_BORDER),

                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),

                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10)
            ])
        )

        story.append(warning_table)

    else:

        safety_note = (
            "<b>Medical safety:</b> The AI category alone cannot "
            "confirm that a lesion is benign. A dermatologist "
            "should assess the lesion before treatment decisions."
        )

        note_table = Table(
            [[
                Paragraph(
                    safety_note,
                    styles["warning"]
                )
            ]],
            colWidths=[160 * mm]
        )

        note_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), WARNING_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, WARNING_BORDER),

                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),

                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
            ])
        )

        story.append(note_table)

    story.append(Spacer(1, 5 * mm))

    # --------------------------------------------------------
    # MEDICAL REFERENCES
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Medical References",
            styles["subheading"]
        )
    )

    story.append(
        Paragraph(
            "The following organizations provide general medical "
            "information and educational resources. These references "
            "are not a substitute for individual medical advice.",
            styles["small"]
        )
    )

    story.append(Spacer(1, 2 * mm))

    sources = MEDICAL_SOURCES

    if isinstance(sources, dict):
        sources = list(sources.values())

    if not isinstance(sources, (list, tuple)):
        sources = []

    for source in sources:

        if not isinstance(source, dict):
            continue

        source_name = safe_text(
            source.get("name", "Medical reference")
        )

        raw_url = source.get("url", "")

        if not is_valid_https_url(raw_url):
            continue

        safe_url = escape(
            raw_url.strip(),
            {'"': "&quot;", "'": "&#x27;"}
        )

        reference_text = (
            f'<link href="{safe_url}" color="#24558A">'
            f"<u>{source_name}</u></link>"
        )

        story.append(
            Paragraph(
                f"&#8226; {reference_text}",
                styles["reference"]
            )
        )


# ============================================================
# PAGE HEADER AND FOOTER
# ============================================================

def draw_page(canvas, document):

    canvas.saveState()

    width, height = A4

    # Header line.
    canvas.setStrokeColor(PRIMARY)
    canvas.setLineWidth(2)

    canvas.line(
        18 * mm,
        height - 12 * mm,
        width - 18 * mm,
        height - 12 * mm
    )

    # Footer separator.
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)

    canvas.line(
        18 * mm,
        13 * mm,
        width - 18 * mm,
        13 * mm
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)

    canvas.drawString(
        18 * mm,
        8 * mm,
        "SkinAI | AI-Based Skin Image Analysis"
    )

    canvas.drawRightString(
        width - 18 * mm,
        8 * mm,
        f"Page {document.page}"
    )

    canvas.restoreState()


# ============================================================
# MAIN REPORT GENERATOR
# ============================================================

def generate_medical_report(
    output_path,
    patient_id,
    patient_name,
    patient_age,
    patient_gender,
    prediction,
    confidence,
    all_predictions=None,
    heatmap_path=None,
    original_image_path=None,
    model_version="ViT-B/16",
    analysis_id=None,
    analysis_date=None
):
    """
    Generate a professional SkinAI educational PDF report.

    Includes:
    - Patient and analysis information
    - Original uploaded image
    - Grad-CAM heatmap
    - Prediction model scores
    - Condition-specific educational guidance
    - Prevention and medicine information
    - Medical references
    - Clinical review section
    - Medical disclaimer

    This report is not a confirmed medical diagnosis.
    """

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # CONFIDENCE VALIDATION
    # --------------------------------------------------------

    confidence = safe_number(
        confidence,
        minimum=0,
        maximum=100
    )

    confidence_display = (
        f"{confidence:.2f}%"
        if confidence is not None
        else "Unavailable"
    )

    # --------------------------------------------------------
    # SAFE DISPLAY VALUES
    # --------------------------------------------------------

    prediction_display = (
        str(prediction).strip()
        if prediction is not None and str(prediction).strip()
        else "Unavailable"
    )

    model_display = (
        str(model_version).strip()
        if model_version is not None and str(model_version).strip()
        else "Unavailable"
    )

    # --------------------------------------------------------
    # STYLES
    # --------------------------------------------------------

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            "SkinAITitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=24,
            textColor=PRIMARY,
            alignment=TA_CENTER,
            spaceAfter=5
        )
    )

    styles.add(
        ParagraphStyle(
            "SkinAISubtitle",
            parent=styles["Normal"],
            fontSize=10,
            textColor=MUTED,
            alignment=TA_CENTER,
            leading=14,
            spaceAfter=5
        )
    )

    styles.add(
        ParagraphStyle(
            "SkinAIHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=PRIMARY,
            spaceBefore=10,
            spaceAfter=8,
            keepWithNext=True
        )
    )

    styles.add(
        ParagraphStyle(
            "SkinAISubheading",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=DARK,
            spaceBefore=5,
            spaceAfter=4,
            keepWithNext=True
        )
    )

    styles.add(
        ParagraphStyle(
            "SkinAINormal",
            parent=styles["Normal"],
            fontSize=9,
            leading=14,
            textColor=TEXT,
            spaceAfter=4
        )
    )

    styles.add(
        ParagraphStyle(
            "SkinAISmall",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
            textColor=MUTED
        )
    )

    styles.add(
        ParagraphStyle(
            "SkinAIWarning",
            parent=styles["Normal"],
            fontSize=8.5,
            leading=13,
            textColor=DARK
        )
    )

    styles.add(
        ParagraphStyle(
            "SkinAIReference",
            parent=styles["Normal"],
            fontSize=8,
            leading=12,
            textColor=PRIMARY,
            leftIndent=5
        )
    )

    styles.add(
        ParagraphStyle(
            "SkinAIClosing",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=PRIMARY,
            alignment=TA_CENTER
        )
    )

    report_styles = {
        "heading": styles["SkinAIHeading"],
        "subheading": styles["SkinAISubheading"],
        "normal": styles["SkinAINormal"],
        "small": styles["SkinAISmall"],
        "warning": styles["SkinAIWarning"],
        "reference": styles["SkinAIReference"]
    }

    # --------------------------------------------------------
    # DOCUMENT
    # --------------------------------------------------------

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="SkinAI Educational Analysis Report",
        author="SkinAI"
    )

    story = []

    # ========================================================
    # REPORT HEADER
    # ========================================================

    story.append(Spacer(1, 3 * mm))

    story.append(
        Paragraph(
            "SkinAI",
            styles["SkinAITitle"]
        )
    )

    story.append(
        Paragraph(
            "AI-BASED SKIN IMAGE ANALYSIS REPORT",
            styles["SkinAISubtitle"]
        )
    )

    story.append(
        Paragraph(
            "AI-Assisted Educational and Informational Report",
            styles["SkinAISmall"]
        )
    )

    story.append(Spacer(1, 4 * mm))

    story.append(
        HRFlowable(
            width="100%",
            thickness=1,
            color=BORDER
        )
    )

    story.append(Spacer(1, 5 * mm))

    generated_date = datetime.now().strftime(
        "%d-%m-%Y %H:%M:%S"
    )

    story.append(
        Paragraph(
            f"<b>Report Generated:</b> {safe_text(generated_date)}",
            styles["SkinAISmall"]
        )
    )

    # ========================================================
    # 1. PATIENT INFORMATION
    # ========================================================

    story.append(
        Paragraph(
            "1. Patient Information",
            styles["SkinAIHeading"]
        )
    )

    patient_rows = [
        ["Patient ID", safe_text(patient_id)],
        ["Patient Name", safe_text(patient_name)],
        ["Age", safe_text(patient_age)],
        ["Gender", safe_text(patient_gender)]
    ]

    if analysis_id is not None:

        patient_rows.append(
            ["Analysis ID", safe_text(analysis_id)]
        )

    if analysis_date:

        patient_rows.append(
            ["Analysis Date", safe_text(analysis_date)]
        )

    story.append(
        create_information_table(patient_rows)
    )

    story.append(Spacer(1, 5 * mm))

    # ========================================================
    # 2. AI ANALYSIS
    # ========================================================

    story.append(
        Paragraph(
            "2. AI Analysis Result",
            styles["SkinAIHeading"]
        )
    )

    analysis_rows = [
        ["AI Model", safe_text(model_display)],
        ["Predicted Category", safe_text(prediction_display)],
        ["Model Output Score", confidence_display],
        ["Analysis Method", "AI Image Classification"]
    ]

    story.append(
        create_information_table(analysis_rows)
    )

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph(
            "The model output score is a technical model result. "
            "It is not the probability that a patient has a "
            "confirmed disease.",
            styles["SkinAISmall"]
        )
    )

    # ========================================================
    # 3. ORIGINAL IMAGE AND XAI HEATMAP
    # ========================================================

    story.append(
        Paragraph(
            "3. Image Analysis and Explainable AI",
            styles["SkinAIHeading"]
        )
    )

    story.append(
        Paragraph(
            "The following images provide a visual record of the "
            "uploaded skin image and, when available, the Grad-CAM "
            "visual explanation generated by the AI model.",
            styles["SkinAINormal"]
        )
    )

    story.append(Spacer(1, 4 * mm))

    image_cells = []

    image_items = [
        (
            original_image_path,
            "Original Uploaded Image",
            "Image submitted for AI analysis."
        ),
        (
            heatmap_path,
            "Grad-CAM Heatmap",
            "Highlights image regions that influenced the model prediction."
        )
    ]

    for image_path, heading, description in image_items:

        image_content = [
            Paragraph(
                f"<b>{safe_text(heading)}</b>",
                styles["SkinAISmall"]
            )
        ]

        image_file = safe_image_path(image_path)

        if image_file is not None:

            try:

                report_image = Image(
                    str(image_file)
                )

                report_image._restrictSize(
                    64 * mm,
                    60 * mm
                )

                image_content.append(report_image)

                image_content.append(
                    Paragraph(
                        safe_text(description),
                        styles["SkinAISmall"]
                    )
                )

            except Exception:

                image_content.append(
                    Paragraph(
                        "Image could not be embedded.",
                        styles["SkinAISmall"]
                    )
                )

        else:

            image_content.append(
                Paragraph(
                    "Image unavailable.",
                    styles["SkinAISmall"]
                )
            )

        image_cells.append(image_content)

    image_table = Table(
        [image_cells],
        colWidths=[
            80 * mm,
            80 * mm
        ]
    )

    image_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GREY),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),

            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
        ])
    )

    story.append(image_table)
    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph(
            "Grad-CAM is a visual explanation technique. "
            "Highlighted regions do not independently identify "
            "a disease or prove that a particular region is abnormal.",
            styles["SkinAISmall"]
        )
    )

    # ========================================================
    # 4. PREDICTION PROBABILITIES
    # ========================================================

    story.append(
        Paragraph(
            "4. Prediction Score Breakdown",
            styles["SkinAIHeading"]
        )
    )

    story.append(
        Paragraph(
            "The following values represent the model's output "
            "scores for the available prediction categories. "
            "They should not be interpreted as the probability "
            "that a patient has a confirmed disease.",
            styles["SkinAINormal"]
        )
    )

    story.append(Spacer(1, 3 * mm))

    probability_rows = get_prediction_rows(
        all_predictions
    )

    if len(probability_rows) > 1:

        probability_table = Table(
            probability_rows,
            colWidths=[
                110 * mm,
                50 * mm
            ],
            repeatRows=1
        )

        probability_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), DARK),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),

                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),

                ("FONTSIZE", (0, 0), (-1, -1), 8),

                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (1, 1), (1, -1), "CENTER"),

                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),

                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
            ])
        )

        story.append(probability_table)

    else:

        story.append(
            Paragraph(
                "Detailed prediction scores were not "
                "available for this saved analysis.",
                styles["SkinAISmall"]
            )
        )

    story.append(Spacer(1, 5 * mm))

    # ========================================================
    # 5. MEDICAL RECOMMENDATIONS
    # ========================================================

    add_medical_recommendations(
        story,
        prediction_display,
        report_styles
    )

    # ========================================================
    # 6. CLINICAL REVIEW
    # ========================================================

    story.append(
        Paragraph(
            "6. Professional Medical Review",
            styles["SkinAIHeading"]
        )
    )

    story.append(
        Paragraph(
            "The AI-generated result should be reviewed by a "
            "qualified healthcare professional. Clinical history, "
            "physical examination and additional diagnostic tests "
            "may be required before reaching a medical conclusion.",
            styles["SkinAINormal"]
        )
    )

    story.append(Spacer(1, 5 * mm))

    review_rows = [
        [
            "Reviewing Healthcare Professional",
            "____________________________"
        ],
        [
            "Review Date",
            "____________________________"
        ],
        [
            "Clinical Notes",
            "________________________________________"
        ]
    ]

    review_table = Table(
        review_rows,
        colWidths=[
            65 * mm,
            95 * mm
        ],
        rowHeights=[
            12 * mm,
            12 * mm,
            20 * mm
        ]
    )

    review_table.setStyle(
        TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),

            ("BACKGROUND", (0, 0), (0, -1), LIGHT_GREY),

            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),

            ("FONTSIZE", (0, 0), (-1, -1), 8),

            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

            ("LEFTPADDING", (0, 0), (-1, -1), 7)
        ])
    )

    story.append(review_table)
    story.append(Spacer(1, 5 * mm))

    # ========================================================
    # 7. MEDICAL DISCLAIMER
    # ========================================================

    story.append(
        Paragraph(
            "7. Medical Disclaimer",
            styles["SkinAIHeading"]
        )
    )

    disclaimer = (
        "<b>Important:</b> SkinAI is an AI-based educational "
        "and research system. The prediction in this report "
        "is not a confirmed medical diagnosis and should not be "
        "used as a substitute for professional medical advice, "
        "diagnosis or treatment. Do not start, stop or change "
        "medication based solely on this AI-generated result. "
        "A qualified healthcare professional should review "
        "the result before any medical decision is made."
    )

    disclaimer_table = Table(
        [[
            Paragraph(
                disclaimer,
                styles["SkinAIWarning"]
            )
        ]],
        colWidths=[160 * mm]
    )

    disclaimer_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), WARNING_BG),
            ("BOX", (0, 0), (-1, -1), 0.8, WARNING_BORDER),
            ("LINEBEFORE", (0, 0), (0, -1), 4, WARNING_BORDER),

            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),

            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10)
        ])
    )

    story.append(disclaimer_table)
    story.append(Spacer(1, 8 * mm))

    # ========================================================
    # REPORT CLOSING
    # ========================================================

    story.append(
        Paragraph(
            "SkinAI | Vision Transformer + Explainable AI",
            styles["SkinAIClosing"]
        )
    )

    story.append(
        Paragraph(
            "Generated for research and informational purposes.",
            styles["SkinAISmall"]
        )
    )

    # ========================================================
    # BUILD PDF
    # ========================================================

    document.build(
        story,
        onFirstPage=draw_page,
        onLaterPages=draw_page
    )

    return str(output_path)
