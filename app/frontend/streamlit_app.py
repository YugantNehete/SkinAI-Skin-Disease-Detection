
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

    return response.json()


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
   PLATFORM OVERVIEW CARDS
============================================================ */

.info-card {

    background: var(--secondary-background-color, #ffffff);

    color: var(--text-color, #111827);

    padding: 23px;

    border-radius: 14px;

    border: 1px solid var(--skinai-border, rgba(128,128,128,0.25));

    min-height: 175px;

    height: 100%;

    box-shadow: 0 3px 12px rgba(0,0,0,0.06);

    margin-bottom: 15px;

    transition: transform 0.2s ease, box-shadow 0.2s ease;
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

    font-size: 18px;

    font-weight: 750;

    color: var(--text-color, #111827) !important;

    margin-top: 8px;

    margin-bottom: 8px;

    line-height: 1.4;
}

.card-text {

    font-size: 14px;

    color: var(--text-color, #111827) !important;

    opacity: 0.78;

    line-height: 1.65;

    margin-top: 7px;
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

    min-height: 125px;

    height: 100%;

    box-shadow: 0 3px 12px rgba(0,0,0,0.05);

    transition: transform 0.2s ease, box-shadow 0.2s ease;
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

    opacity: 0.75;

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
   RESPONSIVE DESIGN
============================================================ */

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
            "Dashboard statistics are currently unavailable."
        )

    else:

        recent_records = dashboard_data.get(
            "recent_analyses", []
        )

        distribution = dashboard_data.get(
            "prediction_distribution", []
        )

        # ----------------------------------------------------
        # AVERAGE CONFIDENCE
        # ----------------------------------------------------

        confidence_values = [
            float(record["confidence"])
            for record in recent_records
            if record.get("confidence") is not None
        ]

        average_confidence = (
            sum(confidence_values) / len(confidence_values)
            if confidence_values else 0
        )

        # ----------------------------------------------------
        # METRIC CARDS
        # ----------------------------------------------------

        metric1, metric2, metric3, metric4 = st.columns(4)

        with metric1:

            st.metric(
                "👤 Total Patients",
                dashboard_data.get("total_patients", 0)
            )

        with metric2:

            st.metric(
                "🔬 Total Analyses",
                dashboard_data.get("total_analyses", 0)
            )

        with metric3:

            st.metric(
                "📊 Prediction Categories",
                len(distribution)
            )

        with metric4:

            st.metric(
                "🎯 Avg. Confidence",
                f"{average_confidence:.2f}%",
                help="Average confidence across recent records returned by the API."
            )

        st.success("🟢 SkinAI Backend Connected")

        st.divider()

        # ----------------------------------------------------
        # PREDICTION DISTRIBUTION AND RECENT ANALYSES
        # ----------------------------------------------------

        chart_col, recent_col = st.columns([1, 1.5])

        # ----------------------------------------------------
        # PREDICTION DISTRIBUTION
        # ----------------------------------------------------

        with chart_col:

            st.markdown("#### 📈 Prediction Distribution")

            if distribution:

                distribution_df = pd.DataFrame(distribution)

                required = {"condition", "count"}

                if required.issubset(distribution_df.columns):

                    distribution_df["count"] = pd.to_numeric(
                        distribution_df["count"],
                        errors="coerce"
                    ).fillna(0)

                    distribution_df = distribution_df.sort_values(
                        "count",
                        ascending=False
                    )

                    st.bar_chart(
                        distribution_df.set_index("condition")["count"],
                        use_container_width=True
                    )

                    if not distribution_df.empty:

                        top_condition = distribution_df.iloc[0]

                        st.info(
                            f"Most frequently recorded category: "
                            f"**{top_condition['condition']}** "
                            f"({int(top_condition['count'])} records)"
                        )

                else:

                    st.warning(
                        "Prediction distribution data has an unexpected format."
                    )

            else:

                st.info(
                    "No prediction records are available yet."
                )

        # ----------------------------------------------------
        # RECENT ANALYSES
        # ----------------------------------------------------

        with recent_col:

            st.markdown("#### 📋 Recent Analyses")

            if recent_records:

                recent_df = pd.DataFrame(recent_records)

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
                    if column in recent_df.columns
                ]

                recent_df = recent_df[available_columns]

                recent_df = recent_df.rename(
                    columns={
                        "analysis_id": "Analysis ID",
                        "patient_name": "Patient",
                        "predicted_disease": "AI Prediction",
                        "confidence": "Confidence (%)",
                        "model_version": "Model",
                        "created_at": "Date"
                    }
                )

                st.dataframe(
                    recent_df,
                    use_container_width=True,
                    hide_index=True
                )

                st.caption(
                    f"Showing {len(recent_records)} recent records returned by the backend."
                )

            else:

                st.info(
                    "No analyses have been recorded yet."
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
        "SkinAI backend is offline. Please start the FastAPI backend."
    )

except requests.exceptions.Timeout:

    st.warning(
        "The SkinAI backend took too long to respond."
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

col1, col2, col3, col4 = st.columns(4)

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
            Visualize the regions that influenced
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

workflow1, workflow2, workflow3 = st.columns(3)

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

workflow4, workflow5, workflow6 = st.columns(3)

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
            Ask questions about the analysis.
        </div>
    </div>
    """, unsafe_allow_html=True)

with workflow6:

    st.markdown("""
    <div class="workflow-step">
        <div class="workflow-number">06</div>
        <div class="workflow-title">📄 Report Generation</div>
        <div class="workflow-description">
            Generate the analysis report.
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# QUICK ACTIONS
# ============================================================

st.divider()

st.markdown("### ⚡ Quick Actions")

qa1, qa2, qa3 = st.columns(3)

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
