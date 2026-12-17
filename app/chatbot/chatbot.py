
# ============================================================
# SkinAI - Medical Information Assistant
# Educational skin-health information only.
# Does not diagnose or prescribe medicines.
# ============================================================

import re

from app.chatbot.treatment_knowledge import (
    get_condition_guidance,
    get_medical_sources
)


# ============================================================
# MEDICAL INFORMATION FOR ALL 8 MODEL CATEGORIES
# ============================================================

MEDICAL_INFORMATION = {

    "Benign epidermal proliferations": {
        "description": (
            "This category contains skin growths arising from "
            "the epidermis that are generally non-malignant. "
            "The exact type of growth still requires clinical assessment."
        ),
        "symptoms": (
            "Lesions may appear as raised, thickened, rough, "
            "or otherwise different areas of skin."
        ),
        "causes": (
            "Causes depend on the specific type of growth. "
            "Some may be associated with age, genetics, "
            "skin changes, or environmental exposure."
        ),
        "care": (
            "Avoid repeatedly irritating the area. Protect "
            "the skin from excessive sun exposure and monitor "
            "the lesion for changes in size, shape, colour, "
            "bleeding, pain, or rapid growth."
        ),
        "warning": (
            "Rapid growth, bleeding, persistent pain, "
            "ulceration, major colour changes, or a lesion "
            "that does not heal should be medically evaluated."
        ),
        "doctor": (
            "Consult a dermatologist if the lesion changes, "
            "bleeds, becomes painful, grows rapidly, or does "
            "not heal."
        )
    },

    "Benign melanocytic proliferations": {
        "description": (
            "This category includes generally benign growths "
            "involving melanocytes, the pigment-producing "
            "cells of the skin. An AI prediction cannot confirm "
            "that an individual mole is benign."
        ),
        "symptoms": (
            "They may appear as pigmented spots or lesions "
            "with different shapes, sizes, and colours. "
            "Many benign pigmented lesions remain stable."
        ),
        "causes": (
            "Development can be related to genetic factors, "
            "normal skin development, age, and ultraviolet exposure."
        ),
        "care": (
            "Protect the skin from excessive ultraviolet "
            "exposure and monitor pigmented lesions for "
            "changes in size, shape, border, or colour."
        ),
        "warning": (
            "Asymmetry, irregular borders, multiple colours, "
            "significant growth, bleeding, persistent itching, "
            "or other noticeable changes require evaluation."
        ),
        "doctor": (
            "A dermatologist should evaluate a pigmented "
            "lesion that changes in appearance or develops "
            "concerning features."
        )
    },

    "Benign soft tissue proliferations - Fibro-histiocytic": {
        "description": (
            "This category includes certain benign soft-tissue "
            "skin growths involving fibroblastic or histiocytic cells."
        ),
        "symptoms": (
            "They may present as firm, raised, or nodular "
            "skin lesions. The exact appearance depends "
            "on the specific condition."
        ),
        "causes": (
            "The exact cause can vary between different "
            "types of fibro-histiocytic lesions."
        ),
        "care": (
            "Avoid repeated trauma or irritation. Monitor "
            "the lesion for changes in size, shape, colour, "
            "bleeding, or pain."
        ),
        "warning": (
            "Rapid growth, persistent pain, bleeding, "
            "ulceration, or significant changes should "
            "be assessed by a healthcare professional."
        ),
        "doctor": (
            "Professional evaluation is recommended when "
            "the lesion changes, becomes symptomatic, "
            "grows rapidly, or its diagnosis is uncertain."
        )
    },

    "Benign soft tissue proliferations - Vascular": {
        "description": (
            "This category includes benign skin growths "
            "associated with blood vessels."
        ),
        "symptoms": (
            "Lesions may appear red, purple, pink, or "
            "otherwise different from surrounding skin. "
            "Some may be raised or flat."
        ),
        "causes": (
            "Vascular skin lesions can have different causes "
            "depending on their specific type. Some are "
            "related to blood-vessel growth or development."
        ),
        "care": (
            "Avoid unnecessary injury or repeated irritation. "
            "Monitor for bleeding, rapid growth, or other "
            "significant changes."
        ),
        "warning": (
            "Persistent bleeding, rapid growth, severe pain, "
            "ulceration, or major changes should be evaluated."
        ),
        "doctor": (
            "Seek professional evaluation if there is "
            "persistent bleeding, rapid growth, significant "
            "pain, or uncertainty about the lesion."
        )
    },

    "Indeterminate epidermal proliferations": {
        "description": (
            "This category contains epidermal lesions whose "
            "biological behaviour may require further evaluation. "
            "The AI result does not establish whether a lesion is benign or malignant."
        ),
        "symptoms": (
            "Appearance can vary and may include abnormal, "
            "persistent, or changing skin growths."
        ),
        "causes": (
            "The underlying cause depends on the specific "
            "lesion. Professional assessment can be important "
            "because its biological behaviour may be uncertain."
        ),
        "care": (
            "Do not attempt to remove, burn, cut, or treat "
            "the lesion yourself. Monitor it for changes "
            "and arrange professional evaluation."
        ),
        "warning": (
            "Rapid growth, bleeding, ulceration, persistent "
            "pain, or noticeable changes should receive "
            "medical attention."
        ),
        "doctor": (
            "A dermatologist should evaluate an indeterminate "
            "lesion and determine whether additional "
            "examination or testing is required."
        )
    },

    "Malignant adnexal epithelial proliferations - Follicular": {
        "description": (
            "This category contains malignant proliferations "
            "associated with skin adnexal structures. "
            "The AI prediction is not a confirmed cancer diagnosis."
        ),
        "symptoms": (
            "Possible features can include a persistent, "
            "changing, unusual, or non-healing skin lesion."
        ),
        "causes": (
            "The exact cause depends on the specific malignant "
            "adnexal condition. Risk factors can vary."
        ),
        "care": (
            "Do not rely on home treatment for a suspicious "
            "lesion. Professional medical assessment is important."
        ),
        "warning": (
            "A persistent lesion, rapid growth, bleeding, "
            "ulceration, pain, or significant change should "
            "be medically assessed."
        ),
        "doctor": (
            "Prompt evaluation by a qualified dermatologist "
            "or appropriate medical professional is recommended."
        )
    },

    "Malignant epidermal proliferations": {
        "description": (
            "This category contains malignant proliferations "
            "arising from epidermal structures. The AI prediction "
            "does not confirm skin cancer."
        ),
        "symptoms": (
            "A persistent, changing, abnormal, crusting, "
            "bleeding, or non-healing skin lesion may "
            "require evaluation."
        ),
        "causes": (
            "Different malignant epidermal conditions have "
            "different risk factors. Ultraviolet exposure "
            "is an important risk factor for several types."
        ),
        "care": (
            "Avoid self-treatment of a suspicious lesion. "
            "Protect the skin from excessive ultraviolet "
            "exposure and arrange professional assessment."
        ),
        "warning": (
            "A lesion that does not heal, repeatedly bleeds, "
            "changes rapidly, becomes painful, or develops "
            "an unusual appearance should be evaluated."
        ),
        "doctor": (
            "A qualified dermatologist should evaluate "
            "suspicious or persistent lesions. Prompt "
            "professional assessment is important."
        )
    },

    "Malignant melanocytic proliferations (Melanoma)": {
        "description": (
            "This category represents malignant melanocytic "
            "proliferations and includes melanoma. Melanoma "
            "is a type of skin cancer involving melanocytes. "
            "An AI prediction cannot confirm melanoma."
        ),
        "symptoms": (
            "A changing pigmented lesion may show changes "
            "in size, shape, border, colour, or appearance. "
            "Other concerning features can include bleeding "
            "or persistent itching."
        ),
        "causes": (
            "Melanoma can develop through a combination "
            "of genetic and environmental factors. "
            "Ultraviolet radiation is an important risk factor."
        ),
        "care": (
            "Avoid self-treatment of a suspicious lesion. "
            "Protect the skin from excessive ultraviolet "
            "exposure and arrange professional medical evaluation."
        ),
        "warning": (
            "Important warning signs include a new or changing "
            "pigmented lesion, asymmetry, irregular borders, "
            "uneven colours, increasing size, bleeding, or "
            "persistent itching."
        ),
        "doctor": (
            "Prompt evaluation by a qualified dermatologist "
            "is important for a suspicious or changing "
            "pigmented lesion."
        )
    }
}


