
from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape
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
# SAFE TEXT
# ============================================================

def safe_text(value, default="N/A"):

    if value is None or str(value).strip() == "":
        value = default

    return escape(str(value))


def clean_medical_text(value):
    """
    Remove basic Markdown formatting from existing knowledge
    so that it can be displayed safely in ReportLab.
    """

    if not value:
        return ""

    value = str(value)

    value = re.sub(r"^#{1,6}\s*", "", value, flags=re.MULTILINE)

    value = value.replace("**", "")
    value = value.replace("__", "")
    value = value.replace("*", "")

    return value.strip()


# ============================================================
# IMAGE HANDLING
# ============================================================

def add_report_image(story, image_path, heading, description=None):

    if not image_path:
        return False

    try:

        image_file = Path(image_path)

        if not image_file.is_file():
            return False

        image = Image(str(image_file))

        image._restrictSize(75 * mm, 75 * mm)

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
            image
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
        colWidths=[55 * mm, 105 * mm]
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

    styles = getSampleStyleSheet()

    rows = [
        [
            Paragraph("<b>Prediction Category</b>", styles["Normal"]),
            Paragraph("<b>Probability</b>", styles["Normal"])
        ]
    ]

    if isinstance(all_predictions, list):

        for item in all_predictions:

            if not isinstance(item, dict):
                continue

            disease = (
                item.get("disease")
                or item.get("prediction")
                or item.get("class")
                or "Unknown"
            )

            probability = item.get("probability")

            if probability is None:
                probability = item.get("confidence")

            if probability is None:
                probability = item.get("score", 0)

            try:
                probability = float(probability)
            except (TypeError, ValueError):
                continue

            rows.append([
                Paragraph(safe_text(disease), styles["Normal"]),
                f"{probability:.2f}%"
            ])

    elif isinstance(all_predictions, dict):

        for disease, probability in all_predictions.items():

            try:
                probability = float(probability)
            except (TypeError, ValueError):
                continue

            rows.append([
                Paragraph(safe_text(disease), styles["Normal"]),
                f"{probability:.2f}%"
            ])

    return rows


# ============================================================
# MEDICAL RECOMMENDATIONS
# ============================================================

