
import streamlit as st
import requests
import pandas as pd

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
    page_title="SkinAI | AI Skin Analysis Platform",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# SHARED DESIGN AND NAVIGATION
# ============================================================

apply_skinai_style()
sidebar_navigation()


# ============================================================
# BACKEND CONFIGURATION
# ============================================================

BACKEND_URL = "http://127.0.0.1:8001"


# ============================================================
# DASHBOARD DATA
# ============================================================

@st.cache_data(ttl=30)
def load_dashboard_stats():

    response = requests.get(
        f"{BACKEND_URL}/dashboard/stats",
        timeout=10
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError(
            "Backend returned an invalid dashboard response."
        )

    return data


# ============================================================
# DATA VALIDATION HELPERS
# ============================================================

def safe_number(value, default=0.0):

    try:

        if value is None or isinstance(value, bool):
            return default

        number = float(value)

        if not pd.notna(number):
            return default

        return number

    except (TypeError, ValueError, OverflowError):
        return default


def prepare_distribution_data(distribution):

    if not isinstance(distribution, list) or not distribution:
        return pd.DataFrame(
            columns=["condition", "count"]
        )

    df = pd.DataFrame(distribution)

    required_columns = {
        "condition",
        "count"
    }

    if not required_columns.issubset(df.columns):
        return pd.DataFrame(
            columns=["condition", "count"]
        )

    df = df[
        ["condition", "count"]
    ].copy()

    df["condition"] = (
        df["condition"]
        .fillna("Unknown category")
        .astype(str)
    )

    df["count"] = pd.to_numeric(
        df["count"],
        errors="coerce"
    )

    df = df[
        df["count"].notna()
        & (df["count"] >= 0)
    ]

    df = df.sort_values(
        "count",
        ascending=False
    )

    return df


def prepare_recent_analyses(recent_records):

    if not isinstance(recent_records, list) or not recent_records:
        return pd.DataFrame()

    valid_records = [
        record
        for record in recent_records
        if isinstance(record, dict)
    ]

    if not valid_records:
        return pd.DataFrame()

    df = pd.DataFrame(valid_records)

    display_columns = [
        "analysis_id",
        "patient_name",
        "predicted_disease",
        "confidence",
        "model_version",
        "created_at"
    ]

    available_columns = [
        column
        for column in display_columns
        if column in df.columns
    ]

    if not available_columns:
        return pd.DataFrame()

    df = df[available_columns].copy()

    if "confidence" in df.columns:

        df["confidence"] = pd.to_numeric(
            df["confidence"],
            errors="coerce"
        )

        df["confidence"] = df["confidence"].round(2)

    if "created_at" in df.columns:

        df["created_at"] = (
            df["created_at"]
            .fillna("Not available")
            .astype(str)
        )

    df = df.rename(
        columns={
            "analysis_id": "Analysis ID",
            "patient_name": "Patient",
            "predicted_disease": "AI Prediction",
            "confidence": "Confidence (%)",
            "model_version": "Model",
            "created_at": "Date"
        }
    )

    return df


# ============================================================
# DASHBOARD STYLING
# THEME-AWARE LIGHT AND DARK MODE
# ============================================================

st.markdown("""
<style>

/* ============================================================
   DASHBOARD WIDTH AND SPACING
============================================================ */

[data-testid="stMainBlockContainer"] {
    width: 100% !important;
    max-width: 100% !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
    padding-top: 2rem !important;
}


/* ============================================================
   METRIC CARDS - BASE STYLE
============================================================ */

[data-testid="stMetric"] {

    background: var(--secondary-background-color, #ffffff) !important;

    border: 1px solid var(--skinai-border, rgba(128,128,128,0.25)) !important;

    border-radius: 14px !important;

    padding: 17px 18px !important;

    min-height: 112px;

    height: 100%;

    box-shadow: 0 3px 12px rgba(0,0,0,0.05);

    overflow-wrap: anywhere;

    word-break: normal;

    transition: background 0.2s ease, border-color 0.2s ease;
}


/* ============================================================
   METRIC LABEL
============================================================ */

[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p,
[data-testid="stMetricLabel"] label {

    color: var(--text-color) !important;

    font-size: 14px !important;

    font-weight: 700 !important;

    line-height: 1.5 !important;

    white-space: normal !important;

    opacity: 1 !important;
}


/* ============================================================
   METRIC VALUE
============================================================ */

[data-testid="stMetricValue"],
[data-testid="stMetricValue"] div {

    color: var(--text-color) !important;

    font-size: clamp(22px, 2vw, 31px) !important;

    font-weight: 800 !important;

    line-height: 1.3 !important;

    overflow-wrap: anywhere;

    opacity: 1 !important;
}


/* ============================================================
   METRIC DELTA
============================================================ */

[data-testid="stMetricDelta"] {

    font-size: 12px !important;
}


/* ============================================================
   DARK THEME - HIGH CONTRAST
============================================================ */

html[data-theme="dark"] [data-testid="stMetric"],
[data-theme="dark"] [data-testid="stMetric"] {

    background: #202b3b !important;

    border: 1px solid #3b4a60 !important;

    box-shadow: 0 4px 15px rgba(0,0,0,0.25);
}

html[data-theme="dark"] [data-testid="stMetricLabel"],
html[data-theme="dark"] [data-testid="stMetricLabel"] p,
html[data-theme="dark"] [data-testid="stMetricLabel"] label,
[data-theme="dark"] [data-testid="stMetricLabel"],
[data-theme="dark"] [data-testid="stMetricLabel"] p {

    color: #e5edf7 !important;

    opacity: 1 !important;
}

html[data-theme="dark"] [data-testid="stMetricValue"],
html[data-theme="dark"] [data-testid="stMetricValue"] div,
[data-theme="dark"] [data-testid="stMetricValue"],
[data-theme="dark"] [data-testid="stMetricValue"] div {

    color: #ffffff !important;

    opacity: 1 !important;
}


/* ============================================================
   LIGHT THEME - HIGH CONTRAST
============================================================ */

html[data-theme="light"] [data-testid="stMetric"],
[data-theme="light"] [data-testid="stMetric"] {

    background: #ffffff !important;

    border: 1px solid #dbe3ed !important;

    box-shadow: 0 3px 12px rgba(0,0,0,0.05);
}

html[data-theme="light"] [data-testid="stMetricLabel"],
html[data-theme="light"] [data-testid="stMetricLabel"] p,
html[data-theme="light"] [data-testid="stMetricLabel"] label,
[data-theme="light"] [data-testid="stMetricLabel"],
[data-theme="light"] [data-testid="stMetricLabel"] p {

    color: #334155 !important;
}

html[data-theme="light"] [data-testid="stMetricValue"],
html[data-theme="light"] [data-testid="stMetricValue"] div,
[data-theme="light"] [data-testid="stMetricValue"],
[data-theme="light"] [data-testid="stMetricValue"] div {

    color: #111827 !important;
}


/* ============================================================
   PLATFORM OVERVIEW CARDS
============================================================ */

.info-card {

    background: var(--secondary-background-color, #ffffff);

    color: var(--text-color, #111827);

    padding: 23px;

    border-radius: 14px;

    border: 1px solid var(--skinai-border, rgba(128,128,128,0.25));

    min-height: 180px;

    height: 100%;

    box-shadow: 0 3px 12px rgba(0,0,0,0.06);

    margin-bottom: 15px;

    transition: transform 0.2s ease, box-shadow 0.2s ease;

    overflow-wrap: anywhere;
}

.info-card:hover {

    transform: translateY(-3px);

    box-shadow: 0 6px 18px rgba(0,0,0,0.10);
}

.card-icon {

    font-size: 30px;

    margin-bottom: 8px;
}

.card-title {

    font-size: 17px;

    font-weight: 750;

    color: var(--text-color, #111827) !important;

    margin-top: 8px;

    margin-bottom: 8px;

    line-height: 1.45;
}

.card-text {

    font-size: 14px;

    color: var(--text-color, #111827) !important;

    line-height: 1.65;

    margin-top: 7px;

    opacity: 0.9;
}


/* ============================================================
   WORKFLOW CARDS
============================================================ */

.workflow-step {

    background: var(--secondary-background-color, #ffffff);

    color: var(--text-color, #111827);

    border: 1px solid var(--skinai-border, rgba(128,128,128,0.25));

    border-radius: 13px;

    padding: 20px;

    min-height: 135px;

    height: 100%;

    box-shadow: 0 3px 12px rgba(0,0,0,0.05);

    transition: transform 0.2s ease, box-shadow 0.2s ease;

    overflow-wrap: anywhere;
}

.workflow-step:hover {

    transform: translateY(-3px);

    box-shadow: 0 6px 18px rgba(0,0,0,0.10);
}

.workflow-number {

    font-size: 23px;

    font-weight: 800;

    color: #3b82f6 !important;
}

.workflow-title {

    font-weight: 750;

    color: var(--text-color, #111827) !important;

    margin-top: 7px;

    line-height: 1.5;
}

.workflow-description {

    font-size: 13px;

    color: var(--text-color, #111827) !important;

    opacity: 0.85;

    margin-top: 7px;

    line-height: 1.5;
}


/* ============================================================
   DASHBOARD SECTION SPACING
============================================================ */

.dashboard-section {

    margin-top: 25px;

    margin-bottom: 18px;
}


/* ============================================================
   DATA TABLE
============================================================ */

[data-testid="stDataFrame"] {

    width: 100% !important;

    border-radius: 10px;

    overflow: hidden;
}


/* ============================================================
   RESPONSIVE DESIGN
============================================================ */

@media (max-width: 1100px) {

    [data-testid="stMainBlockContainer"] {

        padding-left: 1.5rem !important;

        padding-right: 1.5rem !important;
    }

    .info-card {

        min-height: 175px;

        padding: 18px;
    }
}

@media (max-width: 900px) {

    [data-testid="stMainBlockContainer"] {

        padding-left: 1rem !important;

        padding-right: 1rem !important;
    }

    .info-card {

        min-height: 155px;

        padding: 17px;
    }

    .workflow-step {

        padding: 16px;

        min-height: 125px;
    }

    [data-testid="stMetric"] {

        padding: 14px !important;

        min-height: 100px;
    }
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# MAIN HEADER
# ============================================================

page_header(
    "Welcome to SkinAI",
    "AI-powered skin disease analysis with Vision Transformer and Explainable AI"
)


# ============================================================
# LIVE DASHBOARD STATISTICS
# ============================================================

st.markdown("### 📊 Live Platform Statistics")

try:

    dashboard_data = load_dashboard_stats()

    if dashboard_data.get("status") != "success":

        st.warning(
            "Dashboard statistics are currently unavailable. "
            "Please check the backend response."
        )

    else:

        recent_records = dashboard_data.get(
            "recent_analyses", []
        )

        distribution = dashboard_data.get(
            "prediction_distribution", []
        )

        if not isinstance(recent_records, list):
            recent_records = []

        if not isinstance(distribution, list):
            distribution = []

        distribution_df = prepare_distribution_data(
            distribution
        )

        recent_df = prepare_recent_analyses(
            recent_records
        )

        # ----------------------------------------------------
        # AVERAGE CONFIDENCE
        # ----------------------------------------------------

        confidence_values = []

        for record in recent_records:

            if not isinstance(record, dict):
                continue

            confidence = safe_number(
                record.get("confidence"),
                default=None
            )

            if confidence is not None and 0 <= confidence <= 100:
                confidence_values.append(confidence)

        average_confidence = (
            sum(confidence_values) / len(confidence_values)
            if confidence_values else None
        )

        # ----------------------------------------------------
        # METRIC CARDS
        # ----------------------------------------------------

        metric1, metric2, metric3, metric4 = st.columns(
            4,
            gap="medium"
        )

        with metric1:

            st.metric(
                label="👤 Total Patients",
                value=safe_number(
                    dashboard_data.get("total_patients")
                )
            )

        with metric2:

            st.metric(
                label="🔬 Total Analyses",
                value=safe_number(
                    dashboard_data.get("total_analyses")
                )
            )

        with metric3:

            st.metric(
                label="📊 Prediction Categories",
                value=len(distribution_df)
            )

        with metric4:

            st.metric(
                label="🎯 Avg. Confidence",
                value=(
                    f"{average_confidence:.2f}%"
                    if average_confidence is not None
                    else "N/A"
                ),
                help=(
                    "Average confidence across the recent analysis "
                    "records returned by the backend. This is not "
                    "necessarily the average of all historical analyses."
                )
            )

        st.caption(
            "Statistics are retrieved from the SkinAI backend database. "
            "Average confidence uses the recent records returned by the API."
        )

        st.success("🟢 SkinAI Backend Connected")

        st.divider()

        # ----------------------------------------------------
        # PREDICTION DISTRIBUTION AND RECENT ANALYSES
        # ----------------------------------------------------

        chart_col, recent_col = st.columns(
            [1, 1.5],
            gap="large"
        )

        with chart_col:

            st.markdown("#### 📈 Prediction Distribution")

            if not distribution_df.empty:

                st.bar_chart(
                    distribution_df.set_index("condition")["count"],
                    use_container_width=True,
                    height=350
                )

                top_condition = distribution_df.iloc[0]

                st.info(
                    f"Most frequently recorded category: "
                    f"**{top_condition['condition']}** "
                    f"({top_condition['count']:g} records)"
                )

                st.caption(
                    "Counts represent recorded AI prediction categories, "
                    "not confirmed disease diagnoses."
                )

            else:

                st.info(
                    "No valid prediction distribution records are available yet."
                )

        # ----------------------------------------------------
        # RECENT ANALYSES
        # ----------------------------------------------------

        with recent_col:

            st.markdown("#### 📋 Recent Analyses")

            if not recent_df.empty:

                column_config = {}

                if "Confidence (%)" in recent_df.columns:

                    column_config["Confidence (%)"] = (
                        st.column_config.NumberColumn(
                            "Confidence (%)",
                            format="%.2f%%"
                        )
                    )

                if "Analysis ID" in recent_df.columns:

                    column_config["Analysis ID"] = (
                        st.column_config.NumberColumn(
                            "Analysis ID",
                            format="%d"
                        )
                    )

                st.dataframe(
                    recent_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config=column_config
                )

                st.caption(
                    f"Showing {len(recent_df)} recent records "
                    "returned by the backend."
                )

            else:

                st.info(
                    "No recent analysis records are available yet."
                )

        # ----------------------------------------------------
        # REFRESH DASHBOARD BUTTON
        # ----------------------------------------------------

        st.divider()

        if st.button(
            "🔄 Refresh Dashboard Data",
            key="refresh_dashboard",
            use_container_width=True,
            help="Fetch the latest statistics from the SkinAI backend."
        ):

            load_dashboard_stats.clear()

            st.rerun()


except requests.exceptions.ConnectionError:

    st.warning(
        "SkinAI backend is offline. "
        "Please start the FastAPI backend."
    )

except requests.exceptions.Timeout:

    st.warning(
        "The SkinAI backend took too long to respond. "
        "Please try refreshing the dashboard."
    )

except requests.exceptions.RequestException as error:

    st.error(
        f"Could not load dashboard statistics: {error}"
    )

except (ValueError, KeyError, TypeError) as error:

    st.error(
        f"Dashboard data format error: {error}"
    )


# ============================================================
# PLATFORM OVERVIEW
# ============================================================

st.markdown("### 🏥 Platform Overview")

col1, col2, col3, col4 = st.columns(
    4,
    gap="medium"
)

with col1:

    st.markdown("""
    <div class="info-card">
        <div class="card-icon">👤</div>
        <div class="card-title">Patient Management</div>
        <div class="card-text">
            Register patients and maintain their
            analysis information.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:

    st.markdown("""
    <div class="info-card">
        <div class="card-icon">🔬</div>
        <div class="card-title">AI Analysis</div>
        <div class="card-text">
            Analyze skin images using a trained
            Vision Transformer model.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:

    st.markdown("""
    <div class="info-card">
        <div class="card-icon">🧠</div>
        <div class="card-title">Explainable AI</div>
        <div class="card-text">
            Visualize the image regions that influenced
            the AI prediction.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col4:

    st.markdown("""
    <div class="info-card">
        <div class="card-icon">📄</div>
        <div class="card-title">Medical Reports</div>
        <div class="card-text">
            Generate structured analysis reports
            for professional review.
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# SKINAI WORKFLOW
# ============================================================

st.markdown("### 🔄 SkinAI Workflow")

st.caption(
    "Follow the complete analysis process from patient registration "
    "to report generation."
)

workflow1, workflow2, workflow3 = st.columns(
    3,
    gap="medium"
)

with workflow1:

    st.markdown("""
    <div class="workflow-step">
        <div class="workflow-number">01</div>
        <div class="workflow-title">👤 Patient Registration</div>
        <div class="workflow-description">
            Register patient information.
        </div>
    </div>
    """, unsafe_allow_html=True)

with workflow2:

    st.markdown("""
    <div class="workflow-step">
        <div class="workflow-number">02</div>
        <div class="workflow-title">📷 Image Upload</div>
        <div class="workflow-description">
            Upload the patient's skin image.
        </div>
    </div>
    """, unsafe_allow_html=True)

with workflow3:

    st.markdown("""
    <div class="workflow-step">
        <div class="workflow-number">03</div>
        <div class="workflow-title">🔬 AI Analysis</div>
        <div class="workflow-description">
            Run the Vision Transformer model.
        </div>
    </div>
    """, unsafe_allow_html=True)

st.write("")

workflow4, workflow5, workflow6 = st.columns(
    3,
    gap="medium"
)

with workflow4:

    st.markdown("""
    <div class="workflow-step">
        <div class="workflow-number">04</div>
        <div class="workflow-title">🧠 Explainable AI</div>
        <div class="workflow-description">
            View the AI attention heatmap.
        </div>
    </div>
    """, unsafe_allow_html=True)

with workflow5:

    st.markdown("""
    <div class="workflow-step">
        <div class="workflow-number">05</div>
        <div class="workflow-title">💬 Medical Assistant</div>
        <div class="workflow-description">
            Ask educational questions about skin conditions.
        </div>
    </div>
    """, unsafe_allow_html=True)

with workflow6:

    st.markdown("""
    <div class="workflow-step">
        <div class="workflow-number">06</div>
        <div class="workflow-title">📄 Report Generation</div>
        <div class="workflow-description">
            Generate the analysis report for professional review.
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# QUICK ACTIONS
# ============================================================

st.divider()

st.markdown("### ⚡ Quick Actions")

qa1, qa2, qa3 = st.columns(
    3,
    gap="medium"
)

with qa1:

    if st.button(
        "👤 Register Patient",
        use_container_width=True
    ):

        st.switch_page("pages/patients.py")

with qa2:

    if st.button(
        "🔬 Start Analysis",
        use_container_width=True
    ):

        st.switch_page("pages/analysis.py")

with qa3:

    if st.button(
        "📋 View History",
        use_container_width=True
    ):

        st.switch_page("pages/history.py")


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