# ============================================================
# MEDICAL INFORMATION LOOKUP
# ============================================================

def get_medical_information(disease):

    disease = str(disease or "").strip()

    if disease not in MEDICAL_INFORMATION:
        return {
            "description": (
                "Information for this AI-predicted category "
                "is not currently available."
            ),
            "symptoms": (
                "The possible features depend on the specific "
                "skin condition."
            ),
            "causes": (
                "The cause cannot be determined from the "
                "AI category alone."
            ),
            "care": (
                "Do not self-diagnose or self-treat based "
                "only on an AI result."
            ),
            "warning": (
                "A changing, bleeding, painful, rapidly growing, "
                "or non-healing skin lesion should be evaluated."
            ),
            "doctor": (
                "Professional medical evaluation is recommended, "
                "especially if the lesion is changing or concerning."
            )
        }

    return MEDICAL_INFORMATION[disease]


# ============================================================
# QUESTION NORMALIZATION
# ============================================================

def normalize_question(question):

    question = str(question or "").lower().strip()

    question = re.sub(r"[^\w\s]", " ", question)

    question = re.sub(r"\s+", " ", question)

    return question


# ============================================================
# KEYWORD CHECK
# ============================================================

def contains_any(question, keywords):

    words = question.split()

    for keyword in keywords:

        keyword = normalize_question(keyword)

        if not keyword:
            continue

        keyword_words = keyword.split()

        if len(keyword_words) == 1:
            if keyword_words[0] in words:
                return True

        elif keyword in question:
            return True

    return False


