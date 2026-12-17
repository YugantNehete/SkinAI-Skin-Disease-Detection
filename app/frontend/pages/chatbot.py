
import streamlit as st
import requests
import math


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Medical Assistant | SkinAI",
    page_icon="🤖",
    layout="wide"
)


# ============================================================
# SHARED SKINAI DESIGN AND NAVIGATION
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
# BACKEND CONFIGURATION
# ============================================================

BACKEND_URL = "http://127.0.0.1:8001"


# ============================================================
# MEDICAL ASSISTANT STYLING
# LIGHT AND DARK THEME SUPPORT
# ============================================================

st.markdown("""
<style>

.chat-section {
    font-size: 20px;
    font-weight: 750;
    margin-top: 22px;
    margin-bottom: 12px;
    color: var(--text-color) !important;
}

.chat-info-card {
    background-color: var(--secondary-background-color, #ffffff) !important;
    border: 1px solid rgba(128, 128, 128, 0.30);
    border-radius: 14px;
    padding: 20px;
    margin-bottom: 15px;
    min-height: 145px;
    box-shadow: 0 3px 12px rgba(0, 0, 0, 0.05);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.chat-info-title {
    font-size: 16px;
    font-weight: 750;
    color: var(--text-color, #111827) !important;
    margin-bottom: 9px;
    line-height: 1.5;
}

.chat-info-text {
    font-size: 14px;
    color: var(--text-color, #111827) !important;
    opacity: 1 !important;
    line-height: 1.7;
}

.chat-info-card * {
    color: var(--text-color, #111827) !important;
    opacity: 1 !important;
}

[data-testid="stChatMessage"] {
    background: var(--secondary-background-color) !important;
    border: 1px solid var(--skinai-border, rgba(128,128,128,0.25));
    border-radius: 14px;
    padding: 15px;
    margin-bottom: 12px;
}

[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] strong,
[data-testid="stChatMessage"] em,
[data-testid="stChatMessage"] h1,
[data-testid="stChatMessage"] h2,
[data-testid="stChatMessage"] h3,
[data-testid="stChatMessage"] h4,
[data-testid="stChatMessage"] span {
    color: var(--text-color) !important;
}

[data-testid="stChatMessage"] pre,
[data-testid="stChatMessage"] code {
    color: var(--text-color) !important;
}

[data-testid="stChatInput"] {
    border-radius: 12px;
}

[data-testid="stChatInput"] textarea {
    color: var(--text-color) !important;
    background: var(--secondary-background-color) !important;
    caret-color: var(--text-color) !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: var(--text-color) !important;
    opacity: 0.60 !important;
}

[data-testid="stMetricLabel"],
[data-testid="stMetricValue"] {
    color: var(--text-color) !important;
}

[data-testid="stCaptionContainer"] {
    color: var(--text-color) !important;
    opacity: 0.80;
}

@media (max-width: 768px) {

    .chat-info-card {
        padding: 16px;
        min-height: auto;
    }

    .chat-info-title {
        font-size: 15px;
    }

    .chat-info-text {
        font-size: 13px;
    }

}

</style>
""", unsafe_allow_html=True)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_confidence(value):

    try:
        confidence = float(value)

        if not math.isfinite(confidence):
            return None

        return max(0.0, min(100.0, confidence))

    except (TypeError, ValueError, OverflowError):
        return None


def safe_text(value, default="N/A"):

    if value is None:
        return default

    value = str(value).strip()

    return value if value else default


def get_current_analysis():

    analysis = st.session_state.get("last_analysis")

    if isinstance(analysis, dict):
        return analysis

    return None


def get_prediction_from_analysis(analysis):

    if not analysis:
        return "Unknown"

    return safe_text(
        analysis.get("prediction"),
        "Unknown"
    )


