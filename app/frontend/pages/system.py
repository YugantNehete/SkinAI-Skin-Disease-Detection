
import streamlit as st
import requests
from pathlib import Path
from datetime import datetime

from app.frontend.style import (
    apply_skinai_style,
    sidebar_navigation,
    page_header,
    medical_disclaimer,
    footer
)


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_URL = "http://127.0.0.1:8001"


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="System | SkinAI",
    page_icon="⚙️",
    layout="wide"
)

apply_skinai_style()
sidebar_navigation()


# ============================================================
# PAGE HEADER
# ============================================================

page_header(
    "⚙️ System Status",
    "Monitor the status and configuration of the SkinAI platform."
)


# ============================================================
# REFRESH SYSTEM STATUS
# ============================================================

refresh_clicked = st.button(
    "🔄 Refresh System Status",
    use_container_width=True,
    type="primary",
    key="refresh_system_status"
)

if refresh_clicked:
    st.session_state["system_status_last_refresh"] = datetime.now()
    st.toast("System status refreshed!", icon="✅")


# ============================================================
# BACKEND STATUS
# ============================================================

st.markdown("### 1. Backend Services")

backend_online = False
health_data = {}
health_endpoint = None
backend_error = None

# Try the project's API health endpoint first.
# Fall back to /health if it is not available.

for endpoint in ["/api/health", "/health"]:

    try:
        response = requests.get(
            f"{BACKEND_URL}{endpoint}",
            timeout=5
        )

        if response.status_code == 200:
            backend_online = True
            health_endpoint = endpoint

            try:
                health_data = response.json()
            except (ValueError, TypeError):
                health_data = {}

            break

        backend_error = f"HTTP {response.status_code}"

    except requests.exceptions.RequestException as error:
        backend_error = str(error)


col1, col2 = st.columns(2)

with col1:

    if backend_online:
        st.success("🟢 FastAPI Backend — Online")
        st.caption(f"Health endpoint: {health_endpoint}")
    else:
        st.error("🔴 FastAPI Backend — Offline")
        st.caption(backend_error or "Could not connect.")

with col2:
    st.info(f"API: {BACKEND_URL}")


# Display database health reported by the backend, if available.

if health_data:

    database_health = health_data.get(
        "database",
        health_data.get("database_status")
    )

    if database_health is not None:

        database_text = str(database_health).lower()

        if database_text in ["connected", "online", "healthy", "true"]:
            st.success("🟢 Backend Database Connection — Healthy")
        else:
            st.warning(
                f"🟡 Backend Database Status — {database_health}"
            )


# ============================================================
# DATABASE STATUS
# ============================================================

st.divider()
st.markdown("### 2. Database")

database_file = PROJECT_ROOT / "skinai.db"

if database_file.exists():

    database_size = database_file.stat().st_size

    st.success(
        f"🟢 SQLite Database — Available "
        f"({database_size / 1024:.1f} KB)"
    )

    modified_time = datetime.fromtimestamp(
        database_file.stat().st_mtime
    )

    st.caption(
        f"Last modified: {modified_time.strftime('%d-%m-%Y %I:%M:%S %p')}"
    )

else:

    st.warning("🟡 SQLite Database file was not found.")


# ============================================================
# AI MODEL STATUS
# ============================================================

st.divider()
st.markdown("### 3. AI Model")

model_file = (
    PROJECT_ROOT
    / "models"
    / "trained"
    / "skinai_vit_best.pth"
)

mapping_file = (
    PROJECT_ROOT
    / "models"
    / "trained"
    / "class_mapping.json"
)

col1, col2 = st.columns(2)

with col1:

    if model_file.exists():

        model_size = model_file.stat().st_size

        st.success(
            "🟢 Vision Transformer — Model Available"
        )

        st.caption(
            f"Model size: {model_size / (1024 * 1024):.2f} MB"
        )

    else:

        st.error("🔴 Vision Transformer — Model Missing")

with col2:

    if mapping_file.exists():
        st.success("🟢 Class Mapping — Available")
    else:
        st.error("🔴 Class Mapping — Missing")