# ============================================================
# COMMON RESPONSE HELPER
# ============================================================

def medical_safety_note():

    return (
        "\n\n**Medical safety:** SkinAI provides educational "
        "information. Its image prediction is not a confirmed "
        "diagnosis. A qualified healthcare professional must "
        "determine the appropriate care."
    )


# ============================================================
# SKIN CARE - ITCHING AND IRRITATION
# ============================================================

def get_itching_guidance():

    return (
        "Itching can have many causes, including dry skin, "
        "irritation, allergies, insect bites, or skin conditions. "
        "The AI image prediction cannot determine the cause of itching.\n\n"
        "**General skin-care measures:**\n"
        "- Avoid scratching the affected area.\n"
        "- Use a gentle, fragrance-free cleanser.\n"
        "- Consider a simple fragrance-free moisturiser if the skin is dry.\n"
        "- Avoid newly introduced products that appear to trigger irritation.\n"
        "- Use a cool, damp cloth briefly for comfort.\n"
        "- Avoid applying harsh chemicals or unverified home remedies.\n\n"
        "Seek medical advice if itching is persistent, severe, "
        "spreading, associated with pain or swelling, or accompanied "
        "by a changing or non-healing lesion."
        + medical_safety_note()
    )


# ============================================================
# SKIN HEALTH - FOOD AND DRINK
# ============================================================

def get_food_guidance():

    return (
        "A balanced diet supports general health and normal skin "
        "function, but no particular food or drink can cure a "
        "skin lesion or treat a condition identified by SkinAI.\n\n"
        "**General nutrition suggestions:**\n"
        "- Eat a varied diet with vegetables and fruits.\n"
        "- Include suitable sources of protein.\n"
        "- Include foods containing healthy fats, such as nuts "
        "and seeds, if tolerated.\n"
        "- Drink enough water to maintain normal hydration.\n"
        "- Maintain a balanced diet rather than relying on "
        "detox drinks or supplements.\n\n"
        "Avoid foods only when you have a known allergy, a "
        "documented intolerance, or a clear individual trigger. "
        "There is no universal food restriction for all skin conditions.\n\n"
        "If a food repeatedly causes a reaction such as hives, "
        "swelling, or breathing difficulty, seek appropriate medical "
        "advice. Breathing difficulty or swelling of the tongue or "
        "throat requires emergency medical attention."
        + medical_safety_note()
    )


