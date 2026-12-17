
import streamlit as st


# ============================================================
# SKINAI DESIGN SYSTEM - LIGHT AND DARK MODE
# ============================================================

def apply_skinai_style():

    st.markdown(
        """
        <style>

        /* ==================================================
           GLOBAL THEME VARIABLES
        ================================================== */

        :root {
            --skinai-primary: #24558a;
            --skinai-primary-hover: #193f6b;
            --skinai-border: rgba(128, 128, 128, 0.25);
            --skinai-radius: 13px;

            --skinai-disclaimer-bg: #fff8ed;
            --skinai-disclaimer-text: #784b17;
            --skinai-disclaimer-border: #f4d5a8;
            --skinai-disclaimer-accent: #e9a23b;
        }

        .stApp {
            background: var(--background-color);
            color: var(--text-color);
        }

        .block-container {
            max-width: 1500px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        .stApp p,
        .stApp label,
        .stApp span,
        .stApp li {
            color: inherit;
        }

        h1, h2, h3, h4, h5, h6 {
            color: var(--text-color) !important;
            font-weight: 700 !important;
        }

        [data-testid="stCaptionContainer"] {
            color: var(--text-color) !important;
            opacity: 0.75;
        }


        /* ==================================================
           SIDEBAR
        ================================================== */

        [data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #101a2c 0%,
                #172943 100%
            );
            border-right: 1px solid #263a56;
        }

        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1rem;
        }

        [data-testid="stSidebar"] * {
            color: #e7edf7;
        }

        .sidebar-brand {
            text-align: center;
            padding: 15px 8px 25px;
            margin-bottom: 20px;
            border-bottom: 1px solid #34445b;
        }

        .sidebar-logo {
            font-size: 43px;
            margin-bottom: 5px;
        }

        .sidebar-title {
            font-size: 27px;
            font-weight: 800;
            letter-spacing: 1px;
            color: #ffffff !important;
        }

        .sidebar-subtitle {
            font-size: 11px;
            color: #a9bad0 !important;
            margin-top: 4px;
        }

        .sidebar-section {
            color: #91a6c2 !important;
            font-size: 10px;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 1.5px;
            padding: 12px 8px 6px;
        }

        [data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {
            display: flex;
            align-items: center;
            padding: 10px 13px;
            margin: 4px 2px;
            border-radius: 9px;
            color: #dce6f4 !important;
            font-size: 14px;
            font-weight: 550;
            transition: all 0.2s ease;
        }

        [data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover {
            background: #293e5b !important;
            color: #ffffff !important;
        }

        [data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] {
            background: #315b91 !important;
            color: #ffffff !important;
            border-left: 4px solid #69b7ff;
        }


        /* ==================================================
           PAGE HEADERS
        ================================================== */

        .page-title {
            font-size: 35px;
            font-weight: 800;
            color: var(--text-color) !important;
            letter-spacing: -0.7px;
            margin-bottom: 5px;
            line-height: 1.25;
            overflow-wrap: anywhere;
        }

        .page-subtitle {
            font-size: 15px;
            color: var(--text-color) !important;
            opacity: 0.7;
            margin-bottom: 25px;
            line-height: 1.6;
        }

        .section-title {
            font-size: 21px;
            font-weight: 750;
            color: var(--text-color) !important;
            margin-top: 25px;
            margin-bottom: 14px;
        }


        /* ==================================================
           CARDS
        ================================================== */

        .skin-card {
            background: var(--secondary-background-color);
            padding: 22px;
            border-radius: 15px;
            border: 1px solid var(--skinai-border);
            box-shadow: 0 4px 14px rgba(20, 35, 60, 0.045);
            margin-bottom: 18px;
            min-width: 0;
        }

        .skin-card-title {
            font-size: 18px;
            font-weight: 750;
            color: var(--text-color) !important;
            margin-bottom: 8px;
            line-height: 1.4;
        }

        .skin-card-text {
            color: var(--text-color) !important;
            opacity: 0.85;
            font-size: 14px;
            line-height: 1.65;
        }


        /* ==================================================
           METRIC CARDS - STREAMLIT THEME AWARE
        ================================================== */

        [data-testid="stMetric"] {
            background: var(--secondary-background-color) !important;
            border: 1px solid var(--skinai-border) !important;
            border-radius: var(--skinai-radius);
            padding: 17px 19px;
            box-shadow: 0 3px 12px rgba(20, 35, 60, 0.04);
            min-width: 0;
        }

        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] *,
        [data-testid="stMetricLabel"] p {
            color: var(--text-color) !important;
            font-weight: 700 !important;
            opacity: 1 !important;
            white-space: normal !important;
            overflow-wrap: anywhere;
        }

        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] * {
            color: var(--text-color) !important;
            font-weight: 800 !important;
            opacity: 1 !important;
            overflow-wrap: anywhere;
        }

        [data-testid="stMetricDelta"],
        [data-testid="stMetricDelta"] * {
            overflow-wrap: anywhere;
        }


        /* ==================================================
           BUTTONS
        ================================================== */

        .stButton > button,
        .stDownloadButton > button {
            background: var(--skinai-primary) !important;
            color: #ffffff !important;
            border: 1px solid var(--skinai-primary) !important;
            border-radius: 9px;
            min-height: 42px;
            font-weight: 650;
            transition: all 0.2s ease;
        }

        .stButton > button *,
        .stDownloadButton > button * {
            color: #ffffff !important;
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            background: var(--skinai-primary-hover) !important;
            border-color: var(--skinai-primary-hover) !important;
            color: #ffffff !important;
        }


        /* ==================================================
           TEXT INPUTS
        ================================================== */

        .stTextInput input,
        .stNumberInput input,
        .stTextArea textarea,
        .stDateInput input {
            border-radius: 9px;
            border: 1px solid var(--skinai-border);
            background: var(--secondary-background-color) !important;
            color: var(--text-color) !important;
        }

        .stTextInput input::placeholder,
        .stTextArea textarea::placeholder {
            color: var(--text-color) !important;
            opacity: 0.55;
        }

        [data-baseweb="select"] {
            border-radius: 9px;
        }

        [data-baseweb="select"] * {
            color: var(--text-color);
        }

        [data-baseweb="popover"],
        [data-baseweb="menu"] {
            background: var(--secondary-background-color);
        }


        /* ==================================================
           CONTAINERS
        ================================================== */

        [data-testid="stVerticalBlockBorderWrapper"] {
            background: var(--secondary-background-color);
            border: 1px solid var(--skinai-border);
            border-radius: 14px;
            box-shadow: 0 3px 12px rgba(20, 35, 60, 0.035);
        }


        /* ==================================================
           RADIO BUTTONS AND CHECKBOXES
        ================================================== */

        [data-testid="stRadio"],
        [data-testid="stCheckbox"] {
            color: var(--text-color);
        }

        [data-testid="stRadio"] label,
        [data-testid="stCheckbox"] label {
            color: var(--text-color) !important;
        }


        /* ==================================================
           TABLES
        ================================================== */

        [data-testid="stDataFrame"] {
            border: 1px solid var(--skinai-border);
            border-radius: 11px;
            overflow: hidden;
        }


        /* ==================================================
           EXPANDERS
        ================================================== */

        [data-testid="stExpander"] {
            border: 1px solid var(--skinai-border);
            border-radius: 11px;
        }

        [data-testid="stExpander"] summary {
            color: var(--text-color) !important;
        }


        /* ==================================================
           IMAGES
        ================================================== */

        [data-testid="stImage"] {
            border-radius: 11px;
            overflow: hidden;
        }


        /* ==================================================
           ALERTS
        ================================================== */

        [data-testid="stAlert"] {
            border-radius: 10px;
        }


        /* ==================================================
           MEDICAL DISCLAIMER
        ================================================== */

        .medical-disclaimer {
            display: block;
            width: 100%;
            box-sizing: border-box;

            background: var(--skinai-disclaimer-bg);
            border: 1px solid var(--skinai-disclaimer-border);
            border-left: 5px solid var(--skinai-disclaimer-accent);

            border-radius: 11px;
            padding: 18px 20px;
            margin-top: 25px;
            margin-bottom: 15px;

            color: var(--skinai-disclaimer-text) !important;

            font-size: 13px;
            line-height: 1.75;
            overflow-wrap: anywhere;
        }

        .medical-disclaimer strong {
            color: var(--skinai-disclaimer-text) !important;
            font-size: 14px;
            font-weight: 800;
        }

        .medical-disclaimer p,
        .medical-disclaimer span {
            color: var(--skinai-disclaimer-text) !important;
        }


        /* ==================================================
           FOOTER
        ================================================== */

        .skinai-footer {
            text-align: center;
            color: var(--text-color) !important;
            opacity: 0.65;
            font-size: 12px;
            line-height: 1.8;
            padding: 30px 0 10px;
            margin-top: 25px;
            border-top: 1px solid var(--skinai-border);
        }


        /* ==================================================
           DARK THEME DISCLAIMER
        ================================================== */

        html[data-theme="dark"],
        body[data-theme="dark"],
        [data-theme="dark"] {
            --skinai-disclaimer-bg: #202b3b;
            --skinai-disclaimer-text: #f4f7fc;
            --skinai-disclaimer-border: #52647d;
            --skinai-disclaimer-accent: #f0b34f;
        }

        html[data-theme="dark"] .medical-disclaimer,
        body[data-theme="dark"] .medical-disclaimer,
        [data-theme="dark"] .medical-disclaimer {
            background: #202b3b !important;
            border: 1px solid #52647d !important;
            border-left: 5px solid #f0b34f !important;
            color: #f4f7fc !important;
        }

        html[data-theme="dark"] .medical-disclaimer strong,
        html[data-theme="dark"] .medical-disclaimer p,
        html[data-theme="dark"] .medical-disclaimer span,
        body[data-theme="dark"] .medical-disclaimer strong,
        body[data-theme="dark"] .medical-disclaimer p,
        body[data-theme="dark"] .medical-disclaimer span,
        [data-theme="dark"] .medical-disclaimer strong,
        [data-theme="dark"] .medical-disclaimer p,
        [data-theme="dark"] .medical-disclaimer span {
            color: #f4f7fc !important;
        }


        /* ==================================================
           DARK MODE TOP TOOLBAR
        ================================================== */

        html[data-theme="dark"] [data-testid="stHeader"],
        body[data-theme="dark"] [data-testid="stHeader"],
        [data-theme="dark"] [data-testid="stHeader"] {
            background: var(--background-color) !important;
        }

        html[data-theme="dark"] [data-testid="stToolbar"],
        body[data-theme="dark"] [data-testid="stToolbar"],
        [data-theme="dark"] [data-testid="stToolbar"] {
            color: #ffffff !important;
        }

        html[data-theme="dark"] [data-testid="stToolbar"] button,
        body[data-theme="dark"] [data-testid="stToolbar"] button,
        [data-theme="dark"] [data-testid="stToolbar"] button,
        html[data-theme="dark"] [data-testid="stMainMenu"] button,
        body[data-theme="dark"] [data-testid="stMainMenu"] button,
        [data-theme="dark"] [data-testid="stMainMenu"] button {
            color: #ffffff !important;
            background: transparent !important;
        }

        html[data-theme="dark"] [data-testid="stToolbar"] svg,
        body[data-theme="dark"] [data-testid="stToolbar"] svg,
        [data-theme="dark"] [data-testid="stToolbar"] svg,
        html[data-theme="dark"] [data-testid="stMainMenu"] svg,
        body[data-theme="dark"] [data-testid="stMainMenu"] svg,
        [data-theme="dark"] [data-testid="stMainMenu"] svg {
            fill: #ffffff !important;
            color: #ffffff !important;
            stroke: #ffffff !important;
        }

        html[data-theme="dark"] [data-testid="stDeployButton"],
        body[data-theme="dark"] [data-testid="stDeployButton"],
        [data-theme="dark"] [data-testid="stDeployButton"],
        html[data-theme="dark"] [data-testid="stDeployButton"] *,
        body[data-theme="dark"] [data-testid="stDeployButton"] *,
        [data-theme="dark"] [data-testid="stDeployButton"] * {
            color: #ffffff !important;
            fill: #ffffff !important;
            stroke: #ffffff !important;
            opacity: 1 !important;
        }

        html[data-theme="dark"] header button[kind="header"],
        body[data-theme="dark"] header button[kind="header"],
        [data-theme="dark"] header button[kind="header"] {
            color: #ffffff !important;
        }

        html[data-theme="dark"] header button[kind="header"] svg,
        body[data-theme="dark"] header button[kind="header"] svg,
        [data-theme="dark"] header button[kind="header"] svg {
            fill: #ffffff !important;
            stroke: #ffffff !important;
        }


        /* ==================================================
           RESPONSIVE LAYOUT
        ================================================== */

        @media (max-width: 768px) {

            .page-title {
                font-size: 27px;
            }

            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }

            .skin-card {
                padding: 16px;
            }

            [data-testid="stMetric"] {
                padding: 13px;
            }

            .medical-disclaimer {
                padding: 15px;
                font-size: 12px;
            }
        }

        </style>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

def sidebar_navigation():

    with st.sidebar:

        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-logo">🩺</div>
                <div class="sidebar-title">SkinAI</div>
                <div class="sidebar-subtitle">
                    AI SKIN ANALYSIS PLATFORM
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # WORKSPACE

        st.markdown(
            '<div class="sidebar-section">Workspace</div>',
            unsafe_allow_html=True
        )

        st.page_link(
            "streamlit_app.py",
            label="🏠  Dashboard"
        )

        # CLINICAL TOOLS

        st.markdown(
            '<div class="sidebar-section">Clinical Tools</div>',
            unsafe_allow_html=True
        )

        st.page_link(
            "pages/patients.py",
            label="👤  Patients"
        )

        st.page_link(
            "pages/analysis.py",
            label="🔬  Skin Analysis"
        )

        st.page_link(
            "pages/xai.py",
            label="🧠  Explainable AI"
        )

        st.page_link(
            "pages/chatbot.py",
            label="💬  Medical Assistant"
        )

        # ENVIRONMENTAL HEALTH

        st.markdown(
            '<div class="sidebar-section">Environmental Health</div>',
            unsafe_allow_html=True
        )

        st.page_link(
            "pages/weather.py",
            label="🌤️  Weather & Skin Health"
        )

        # RECORDS & MANAGEMENT

        st.markdown(
            '<div class="sidebar-section">Records & Management</div>',
            unsafe_allow_html=True
        )

        st.page_link(
            "pages/history.py",
            label="📋  Patient History"
        )

        st.page_link(
            "pages/population_analytics.py",
            label="📊  Population Health Analytics"
        )

        st.page_link(
            "pages/reports.py",
            label="📄  Reports"
        )

        st.page_link(
            "pages/system.py",
            label="⚙️  System"
        )

        st.markdown("---")

        st.markdown(
            """
            <div style="
                text-align:center;
                padding:12px 5px;
                color:#a9bad0;
                font-size:11px;
                line-height:1.8;
            ">
                <strong style="color:#ffffff;">
                    SkinAI Platform
                </strong><br>
                Vision Transformer<br>
                Explainable Artificial Intelligence
            </div>
            """,
            unsafe_allow_html=True
        )


# ============================================================
# PAGE HEADER
# ============================================================

def page_header(title, subtitle=""):

    st.markdown(
        f'<div class="page-title">{title}</div>',
        unsafe_allow_html=True
    )

    if subtitle:

        st.markdown(
            f'<div class="page-subtitle">{subtitle}</div>',
            unsafe_allow_html=True
        )


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

def medical_disclaimer():

    st.markdown(
        """
        <div class="medical-disclaimer">
            <strong>⚠️ Medical Disclaimer</strong><br><br>

            SkinAI is an AI-based research and decision-support
            application. Its predictions are not a medical diagnosis
            and should not replace evaluation by a qualified healthcare
            professional. AI-generated results should be reviewed by
            an appropriate medical professional before clinical use.
        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# FOOTER
# ============================================================

def footer():

    st.markdown(
        """
        <div class="skinai-footer">
            © 2026 SkinAI — AI Skin Analysis Platform<br>
            Vision Transformer • Explainable AI • Medical Decision Support
        </div>
        """,
        unsafe_allow_html=True
    )