def add_medical_recommendations(story, prediction, styles):
    """
    Add existing condition-specific educational guidance
    to the PDF. No prescriptions or dosages are generated.
    """

    story.append(
        Paragraph(
            "5. Medical Recommendations and Guidance",
            styles["heading"]
        )
    )

    condition_data = CONDITION_GUIDANCE.get(prediction)

    # --------------------------------------------------------
    # CONDITION INFORMATION
    # --------------------------------------------------------

    story.append(
        Paragraph(
            "Condition-Specific Treatment Information",
            styles["subheading"]
        )
    )

    if condition_data:

        treatment_text = clean_medical_text(
            condition_data.get("treatment", "")
        )

        story.append(
            Paragraph(
                safe_text(treatment_text),
                styles["normal"]
            )
        )

    else:

        story.append(
            Paragraph(
                "Specific treatment guidance is not available "
                "for this prediction category. A qualified "
                "dermatologist should examine the lesion and "
                "determine the appropriate care.",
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

    if condition_data:

        prevention_text = clean_medical_text(
            condition_data.get("prevention", "")
        )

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

    medicine_text = get_medicine_guidance(prediction)

    medicine_text = clean_medical_text(medicine_text)

    # Remove the Markdown heading because the PDF has its own.
    medicine_text = medicine_text.replace(
        "Medicine information",
        "",
        1
    ).strip()

    story.append(
        Paragraph(
            safe_text(medicine_text),
            styles["normal"]
        )
    )

    story.append(Spacer(1, 4 * mm))

    # --------------------------------------------------------
    # MALIGNANT CATEGORY WARNING
    # --------------------------------------------------------

    if prediction in MALIGNANT_CATEGORIES:

        warning = (
            "<b>IMPORTANT - PROMPT SPECIALIST ASSESSMENT</b><br/><br/>"
            "This AI result belongs to a malignant prediction category. "
            "It does not confirm cancer, but it requires prompt "
            "assessment by a qualified dermatologist or appropriate "
            "cancer specialist. Do not delay professional evaluation "
            "or attempt self-treatment based on this report."
        )

        warning_table = Table(
            [[Paragraph(warning, styles["warning"])]],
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
            [[Paragraph(safety_note, styles["warning"])]],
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
            "The following organizations provide medical "
            "information and guidance. These references are "
            "general educational resources, not a substitute "
            "for individual medical advice.",
            styles["small"]
        )
    )

    story.append(Spacer(1, 2 * mm))

    for source in MEDICAL_SOURCES:

        name = escape(str(source.get("name", "Medical reference")))
        url = escape(str(source.get("url", "")), {'"': "&quot;"})

        if url.startswith("https://"):

            reference_text = (
                f'<link href="{url}" color="#24558A">'
                f"<u>{name}</u></link>"
            )

            story.append(
                Paragraph(
                    f"• {reference_text}",
                    styles["reference"]
                )
            )


# ============================================================
# PAGE HEADER AND FOOTER
# ============================================================

def draw_page(canvas, document):

    canvas.saveState()

    width, height = A4

    canvas.setStrokeColor(PRIMARY)
    canvas.setLineWidth(2)

    canvas.line(
        18 * mm,
        height - 12 * mm,
        width - 18 * mm,
        height - 12 * mm
    )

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
    Generate a professional SkinAI PDF report.

    Includes:
    - Patient and analysis information
    - Original uploaded image
    - Grad-CAM heatmap
    - Prediction probabilities
    - Condition-specific educational guidance
    - Prevention and medicine information
    - Medical references
    - Clinical review and disclaimer

    This report is not a confirmed medical diagnosis.
    """

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        confidence = 0.0

    styles = getSampleStyleSheet()

    # --------------------------------------------------------
    # STYLES
    # --------------------------------------------------------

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
        title="SkinAI Medical Analysis Report",
        author="SkinAI"
    )

    story = []

    # ========================================================
    # REPORT COVER HEADER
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
            "Research and Clinical Decision-Support Document",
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
            f"<b>Report Generated:</b> {generated_date}",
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
        ["AI Model", safe_text(model_version)],
        ["Predicted Category", safe_text(prediction)],
        ["Model Confidence", f"{confidence:.2f}%"],
        ["Analysis Method", "AI Image Classification"]
    ]

    story.append(
        create_information_table(analysis_rows)
    )

    story.append(Spacer(1, 5 * mm))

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

    for image_path, heading, description in [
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
    ]:

        image_content = []

        if image_path:

            try:

                image_file = Path(image_path)

                if image_file.is_file():

                    image_content.append(
                        Paragraph(
                            f"<b>{heading}</b>",
                            styles["SkinAISmall"]
                        )
                    )

                    report_image = Image(str(image_file))

                    report_image._restrictSize(
                        68 * mm,
                        65 * mm
                    )

                    image_content.append(report_image)

                    image_content.append(
                        Paragraph(
                            description,
                            styles["SkinAISmall"]
                        )
                    )

                else:

                    image_content.append(
                        Paragraph(
                            f"<b>{heading}</b><br/>Image file not found.",
                            styles["SkinAISmall"]
                        )
                    )

            except Exception:

                image_content.append(
                    Paragraph(
                        f"<b>{heading}</b><br/>Image could not be embedded.",
                        styles["SkinAISmall"]
                    )
                )

        else:

            image_content.append(
                Paragraph(
                    f"<b>{heading}</b><br/>Image unavailable.",
                    styles["SkinAISmall"]
                )
            )

        image_cells.append(image_content)

    image_table = Table(
        [image_cells],
        colWidths=[80 * mm, 80 * mm]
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

    # ========================================================
    # 4. PREDICTION PROBABILITIES
    # ========================================================

    story.append(
        Paragraph(
            "4. Prediction Probability Breakdown",
            styles["SkinAIHeading"]
        )
    )

    story.append(
        Paragraph(
            "The following values represent the model's output "
            "scores for the available prediction categories.",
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
            colWidths=[110 * mm, 50 * mm],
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
                "Detailed prediction probabilities were not available "
                "for this saved analysis.",
                styles["SkinAISmall"]
            )
        )

    story.append(Spacer(1, 5 * mm))

    # ========================================================
    # 5. MEDICAL RECOMMENDATIONS
    # ========================================================

    add_medical_recommendations(
        story,
        prediction,
        report_styles
    )

    # ========================================================
    # 6. CLINICAL REVIEW
    # ========================================================

    story.append(
        Paragraph(
            "6. Clinical Review",
            styles["SkinAIHeading"]
        )
    )

    story.append(
        Paragraph(
            "The AI-generated result should be reviewed by a qualified "
            "healthcare professional. Clinical history, physical "
            "examination and additional diagnostic tests may be "
            "required before reaching a medical conclusion.",
            styles["SkinAINormal"]
        )
    )

    story.append(Spacer(1, 5 * mm))

    review_rows = [
        ["Reviewing Healthcare Professional", "____________________________"],
        ["Review Date", "____________________________"],
        ["Clinical Notes", "________________________________________"]
    ]

    review_table = Table(
        review_rows,
        colWidths=[65 * mm, 95 * mm],
        rowHeights=[12 * mm, 12 * mm, 20 * mm]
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
        "<b>Important:</b> SkinAI is an AI-based research and "
        "decision-support system. The prediction in this report is "
        "not a confirmed medical diagnosis and should not be used "
        "as a substitute for professional medical advice, diagnosis "
        "or treatment. Do not start, stop or change medication based "
        "solely on this AI-generated result. A qualified healthcare "
        "professional should review the result before any medical "
        "decision is made."
    )

    disclaimer_table = Table(
        [[Paragraph(disclaimer, styles["SkinAIWarning"])]],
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
            "Generated for research and clinical decision-support purposes.",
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