# ============================================================
# SKIN HEALTH - CLIMATE AND ENVIRONMENT
# ============================================================

def get_climate_guidance():

    return (
        "Climate and environmental conditions can affect skin comfort. "
        "Heat, humidity, sweating, dry air, and sun exposure may "
        "aggravate some skin symptoms, but they do not establish "
        "the cause of a lesion.\n\n"
        "**In hot or humid conditions:**\n"
        "- Wear breathable clothing.\n"
        "- Change out of sweaty clothing when practical.\n"
        "- Keep skin folds clean and dry.\n"
        "- Avoid prolonged overheating.\n\n"
        "**In dry or cold conditions:**\n"
        "- Use a gentle moisturiser.\n"
        "- Avoid very hot showers.\n"
        "- Use gentle cleansers and avoid excessive washing.\n\n"
        "**In sunny conditions:**\n"
        "- Seek shade when possible.\n"
        "- Wear protective clothing and a hat.\n"
        "- Use broad-spectrum SPF 30 or higher sunscreen "
        "on exposed skin and reapply as directed.\n\n"
        "For local weather and environmental information, use "
        "the SkinAI Weather & Skin Health page."
        + medical_safety_note()
    )


# ============================================================
# GENERAL SKIN HEALTH QUESTIONS
# ============================================================

def get_general_skin_guidance():

    return (
        "For general skin health, use gentle skin-care products, "
        "avoid unnecessary irritation, maintain hydration, and "
        "protect exposed skin from excessive ultraviolet radiation.\n\n"
        "Avoid using prescription creams, steroid creams, antibiotics, "
        "or strong chemical treatments without professional advice.\n\n"
        "If you have a specific symptom, such as itching, redness, "
        "dryness, swelling, or pain, tell me which symptom you are "
        "experiencing so I can provide relevant educational information."
        + medical_safety_note()
    )


# ============================================================
# CHATBOT RESPONSE
# ============================================================

