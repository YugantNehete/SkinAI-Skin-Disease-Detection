
import streamlit as st
import requests
from pathlib import Path
from datetime import datetime
import json


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_URL = "http://127.0.0.1:8001"

MODEL_FILE = (
    PROJECT_ROOT
    / "models"
    / "trained"
    / "skinai_vit_best.pth"
)

MAPPING_FILE = (
    PROJECT_ROOT
    / "models"
    / "trained"
    / "class_mapping.json"
)

DATABASE_FILE = PROJECT_ROOT / "skinai.db"

XAI_FOLDER = PROJECT_ROOT / "data" / "xai"

REPORT_FOLDER = PROJECT_ROOT / "data" / "reports"

REPORT_GENERATOR = (
    PROJECT_ROOT
    / "app"
    / "reports"
    / "report_generator.py"
)

DATASET_FOLDER = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "HAM10000"
)

PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"

METADATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "ham10000_metadata_2026-09-18.csv"
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="System | SkinAI",
    page_icon="⚙️",
    layout="wide"
)


# ============================================================
# SHARED STYLING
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
# HELPER FUNCTIONS
# ============================================================

def safe_file_exists(path):
    try:
        return Path(path).is_file()
    except (OSError, TypeError, ValueError):
        return False


def safe_folder_exists(path):
    try:
        return Path(path).is_dir()
    except (OSError, TypeError, ValueError):
        return False


def safe_file_size(path):
    try:
        return Path(path).stat().st_size
    except (OSError, TypeError, ValueError):
        return 0


def safe_folder_files(folder, patterns):
    files = []

    try:
        folder = Path(folder)

        if not folder.is_dir():
            return files

        for pattern in patterns:
            files.extend(folder.glob(pattern))

    except (OSError, TypeError, ValueError):
        return []

    return list(set(files))


def format_file_size(size):
    if size >= 1024 * 1024:
        return f"{size / (1024 * 1024):.2f} MB"

    if size >= 1024:
        return f"{size / 1024:.2f} KB"

    return f"{size} bytes"


def safe_health_response(response):
    try:
        data = response.json()

        if isinstance(data, dict):
            return data

        return {}

    except (ValueError, TypeError):
        return {}


def get_database_health(data):
    if not isinstance(data, dict):
        return None

    database_value = data.get(
        "database",
        data.get(
            "database_status",
            data.get("db_status")
        )
    )

    if isinstance(database_value, dict):
        database_value = database_value.get(
            "status",
            database_value.get("message")
        )

    return database_value


def is_database_healthy(value):
    if isinstance(value, bool):
        return value

    if value is None:
        return False

    return str(value).strip().lower() in {
        "connected",
        "online",
        "healthy",
        "true",
        "ok"
    }


def check_backend():
    """
    Checks the backend using its health endpoints.

    The primary SkinAI endpoint is /health.
    /api/health is retained as a fallback.
    """

    endpoints = [
        "/health",
        "/api/health"
    ]

    last_error = None

    for endpoint in endpoints:

        try:
            response = requests.get(
                f"{BACKEND_URL}{endpoint}",
                timeout=5
            )

            if response.status_code == 200:

                return {
                    "online": True,
                    "endpoint": endpoint,
                    "data": safe_health_response(response),
                    "error": None
                }

            last_error = f"HTTP {response.status_code}"

        except requests.exceptions.Timeout:
            last_error = "Backend request timed out."

        except requests.exceptions.ConnectionError:
            last_error = "Could not connect to the backend."

        except requests.exceptions.RequestException as error:
            last_error = str(error)

    return {
        "online": False,
        "endpoint": None,
        "data": {},
        "error": last_error or "Backend is unavailable."
    }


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

if "system_status_last_refresh" not in st.session_state:
    st.session_state["system_status_last_refresh"] = None

refresh_clicked = st.button(
    "🔄 Refresh System Status",
    use_container_width=True,
    type="primary",
    key="refresh_system_status"
)