# ============================================================
# XAI STATUS
# ============================================================

st.divider()
st.markdown("### 4. Explainable AI")

xai_folder = PROJECT_ROOT / "data" / "xai"

if xai_folder.exists():

    heatmaps = list(xai_folder.glob("*_heatmap.jpg"))

    st.success("🟢 XAI / Grad-CAM — Available")
    st.caption(f"Generated heatmaps: {len(heatmaps)}")

else:

    st.warning(
        "🟡 XAI output directory has not been created yet."
    )


# ============================================================
# DATASET STATUS
# ============================================================

st.divider()
st.markdown("### 5. Dataset")

dataset_folder = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "HAM10000"
)

processed_folder = PROJECT_ROOT / "data" / "processed"

col1, col2 = st.columns(2)

with col1:

    if dataset_folder.exists():
        st.success("🟢 HAM10000 Dataset — Available")
    else:
        st.warning("🟡 Raw Dataset — Not Found")

with col2:

    if processed_folder.exists():

        train_file = processed_folder / "train.csv"
        validation_file = processed_folder / "validation.csv"
        test_file = processed_folder / "test.csv"

        available_files = sum([
            train_file.exists(),
            validation_file.exists(),
            test_file.exists()
        ])

        st.success(
            f"🟢 Processed Dataset — {available_files}/3 files available"
        )

    else:

        st.warning("🟡 Processed Dataset — Not Found")


# ============================================================
# REPORT SYSTEM
# ============================================================

st.divider()
st.markdown("### 6. Report Generator")

report_directory = PROJECT_ROOT / "data" / "reports"

report_generator = (
    PROJECT_ROOT
    / "app"
    / "reports"
    / "report_generator.py"
)

col1, col2 = st.columns(2)

with col1:

    if report_generator.exists():
        st.success("🟢 PDF Report Generator — Available")
    else:
        st.error("🔴 PDF Report Generator — Missing")

with col2:

    if report_directory.exists():

        reports = list(report_directory.glob("*.pdf"))

        st.success("🟢 Reports Directory — Available")
        st.caption(f"Generated reports: {len(reports)}")

    else:

        st.info(
            "ℹ️ Reports directory will be created "
            "when the first report is generated."
        )


# ============================================================
# API INFORMATION
# ============================================================

st.divider()
st.markdown("### 7. API Configuration")

api_data = [
    ["Service", "Endpoint"],
    ["Health Check", "GET /api/health or /health"],
    ["Patient Registration", "POST /patients"],
    ["Image Analysis", "POST /upload-image"],
    ["Patient History", "GET /patients/{patient_id}/history"],
    ["Medical Assistant", "POST /chatbot"],
]

st.table(api_data)


# ============================================================
# MODEL INFORMATION
# ============================================================

st.divider()
st.markdown("### 8. Model Information")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Architecture", "ViT-B/16")

with col2:
    st.metric("Input Size", "224 × 224")

with col3:
    st.metric("Classes", "8")


# ============================================================
# PLATFORM STATUS
# ============================================================

st.divider()
st.markdown("### 9. Platform Summary")

if backend_online and model_file.exists() and mapping_file.exists():

    st.success(
        "🟢 SkinAI core platform is ready for analysis."
    )

elif not backend_online:

    st.warning(
        "🟡 Start the FastAPI backend to use "
        "the analysis services."
    )

else:

    st.warning(
        "🟡 The backend is available, but the trained "
        "AI model or class mapping could not be found."
    )


# ============================================================
# LAST REFRESH TIME
# ============================================================

st.divider()

last_refresh = st.session_state.get(
    "system_status_last_refresh"
)

if last_refresh:

    st.caption(
        f"Last manual refresh: "
        f"{last_refresh.strftime('%d-%m-%Y %I:%M:%S %p')}"
    )

st.caption(
    f"Status checked: {datetime.now().strftime('%d-%m-%Y %I:%M:%S %p')}"
)


# ============================================================
# MEDICAL DISCLAIMER
# ============================================================

st.divider()
medical_disclaimer()


# ============================================================
# FOOTER
# ============================================================

footer()