def chatbot_response(disease, question):

    disease = str(disease or "").strip()

    data = get_medical_information(disease)

    question = normalize_question(question)

    # --------------------------------------------------------
    # EMPTY QUESTION
    # --------------------------------------------------------

    if not question:

        return (
            "Please enter a question. I can help with information "
            "about the AI-predicted skin condition, symptoms, possible "
            "causes, warning signs, treatment information, prevention, "
            "general skin care, food and hydration, and when to consult "
            "a doctor."
        )

    # --------------------------------------------------------
    # EMERGENCY / SEVERE ALLERGIC REACTION
    # --------------------------------------------------------

    emergency_words = [
        "cannot breathe",
        "cant breathe",
        "difficulty breathing",
        "trouble breathing",
        "throat closing",
        "tongue swelling",
        "face swelling",
        "severe allergic reaction",
        "anaphylaxis",
        "uncontrolled bleeding",
        "bleeding heavily",
        "severe bleeding"
    ]

    if contains_any(question, emergency_words):

        return (
            "**Seek emergency medical help immediately.**\n\n"
            "Breathing difficulty, swelling of the tongue or throat, "
            "a severe allergic reaction, or uncontrolled bleeding "
            "can be a medical emergency. Do not wait for an AI response "
            "or attempt to manage these symptoms through this chatbot."
        )

    # --------------------------------------------------------
    # OTHER URGENT SYMPTOMS
    # --------------------------------------------------------

    urgent_words = [
        "emergency",
        "urgent",
        "right now",
        "severe pain",
        "very painful",
        "rapidly spreading",
        "spreading very fast"
    ]

    if contains_any(question, urgent_words):

        return (
            "If you are experiencing severe symptoms, severe pain, "
            "rapidly spreading changes, significant bleeding, or "
            "another serious medical problem, seek urgent medical "
            "attention.\n\n"
            "For a suspicious or changing skin lesion, arrange "
            "evaluation by a qualified dermatologist or doctor."
        )

    # --------------------------------------------------------
    # GREETING
    # --------------------------------------------------------

    greeting_words = [
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "greetings"
    ]

    if question in greeting_words or question.startswith(
        ("hello ", "hey ", "good morning ", "good afternoon ", "good evening ")
    ):

        return (
            "Hello! 👋 I am the SkinAI Medical Information Assistant.\n\n"
            "I can answer questions about your AI-predicted skin "
            "category, symptoms, possible causes, warning signs, "
            "general care, treatment information, prevention, "
            "food and hydration, climate-related skin care, and "
            "when to consult a doctor.\n\n"
            "SkinAI provides educational information and does "
            "not replace a medical examination."
        )

    # --------------------------------------------------------
    # FOOD AND NUTRITION
    # --------------------------------------------------------

    food_words = [
        "food",
        "foods",
        "eat",
        "eating",
        "diet",
        "nutrition",
        "fruit",
        "fruits",
        "vegetable",
        "vegetables",
        "vitamin",
        "vitamins",
        "what should i eat",
        "what can i eat",
        "food to avoid",
        "foods to avoid",
        "diet for skin",
        "food for skin",
        "healthy food",
        "skin diet"
    ]

    if contains_any(question, food_words):
        return get_food_guidance()

    # --------------------------------------------------------
    # WATER AND HYDRATION
    # --------------------------------------------------------

    hydration_words = [
        "water",
        "drink water",
        "drinking water",
        "hydration",
        "dehydration",
        "how much water",
        "how much should i drink",
        "juice",
        "coconut water",
        "lemon water",
        "detox drink",
        "drinks for skin",
        "what should i drink"
    ]

    if contains_any(question, hydration_words):

        return (
            "Maintaining normal hydration supports general health "
            "and helps prevent dehydration. Drink water regularly "
            "according to your thirst, activity, and environmental "
            "conditions.\n\n"
            "There is no special drink proven to cure the skin "
            "condition predicted by SkinAI. Detox drinks and "
            "supplements are not substitutes for medical care.\n\n"
            "If you have a medical condition that requires fluid "
            "restriction, follow your healthcare professional's advice."
            + medical_safety_note()
        )

    # --------------------------------------------------------
    # CLIMATE AND WEATHER
    # --------------------------------------------------------

    climate_words = [
        "climate",
        "weather",
        "temperature",
        "humidity",
        "humid",
        "hot weather",
        "cold weather",
        "summer",
        "winter",
        "monsoon",
        "rainy season",
        "sun exposure",
        "sunlight",
        "sunburn",
        "uv exposure",
        "ultraviolet",
        "pollution",
        "air quality",
        "dust",
        "sweating",
        "sweat",
        "heat",
        "dry weather",
        "dry climate",
        "environment"
    ]

    if contains_any(question, climate_words):
        return get_climate_guidance()

    # --------------------------------------------------------
    # ITCHING / IRRITATION
    # --------------------------------------------------------

    itching_words = [
        "itch",
        "itching",
        "itchy",
        "scratch",
        "scratching",
        "irritation",
        "irritated",
        "skin irritation",
        "burning sensation",
        "skin burning",
        "redness",
        "red skin",
        "rash",
        "rashes",
        "dry skin",
        "skin dryness",
        "swelling",
        "swollen"
    ]

    if contains_any(question, itching_words):
        return get_itching_guidance()

    # --------------------------------------------------------
    # DOCTOR / DERMATOLOGIST
    # --------------------------------------------------------

    doctor_words = [
        "doctor",
        "dermatologist",
        "hospital",
        "clinic",
        "specialist",
        "consult",
        "checkup",
        "check up",
        "medical examination",
        "get checked",
        "get it checked",
        "see a doctor",
        "visit a doctor",
        "see doctor",
        "visit doctor",
        "should i see",
        "should i visit",
        "when should i go",
        "when do i need",
        "do i need a doctor",
        "do i need to see"
    ]

    if contains_any(question, doctor_words):

        return (
            data["doctor"]
            + "\n\nSeek medical evaluation particularly if the lesion "
            "is new, changing, rapidly growing, bleeding, painful, "
            "persistently itchy, ulcerated, or not healing."
        )

    # --------------------------------------------------------
    # WARNING SIGNS / DANGER
    # --------------------------------------------------------

    warning_words = [
        "warning",
        "danger",
        "dangerous",
        "serious",
        "concerning",
        "red flag",
        "red flags",
        "worry",
        "worried",
        "should i worry",
        "what should i watch",
        "what should i look for",
        "what changes",
        "changes should i watch",
        "signs of cancer",
        "cancer signs",
        "bad signs"
    ]

    if contains_any(question, warning_words):
        return data["warning"]

    # --------------------------------------------------------
    # SYMPTOMS / SIGNS / APPEARANCE
    # --------------------------------------------------------

    symptom_words = [
        "symptom",
        "symptoms",
        "sign",
        "signs",
        "appearance",
        "appear",
        "looks",
        "skin changes",
        "how does it look",
        "what does it look like",
        "how can i recognize",
        "how do i recognize",
        "what will i notice",
        "what might i notice"
    ]

    if contains_any(question, symptom_words):
        return data["symptoms"]

    # --------------------------------------------------------
    # IGNORING / DELAYING MEDICAL CARE
    # --------------------------------------------------------

    ignore_words = [
        "ignore it",
        "ignore this",
        "ignore the lesion",
        "leave it untreated",
        "left untreated",
        "if i do nothing",
        "if i don't treat",
        "if i dont treat",
        "if i ignore",
        "what happens if i ignore",
        "what if i ignore",
        "delay treatment",
        "delay medical care",
        "wait too long",
        "do nothing about it",
        "leave it alone",
        "not treat it",
        "dont treat it"
    ]

    if contains_any(question, ignore_words):

        return (
            "The consequences of leaving a skin lesion untreated "
            "depend on its actual diagnosis. An AI prediction "
            "cannot determine what will happen to an individual lesion.\n\n"
            "If a lesion is new, changing, rapidly growing, bleeding, "
            "painful, persistently itchy, ulcerated, or not healing, "
            "have it evaluated by a qualified doctor or dermatologist.\n\n"
            + data["doctor"]
        )

    # --------------------------------------------------------
    # CAUSES / REASONS
    # --------------------------------------------------------

    cause_words = [
        "cause",
        "causes",
        "reason",
        "reasons",
        "why",
        "develop",
        "developed",
        "develops",
        "happened",
        "why did this happen",
        "why has this appeared",
        "how did i get this",
        "where does it come from",
        "what caused this"
    ]

    if contains_any(question, cause_words):
        return data["causes"]

    # --------------------------------------------------------
    # TREATMENT QUESTIONS
    # --------------------------------------------------------

    treatment_words = [
        "treatment",
        "treat",
        "how to cure",
        "cure this",
        "how is it treated",
        "treatment options",
        "treatment available",
        "how can it be treated",
        "can this be cured",
        "is it curable"
    ]

    if contains_any(question, treatment_words):

        return (
            get_condition_guidance(disease, "treatment")
            + "\n\n"
            + get_medical_sources()
        )

    # --------------------------------------------------------
    # PREVENTION QUESTIONS
    # --------------------------------------------------------

    prevention_words = [
        "prevention",
        "prevent",
        "how to prevent",
        "avoid this",
        "prevent it",
        "reduce risk",
        "skin protection",
        "how can i avoid",
        "how to protect my skin"
    ]

    if contains_any(question, prevention_words):

        return (
            get_condition_guidance(disease, "prevention")
            + "\n\n"
            + get_medical_sources()
        )

    # --------------------------------------------------------
    # MEDICINE / DRUG QUESTIONS
    # --------------------------------------------------------

    medicine_words = [
        "medicine",
        "medication",
        "drug",
        "tablet",
        "cream",
        "ointment",
        "antibiotic",
        "which medicine",
        "what medicine",
        "what drug",
        "which cream",
        "which ointment",
        "prescription",
        "medicines",
        "medicine name",
        "medicine for this",
        "medicine dosage",
        "what should i apply",
        "what to apply"
    ]

    if contains_any(question, medicine_words):

        return (
            get_condition_guidance(disease, "medicine")
            + "\n\n"
            + get_medical_sources()
        )

    # --------------------------------------------------------
    # GENERAL CARE QUESTIONS
    # --------------------------------------------------------

    care_words = [
        "care",
        "protect",
        "manage",
        "management",
        "what should i do",
        "what can i do",
        "how can i protect",
        "how should i take care",
        "what should i avoid",
        "anything i should avoid",
        "can i treat",
        "home treatment",
        "self treatment",
        "daily skin care",
        "skin care routine",
        "skincare routine"
    ]

    if contains_any(question, care_words):

        return (
            data["care"]
            + "\n\n"
            + "Do not start medication or attempt to remove a "
            "skin lesion based only on the AI prediction. "
            "A qualified healthcare professional should guide "
            "individual treatment."
            + medical_safety_note()
        )

    # --------------------------------------------------------
    # AI RESULT QUESTIONS
    # --------------------------------------------------------

    ai_words = [
        "prediction",
        "predicted",
        "ai result",
        "ai result mean",
        "confidence",
        "model",
        "accuracy",
        "heatmap",
        "xai",
        "explainable ai",
        "why did ai",
        "why predicted",
        "what does the result mean",
        "explain the ai result",
        "explain ai result",
        "explain my result"
    ]

    if contains_any(question, ai_words):

        return (
            "The SkinAI model predicted the category:\n\n"
            f"**{disease or 'Unknown category'}**\n\n"
            "This is an AI-based prediction and should not be "
            "treated as a confirmed medical diagnosis. The XAI "
            "heatmap shows areas of the image that contributed "
            "to the model's prediction, but it does not prove "
            "that those areas represent disease.\n\n"
            "A qualified healthcare professional should evaluate "
            "the actual skin lesion."
        )

    # --------------------------------------------------------
    # CONDITION / DESCRIPTION
    # --------------------------------------------------------

    description_words = [
        "what is this condition",
        "what is this disease",
        "what does this condition mean",
        "what does this disease mean",
        "meaning of this condition",
        "meaning of this disease",
        "tell me about this condition",
        "tell me about this disease",
        "tell me more about this condition",
        "tell me more about this disease",
        "explain this condition",
        "explain this disease",
        "explain the condition",
        "explain the disease",
        "define this condition",
        "definition of this condition"
    ]

    if contains_any(question, description_words):
        return data["description"]

    # --------------------------------------------------------
    # COMPARISON QUESTIONS
    # --------------------------------------------------------

    comparison_words = [
        "difference",
        "different from",
        "similar to",
        "same as",
        "compare",
        "comparison"
    ]

    if contains_any(question, comparison_words):

        return (
            "Different skin conditions can have similar-looking "
            "features, so an image-based AI prediction cannot by "
            "itself establish a definitive diagnosis.\n\n"
            "If you are asking about a specific comparison, "
            "please mention the other skin condition. I can provide "
            "general educational information about the differences."
        )

    # --------------------------------------------------------
    # UNRELATED QUESTIONS
    # --------------------------------------------------------

    unrelated_topics = [
        "cricket",
        "football",
        "soccer",
        "basketball",
        "tennis",
        "ipl",
        "match score",
        "sports",
        "movie",
        "movies",
        "film",
        "films",
        "music",
        "song",
        "songs",
        "actor",
        "actress",
        "celebrity",
        "netflix",
        "programming",
        "python",
        "java",
        "javascript",
        "html",
        "css",
        "coding",
        "computer",
        "laptop",
        "mobile",
        "software",
        "database",
        "machine learning",
        "artificial intelligence",
        "stock market",
        "stocks",
        "share market",
        "bitcoin",
        "cryptocurrency",
        "investment",
        "travel",
        "tourism",
        "hotel",
        "flight",
        "train ticket",
        "vacation",
        "recipe",
        "recipes",
        "cooking",
        "restaurant",
        "pizza",
        "politics",
        "election",
        "news",
        "shopping"
    ]

    if contains_any(question, unrelated_topics):

        return (
            "I'm the SkinAI Medical Information Assistant. 🩺\n\n"
            "I focus on questions related to skin lesions, "
            "skin conditions, and general skin health.\n\n"
            "You can ask me about:\n"
            "- The AI-predicted skin condition\n"
            "- Symptoms and appearance\n"
            "- Possible causes and risk factors\n"
            "- Warning signs\n"
            "- Treatment information\n"
            "- Medicine information\n"
            "- Prevention and general skin care\n"
            "- Food and hydration for general skin health\n"
            "- Climate and environmental skin care\n"
            "- When to see a doctor or dermatologist\n\n"
            "For local weather information, use the "
            "Weather & Skin Health page."
        )

    # --------------------------------------------------------
    # GENERAL SKIN HEALTH QUESTIONS
    # --------------------------------------------------------

    general_skin_words = [
        "skin",
        "skin health",
        "healthy skin",
        "skin problem",
        "skin problems",
        "skin disease",
        "skin diseases",
        "skin condition",
        "skin conditions",
        "skin reaction",
        "skin reactions",
        "allergy",
        "allergic reaction",
        "sensitive skin",
        "skin sensitivity"
    ]

    if contains_any(question, general_skin_words):
        return get_general_skin_guidance()

    # --------------------------------------------------------
    # DEFAULT RESPONSE
    # --------------------------------------------------------

    return (
        "I'm the SkinAI Medical Information Assistant. 🩺\n\n"
        "I can provide educational information related to the "
        "AI-predicted skin condition, but I could not understand "
        "exactly what you are asking.\n\n"
        "Try asking:\n"
        "- What is this condition?\n"
        "- What are the symptoms?\n"
        "- Why can this condition occur?\n"
        "- What warning signs should I watch for?\n"
        "- What treatment options are available?\n"
        "- What medicines are used for this condition?\n"
        "- How can I prevent this condition?\n"
        "- What foods should I eat?\n"
        "- How much water should I drink?\n"
        "- Why is my skin itching?\n"
        "- Does hot or humid weather affect my skin?\n"
        "- What does the AI result mean?\n"
        "- When should I see a doctor?\n\n"
        "Please describe your question in relation to skin health "
        "or the AI prediction."
    )


# ============================================================
# LOCAL TESTING
# ============================================================

if __name__ == "__main__":

    disease = "Malignant melanocytic proliferations (Melanoma)"

    print("\nSkinAI Medical Information Assistant")
    print("=" * 60)

    print("\nPrediction:")
    print(disease)

    questions = [
        "What is this condition?",
        "What are the symptoms?",
        "Why did this happen?",
        "What should I watch for?",
        "Should I go to a doctor?",
        "What treatment is available?",
        "What medicine is used?",
        "How can I prevent this?",
        "Can I use a cream?",
        "Explain the AI result",
        "What happens if I ignore it?",
        "Hello",
        "What food should I eat?",
        "How much water should I drink?",
        "Why is my skin itching?",
        "Does hot weather affect my skin?",
        "What is the weather today?",
        "What is the cricket score?"
    ]

    for question in questions:

        print("\n" + "-" * 60)
        print("Question:")
        print(question)

        print("\nAssistant:")

        print(
            chatbot_response(
                disease,
                question
            )
        )
