
# ============================================================
# SkinAI - Treatment, Medicine and Prevention Knowledge
# Educational information only. Not a diagnostic or prescribing tool.
# ============================================================

# ============================================================
# MEDICAL REFERENCES
# ============================================================

MEDICAL_SOURCES = [
    {
        "name": "American Academy of Dermatology - Skin Cancer",
        "url": "https://www.aad.org/public/diseases/skin-cancer"
    },
    {
        "name": "National Cancer Institute - Skin Cancer Treatment",
        "url": "https://www.cancer.gov/types/skin/hp/skin-treatment-pdq"
    },
    {
        "name": "National Cancer Institute - Skin Cancer Prevention",
        "url": "https://www.cancer.gov/types/skin/patient/skin-prevention-pdq"
    },
    {
        "name": "ICMR - Standard Treatment Workflows",
        "url": "https://www.icmr.gov.in/standard-treatment-workflows-stws"
    }
]


# ============================================================
# CATEGORY-SPECIFIC EDUCATIONAL GUIDANCE
# ============================================================

CONDITION_GUIDANCE = {

    "Benign epidermal proliferations": {
        "treatment": (
            "Many benign epidermal growths may only require observation. "
            "If a confirmed lesion causes irritation, discomfort or "
            "cosmetic concerns, a dermatologist may discuss an appropriate "
            "removal procedure. The exact approach depends on the lesion."
        ),
        "prevention": (
            "Not all benign epidermal growths can be prevented. Avoid "
            "repeated irritation or injury, protect exposed skin from "
            "excessive UV exposure, and monitor changes in the lesion."
        )
    },

    "Benign melanocytic proliferations": {
        "treatment": (
            "A stable, confirmed benign pigmented lesion may only need "
            "observation. A dermatologist may recommend examination, "
            "dermoscopy or removal when a lesion has suspicious features. "
            "The AI category alone cannot establish that a mole is benign."
        ),
        "prevention": (
            "Use sun protection, avoid tanning beds, and monitor moles "
            "for changes in size, shape, border or colour. Arrange "
            "professional assessment for a new or changing pigmented lesion."
        )
    },

    "Benign soft tissue proliferations - Fibro-histiocytic": {
        "treatment": (
            "Treatment depends on the exact type and symptoms. A "
            "dermatologist may recommend observation or removal of a "
            "confirmed lesion if it is painful, troublesome or diagnostically "
            "uncertain."
        ),
        "prevention": (
            "There is no universal prevention method for this broad "
            "category. Avoid repeated injury and seek assessment if a "
            "growth changes, becomes painful or grows rapidly."
        )
    },

    "Benign soft tissue proliferations - Vascular": {
        "treatment": (
            "Treatment depends on the specific vascular lesion. Some "
            "lesions require no treatment, while selected conditions may "
            "be managed with specialist procedures such as laser treatment "
            "or other lesion-specific interventions."
        ),
        "prevention": (
            "Many vascular lesions cannot be prevented through routine "
            "skin-care measures. Avoid injury to the area and seek "
            "assessment for persistent bleeding, pain or rapid changes."
        )
    },

    "Indeterminate epidermal proliferations": {
        "treatment": (
            "This category requires particular caution because the "
            "biological behaviour is not established by the AI category. "
            "A dermatologist should examine the lesion and decide whether "
            "dermoscopy, biopsy or another investigation is needed. "
            "Treatment should follow the confirmed diagnosis."
        ),
        "prevention": (
            "Do not attempt to burn, cut or remove the lesion yourself. "
            "Protect the skin from excessive UV exposure and attend "
            "the recommended medical follow-up."
        )
    },

    "Malignant adnexal epithelial proliferations - Follicular": {
        "treatment": (
            "This is a malignant prediction category. Arrange prompt "
            "assessment by a dermatologist or appropriate cancer specialist. "
            "The confirmed tumour type and pathology determine whether "
            "surgery, additional treatment or specialist follow-up is needed."
        ),
        "prevention": (
            "There is no guaranteed prevention method for this broad "
            "category. General skin protection and medical evaluation "
            "of persistent, changing or non-healing lesions are important."
        )
    },

    "Malignant epidermal proliferations": {
        "treatment": (
            "This is a malignant prediction category and needs prompt "
            "professional assessment. Depending on the confirmed cancer "
            "type, location and extent, treatment may include surgery, "
            "selected topical medicines, radiation or specialist-directed "
            "systemic treatment. These options are not interchangeable."
        ),
        "prevention": (
            "Reduce excessive UV exposure, use protective clothing and "
            "sun protection, avoid tanning beds, and arrange medical "
            "assessment for persistent, bleeding or changing lesions."
        )
    },

    "Malignant melanocytic proliferations (Melanoma)": {
        "treatment": (
            "This category includes melanoma. Please arrange prompt "
            "assessment by a qualified dermatologist or cancer specialist. "
            "Diagnosis and staging determine treatment. Options may include "
            "surgery, immunotherapy or targeted treatment in selected cases. "
            "Treatment must be planned by the specialist."
        ),
        "prevention": (
            "Reduce excessive UV exposure, avoid tanning beds, use "
            "protective clothing and sun protection, and monitor changing "
            "pigmented lesions. Seek prompt medical assessment for a new "
            "or changing suspicious lesion."
        )
    }
}