if refresh_clicked:

    st.session_state["system_status_last_refresh"] = datetime.now()

    st.toast(
        "System status refreshed!",
        icon="✅"
    )

    st.rerun()


# ============================================================
# BACKEND STATUS
# ============================================================

st.divider()
st.markdown("### 1. Backend Services")

backend_status = check_backend()

backend_online = backend_status["online"]
health_data = backend_status["data"]
health_endpoint = backend_status["endpoint"]
backend_error = backend_status["error"]

col1, col2 = st.columns(2)

with col1:

    if backend_online:

        st.success("🟢 FastAPI Backend — Online")

        st.caption(
            f"Health endpoint: {health_endpoint}"
        )

    else:

        st.error("🔴 FastAPI Backend — Offline")

        st.caption(
            backend_error or "Could not connect."
        )

with col2:

    st.info(f"API: {BACKEND_URL}")


# Backend-reported database connection

database_health = get_database_health(health_data)

if database_health is not None:

    if is_database_healthy(database_health):

        st.success(
            "🟢 Backend Database Connection — Healthy"
        )

    else:

        st.warning(
            f"🟡 Backend Database Status — {database_health}"
        )


# ============================================================
# DATABASE STATUS
# ============================================================

st.divider()
st.markdown("### 2. Database")

if safe_file_exists(DATABASE_FILE):

    database_size = safe_file_size(DATABASE_FILE)

    st.success(
        f"🟢 SQLite Database — Available "
        f"({format_file_size(database_size)})"
    )

    try:

        modified_time = datetime.fromtimestamp(
            DATABASE_FILE.stat().st_mtime
        )

        st.caption(
            "Last modified: "
            f"{modified_time.strftime('%d-%m-%Y %I:%M:%S %p')}"
        )

    except (OSError, ValueError):
        st.caption("Database modification time unavailable.")

else:

    st.warning(
        "🟡 SQLite Database file was not found at the expected location."
    )

    st.caption(
        "Expected location: skinai.db in the project root."
    )


# ============================================================
# AI MODEL STATUS
# ============================================================

st.divider()
st.markdown("### 3. AI Model")

col1, col2 = st.columns(2)

with col1:

    if safe_file_exists(MODEL_FILE):

        model_size = safe_file_size(MODEL_FILE)

        st.success(
            "🟢 Vision Transformer — Model Available"
        )

        st.caption(
            f"Model size: {format_file_size(model_size)}"
        )

    else:

        st.error(
            "🔴 Vision Transformer — Model Missing"
        )

with col2:

    if safe_file_exists(MAPPING_FILE):

        st.success(
            "🟢 Class Mapping — Available"
        )

        try:

            with open(MAPPING_FILE, "r", encoding="utf-8") as file:
                class_mapping = json.load(file)

            if isinstance(class_mapping, dict):
                st.caption(
                    f"Configured mapping entries: {len(class_mapping)}"
                )

        except (OSError, ValueError, TypeError):
            st.warning(
                "Class mapping file exists but could not be read."
            )

    else:

        st.error(
            "🔴 Class Mapping — Missing"
        )


# ============================================================
# XAI STATUS
# ============================================================

st.divider()
st.markdown("### 4. Explainable AI")

if safe_folder_exists(XAI_FOLDER):

    heatmaps = safe_folder_files(
        XAI_FOLDER,
        [
            "*_heatmap.jpg",
            "*_heatmap.jpeg",
            "*_heatmap.png"
        ]
    )

    st.success(
        "🟢 XAI / Grad-CAM Output Directory — Available"
    )

    st.caption(
        f"Generated heatmaps found: {len(heatmaps)}"
    )

else:

    st.info(
        "ℹ️ XAI output directory has not been created yet. "
        "It may be created when the first explanation is generated."
    )


# ============================================================
# DATASET STATUS
# ============================================================