def get_backend_answer(response):

    try:
        data = response.json()

    except (ValueError, requests.exceptions.JSONDecodeError):
        return None

    if not isinstance(data, dict):
        return None

    answer = data.get("response")

    if not answer:
        answer = data.get("answer")

    if not isinstance(answer, str):
        return None

    answer = answer.strip()

    return answer if answer else None


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "SkinAI Medical Assistant",
    "Ask questions about detected skin conditions, symptoms, causes, general care, and warning signs."
)


# ============================================================
# CURRENT ANALYSIS
# ============================================================

last_analysis = get_current_analysis()

last_patient_id = st.session_state.get("last_patient_id")

st.markdown("### 1. Current Analysis")

if last_analysis:

    prediction = get_prediction_from_analysis(last_analysis)

    confidence = safe_confidence(
        last_analysis.get("confidence")
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Patient ID",
            safe_text(last_patient_id)
        )

    with col2:

        st.metric(
            "Detected Condition",
            prediction
        )

    with col3:

        st.metric(
            "AI Confidence",
            f"{confidence:.2f}%" if confidence is not None else "N/A"
        )

else:

    st.info(
        "No recent analysis is available. "
        "You can still ask general skin-related questions."
    )


# ============================================================
# CHAT HISTORY INITIALIZATION
# ============================================================

if "chat_messages" not in st.session_state:

    st.session_state.chat_messages = []


if "chat_analysis_key" not in st.session_state:

    st.session_state.chat_analysis_key = None


# ============================================================
# CHAT CONTEXT MANAGEMENT
# ============================================================

current_analysis_key = None

if last_analysis:

    current_analysis_key = (
        str(last_patient_id or ""),
        str(last_analysis.get("analysis_id", "")),
        str(last_analysis.get("prediction", ""))
    )


# Clear old conversation when the active analysis changes.
# General chat is retained when no analysis was previously selected.

if (
    st.session_state.chat_analysis_key is not None
    and current_analysis_key != st.session_state.chat_analysis_key
):

    st.session_state.chat_messages = []

    st.info(
        "The active analysis has changed. "
        "A new conversation has been started."
    )


st.session_state.chat_analysis_key = current_analysis_key


# ============================================================
# CHAT CONTROLS
# ============================================================

chat_col1, chat_col2 = st.columns([4, 1])

with chat_col1:

    st.markdown("### 2. Chat with SkinAI")

with chat_col2:

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True,
        key="clear_medical_chat"
    ):

        st.session_state.chat_messages = []

        st.rerun()


st.caption(
    "Ask your question below. Your conversation remains available "
    "while this Streamlit session is active."
)


# ============================================================
# DISPLAY CHAT HISTORY
# ============================================================

for message in st.session_state.chat_messages:

    if not isinstance(message, dict):
        continue

    role = message.get("role")
    content = message.get("content")

    if role not in ("user", "assistant"):
        continue

    if not isinstance(content, str):
        continue

    with st.chat_message(role):

        st.markdown(content)


# ============================================================
# CHAT INPUT
# ============================================================

question = st.chat_input(
    "Ask a question about the skin condition..."
)


# ============================================================
# PROCESS QUESTION
# ============================================================

