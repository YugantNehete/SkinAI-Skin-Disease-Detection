
import streamlit as st
import requests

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
    page_title="Medical Assistant | SkinAI",
    page_icon="🤖",
    layout="wide"
)


# ============================================================
# SHARED SKINAI DESIGN AND NAVIGATION
# ============================================================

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

/* ============================================================
   CHAT SECTION HEADINGS
============================================================ */

.chat-section {
    font-size: 20px;
    font-weight: 750;
    margin-top: 22px;
    margin-bottom: 12px;
    color: var(--text-color) !important;
}

/* ============================================================
   SUGGESTED QUESTION CARDS - FIXED TEXT VISIBILITY
============================================================ */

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

/* ============================================================
   CHAT MESSAGE CONTAINERS
============================================================ */

[data-testid="stChatMessage"] {

    background: var(--secondary-background-color) !important;

    border: 1px solid var(--skinai-border, rgba(128,128,128,0.25));

    border-radius: 14px;

    padding: 15px;

    margin-bottom: 12px;
}

/* Ensure chat message text is readable */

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

/* Code blocks inside chat */

[data-testid="stChatMessage"] pre,
[data-testid="stChatMessage"] code {

    color: var(--text-color) !important;
}

/* ============================================================
   CHAT INPUT
============================================================ */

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

/* ============================================================
   METRIC TEXT
============================================================ */

[data-testid="stMetricLabel"],
[data-testid="stMetricValue"] {

    color: var(--text-color) !important;
}

/* ============================================================
   CAPTIONS AND GENERAL PAGE TEXT
============================================================ */

[data-testid="stCaptionContainer"] {

    color: var(--text-color) !important;

    opacity: 0.80;
}

/* ============================================================
   RESPONSIVE DESIGN
============================================================ */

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
# PAGE HEADER
# ============================================================

page_header(
    "SkinAI Medical Assistant",
    "Ask questions about detected skin conditions, symptoms, causes, general care, and warning signs."
)


# ============================================================
# CURRENT ANALYSIS
# ============================================================

last_analysis = st.session_state.get("last_analysis")

last_patient_id = st.session_state.get("last_patient_id")


st.markdown("### 1. Current Analysis")

if last_analysis:

    prediction = last_analysis.get(
        "prediction",
        "N/A"
    )

    confidence = last_analysis.get(
        "confidence",
        0
    )

    try:

        confidence = float(confidence)

    except (TypeError, ValueError):

        confidence = 0.0

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Patient ID",
            last_patient_id if last_patient_id else "N/A"
        )

    with col2:

        st.metric(
            "Detected Condition",
            prediction
        )

    with col3:

        st.metric(
            "AI Confidence",
            f"{confidence:.2f}%"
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

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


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

    # --------------------------------------------------------
    # SAVE AND DISPLAY USER QUESTION
    # --------------------------------------------------------

    st.session_state.chat_messages.append(
        {
            "role": "user",
            "content": question
        }
    )

    with st.chat_message("user"):

        st.markdown(question)


    # --------------------------------------------------------
    # GET CURRENT PREDICTION
    # --------------------------------------------------------

    current_prediction = "Unknown"

    if last_analysis:

        current_prediction = last_analysis.get(
            "prediction",
            "Unknown"
        )


    # --------------------------------------------------------
    # PREPARE BACKEND REQUEST
    # --------------------------------------------------------

    payload = {
        "disease": current_prediction,
        "question": question
    }


    # --------------------------------------------------------
    # GET ASSISTANT RESPONSE
    # --------------------------------------------------------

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


                # ============================================
                # SUCCESS
                # ============================================

                if response.status_code == 200:

                    data = response.json()

                    answer = data.get(
                        "response",
                        data.get(
                            "answer",
                            "No response received."
                        )
                    )

                    st.markdown(answer)

                    st.session_state.chat_messages.append(
                        {
                            "role": "assistant",
                            "content": answer
                        }
                    )


                # ============================================
                # VALIDATION ERROR
                # ============================================

                elif response.status_code == 422:

                    st.error(
                        "The chatbot request format was rejected "
                        "by the backend."
                    )

                    try:

                        st.json(response.json())

                    except Exception:

                        pass


                # ============================================
                # OTHER BACKEND ERRORS
                # ============================================

                else:

                    st.error(
                        f"Chatbot request failed. "
                        f"Server returned {response.status_code}."
                    )

                    try:

                        st.json(response.json())

                    except Exception:

                        pass


            # ================================================
            # CONNECTION ERROR
            # ================================================

            except requests.exceptions.ConnectionError:

                st.error(
                    "Backend server is not running. "
                    "Please start FastAPI on port 8001."
                )


            # ================================================
            # TIMEOUT
            # ================================================

            except requests.exceptions.Timeout:

                st.error(
                    "The chatbot took too long to respond. "
                    "Please try again."
                )


            # ================================================
            # GENERAL ERROR
            # ================================================

            except Exception as error:

                st.error(
                    f"An error occurred: {str(error)}"
                )


# ============================================================
# SUGGESTED QUESTIONS
# ============================================================

st.markdown("### 3. Suggested Questions")

st.caption(
    "These questions can help you understand skin conditions."
)

col1, col2, col3 = st.columns(3)

with col1:

    st.markdown("""
    <div class="chat-info-card">
        <div class="chat-info-title">
            💡 Symptoms
        </div>
        <div class="chat-info-text">
            What are the common symptoms of this skin condition?
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:

    st.markdown("""
    <div class="chat-info-card">
        <div class="chat-info-title">
            🔍 Possible Causes
        </div>
        <div class="chat-info-text">
            What are the possible causes of this condition?
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:

    st.markdown("""
    <div class="chat-info-card">
        <div class="chat-info-title">
            🩺 Medical Guidance
        </div>
        <div class="chat-info-text">
            When should I consult a dermatologist?
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