# ============================================================
# MEDICINE INFORMATION
# ============================================================

MALIGNANT_CATEGORIES = [
    "Malignant adnexal epithelial proliferations - Follicular",
    "Malignant epidermal proliferations",
    "Malignant melanocytic proliferations (Melanoma)"
]


def get_medicine_guidance(disease):

    disease = str(disease or "").strip()

    if disease in MALIGNANT_CATEGORIES:
        return (
            "### Medicine information\n\n"
            "Some confirmed skin cancers may require medicines as part "
            "of specialist-directed treatment. Depending on the exact "
            "cancer type and stage, these may include selected topical "
            "medicines, targeted therapies or immunotherapy.\n\n"
            "However, SkinAI's broad prediction category cannot identify "
            "which medicine is appropriate. A specialist must confirm "
            "the diagnosis and decide whether medication is needed.\n\n"
            "**Important:** Do not start cancer medicines, steroid creams, "
            "antibiotics or other prescription treatments based only "
            "on an AI image prediction.\n\n"
            "**SkinAI does not prescribe medicines or dosages.**"
        )

    return (
        "### Medicine information\n\n"
        "The current AI category does not identify a specific disease "
        "that can safely be matched to a medicine.\n\n"
        "Some confirmed benign skin lesions need no medication at all. "
        "Others may require a procedure or condition-specific care.\n\n"
        "A dermatologist should confirm the exact condition before "
        "recommending a medicine.\n\n"
        "**SkinAI does not prescribe medicines or dosages.**"
    )


# ============================================================
# MAIN GUIDANCE FUNCTION
# ============================================================

def get_condition_guidance(disease, topic):

    disease = str(disease or "").strip()
    topic = str(topic or "").strip().lower()

    data = CONDITION_GUIDANCE.get(disease)

    if not data:
        return (
            "Treatment information is not available for this category. "
            "Please consult a qualified dermatologist for an examination."
        )

    if topic == "treatment":
        heading = "Treatment information"
        content = data["treatment"]

    elif topic == "prevention":
        heading = "Prevention and skin care"
        content = data["prevention"]

    elif topic == "medicine":
        return get_medicine_guidance(disease)

    else:
        return (
            "Please ask about treatment, medicine information "
            "or prevention."
        )

    return (
        f"### {heading}\n\n"
        f"{content}\n\n"
        "**Medical safety:** This information is educational. "
        "The AI prediction is not a confirmed diagnosis. "
        "A qualified healthcare professional must determine "
        "the appropriate care."
    )


# ============================================================
# REFERENCE INFORMATION
# ============================================================

def get_medical_sources():

    output = ["### Medical references"]

    for source in MEDICAL_SOURCES:

        if not isinstance(source, dict):
            continue

        name = str(source.get("name") or "").strip()
        url = str(source.get("url") or "").strip()

        if not name or not url.startswith("https://"):
            continue

        output.append(f"- [{name}]({url})")

    return "\n".join(output)