if question:

    question = question.strip()

    if question:

        # ----------------------------------------------------
        # SAVE AND DISPLAY USER QUESTION
        # ----------------------------------------------------

        st.session_state.chat_messages.append(
            {
                "role": "user",
                "content": question
            }
        )

        with st.chat_message("user"):

            st.markdown(question)


        # ----------------------------------------------------
        # GET CURRENT PREDICTION
        # ----------------------------------------------------

        current_prediction = get_prediction_from_analysis(
            last_analysis
        )


        # ----------------------------------------------------
        # PREPARE BACKEND REQUEST
        # ----------------------------------------------------

        payload = {
            "disease": current_prediction,
            "question": question
        }


        # ----------------------------------------------------
        # GET ASSISTANT RESPONSE
        # ----------------------------------------------------

        with st.chat_message("assistant"):

            with st.spinner(
                "SkinAI is preparing a response..."
            ):

                try:

                    response = requests.post(
                        f"{BACKEND_URL}/chatbot",
                        json=payload,
                        timeout=30
                    )


                    # ========================================
                    # SUCCESS
                    # ========================================

                    if response.status_code == 200:

                        answer = get_backend_answer(response)

                        if answer:

                            st.markdown(answer)

                            st.session_state.chat_messages.append(
                                {
                                    "role": "assistant",
                                    "content": answer
                                }
                            )

                        else:

                            st.error(
                                "The backend returned an empty "
                                "or invalid chatbot response."
                            )


                    # ========================================
                    # VALIDATION ERROR
                    # ========================================

                    elif response.status_code == 422:

                        st.error(
                            "The chatbot request format was rejected "
                            "by the backend."
                        )

                        try:
                            st.json(response.json())

                        except ValueError:
                            st.caption(response.text[:1000])


                    # ========================================
                    # OTHER BACKEND ERRORS
                    # ========================================

                    else:

                        st.error(
                            f"Chatbot request failed. "
                            f"Server returned {response.status_code}."
                        )

                        try:
                            st.json(response.json())

                        except ValueError:
                            st.caption(response.text[:1000])


                # ============================================
                # CONNECTION ERROR
                # ============================================

                except requests.exceptions.ConnectionError:

                    st.error(
                        "Backend server is not running. "
                        "Please start FastAPI on port 8001."
                    )


                # ============================================
                # TIMEOUT
                # ============================================

                except requests.exceptions.Timeout:

                    st.error(
                        "The chatbot took too long to respond. "
                        "Please try again."
                    )


                # ============================================
                # GENERAL REQUEST ERROR
                # ============================================

                except requests.exceptions.RequestException as error:

                    st.error(
                        f"Network error: {str(error)}"
                    )

                except Exception as error:

                    st.error(
                        f"An unexpected error occurred: {str(error)}"
                    )


# ============================================================
# SUGGESTED QUESTIONS
# ============================================================

st.markdown("### 3. Suggested Questions")

st.caption(
    "Choose a question to copy it into the chat input area."
)

suggestions = [
    (
        "💡 Symptoms",
        "What are the common symptoms of this skin condition?"
    ),
    (
        "🔍 Possible Causes",
        "What are the possible causes of this condition?"
    ),
    (
        "🩺 Medical Guidance",
        "When should I consult a dermatologist?"
    ),
    (
        "🥗 Food and Nutrition",
        "What foods should I eat for general skin health?"
    ),
    (
        "💧 Hydration",
        "How much water should I drink for healthy skin?"
    ),
    (
        "🌤️ Climate and Skin",
        "Does hot and humid weather affect my skin?"
    ),
    (
        "🧴 Itching and Irritation",
        "Why might my skin be itching?"
    ),
    (
        "💊 Medicine Information",
        "What medicine information is available for this condition?"
    ),
    (
        "🛡️ Prevention",
        "How can I protect my skin and prevent problems?"
    )
]


suggestion_columns = st.columns(3)

for index, (title, suggestion) in enumerate(suggestions):

    with suggestion_columns[index % 3]:

        st.markdown(
            f"""
            <div class="chat-info-card">
                <div class="chat-info-title">
                    {title}
                </div>
                <div class="chat-info-text">
                    {suggestion}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button(
            "Use this question",
            key=f"chat_suggestion_{index}",
            use_container_width=True
        ):

            st.session_state["suggested_chat_question"] = suggestion

            st.session_state["chat_prefill_notice"] = True

            st.rerun()


# ============================================================
# SUGGESTED QUESTION NOTICE
# ============================================================

if st.session_state.get("chat_prefill_notice"):

    suggestion = st.session_state.get(
        "suggested_chat_question",
        ""
    )

    if suggestion:

        st.info(
            f"Suggested question selected: {suggestion}\n\n"
            "Copy it into the chat input above to send it."
        )

    st.session_state.chat_prefill_notice = False


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