st.divider()
st.markdown("### 5. Dataset")

col1, col2 = st.columns(2)

with col1:

    if safe_folder_exists(DATASET_FOLDER):

        st.success(
            "🟢 HAM10000 Raw Dataset — Available"
        )

    else:

        st.info(
            "ℹ️ HAM10000 raw dataset folder was not found "
            "at the expected location."
        )

with col2:

    if safe_folder_exists(PROCESSED_FOLDER):

        train_file = PROCESSED_FOLDER / "train.csv"
        validation_file = PROCESSED_FOLDER / "validation.csv"
        test_file = PROCESSED_FOLDER / "test.csv"

        available_files = sum([
            safe_file_exists(train_file),
            safe_file_exists(validation_file),
            safe_file_exists(test_file)
        ])

        st.success(
            f"🟢 Processed Dataset Folder — Available"
        )

        st.caption(
            f"Train / Validation / Test files: "
            f"{available_files}/3 available"
        )

    else:

        st.info(
            "ℹ️ Processed dataset folder was not found."
        )


if safe_file_exists(METADATA_FILE):

    st.caption(
        "HAM10000 metadata file: Available"
    )

elif safe_folder_exists(PROCESSED_FOLDER):

    st.caption(
        "HAM10000 metadata file was not found at the configured path."
    )


# ============================================================
# REPORT SYSTEM
# ============================================================

st.divider()
st.markdown("### 6. Report Generator")

col1, col2 = st.columns(2)

with col1:

    if safe_file_exists(REPORT_GENERATOR):

        st.success(
            "🟢 PDF Report Generator — Available"
        )

    else:

        st.error(
            "🔴 PDF Report Generator — Missing"
        )

with col2:

    if safe_folder_exists(REPORT_FOLDER):

        reports = safe_folder_files(
            REPORT_FOLDER,
            ["*.pdf"]
        )

        st.success(
            "🟢 Reports Directory — Available"
        )

        st.caption(
            f"Generated PDF reports: {len(reports)}"
        )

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
    ["Service", "Method", "Endpoint"],
    ["Health Check", "GET", "/health"],
    ["Patient Registration", "POST", "/patients"],
    ["Image Analysis", "POST", "/upload-image"],
    ["Patient History", "GET", "/patients/{patient_id}/history"],
    ["Dashboard Statistics", "GET", "/dashboard/stats"],
    ["Medical Assistant", "POST", "/chatbot"]
]

st.table(api_data)


# ============================================================
# MODEL INFORMATION
# ============================================================

st.divider()
st.markdown("### 8. Model Information")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Architecture",
        "ViT-B/16"
    )

with col2:
    st.metric(
        "Input Size",
        "224 × 224"
    )

with col3:
    st.metric(
        "Classes",
        "8"
    )


# ============================================================
# PLATFORM STATUS
# ============================================================

st.divider()
st.markdown("### 9. Platform Summary")

model_available = safe_file_exists(MODEL_FILE)
mapping_available = safe_file_exists(MAPPING_FILE)

if backend_online and model_available and mapping_available:

    st.success(
        "🟢 SkinAI core components are available. "
        "The backend, trained model, and class mapping were found."
    )

elif not backend_online:

    st.warning(
        "🟡 FastAPI backend is unavailable. "
        "Start the backend to use the analysis services."
    )

elif not model_available or not mapping_available:

    st.warning(
        "🟡 Backend is available, but the trained AI model "
        "or class mapping could not be found."
    )

else:

    st.info(
        "ℹ️ Check the individual component statuses above."
    )

st.caption(
    "File availability does not guarantee that every component "
    "has loaded successfully or is functioning correctly."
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
        "Last manual refresh: "
        f"{last_refresh.strftime('%d-%m-%Y %I:%M:%S %p')}"
    )

st.caption(
    "Status checked: "
    f"{datetime.now().strftime('%d-%m-%Y %I:%M:%S %p')}"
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
