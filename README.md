# SkinAI – AI-Powered Skin Disease Detection

An AI-powered skin lesion analysis platform built with **Vision Transformer (ViT-B/16)**, **Explainable AI**, FastAPI, and Streamlit.

SkinAI is a final-year Artificial Intelligence and Data Science engineering project designed to demonstrate an end-to-end AI-assisted skin health application.

## Overview

SkinAI analyzes uploaded skin lesion images using a trained deep learning model and presents AI-generated predictions with confidence scores, visual explanations, and supporting medical information.

## Key Features

- **Skin Disease Classification:** Vision Transformer (ViT-B/16) model with eight skin lesion categories.
- **Explainable AI:** Grad-CAM heatmaps to visualize image regions influencing predictions.
- **Patient Management:** Patient registration and analysis history.
- **Medical Information Assistant:** Knowledge-based information about symptoms, care, and prevention.
- **Weather & Skin Health:** Climate-related skin health information.
- **Population Health Analytics:** Aggregated analysis records and trend visualizations.
- **PDF Medical Reports:** Downloadable reports with prediction probabilities.
- **Dashboard:** Analysis statistics and system monitoring.
- **REST API:** FastAPI backend with interactive API documentation.

## Technology Stack

| Area | Technology |
|---|---|
| Language | Python |
| Deep Learning | PyTorch |
| Model | Vision Transformer (ViT-B/16) |
| Explainable AI | Grad-CAM |
| Backend | FastAPI |
| Frontend | Streamlit |
| Database | SQLite |
| Data Processing | Pandas, NumPy |
| Visualization | Plotly |
| Image Processing | Pillow, OpenCV |
| PDF Generation | ReportLab |

## Project Structure

```text
SkinAI/
├── app/
│   ├── backend/
│   ├── chatbot/
│   ├── frontend/
│   │   └── pages/
│   ├── models/
│   ├── preprocessing/
│   ├── reports/
│   └── xai/
├── models/
│   └── trained/
│       └── class_mapping.json
├── .streamlit/
├── requirements.txt
├── test_report.py
├── README.md
└── .gitignore
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YugantNehete/SkinAI-Skin-Disease-Detection.git
cd SkinAI-Skin-Disease-Detection
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows:

```bash
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

## Trained Model Setup

The trained model weights are not included in this public repository.

Expected model location:

```text
models/trained/skinai_vit_best.pth
```

The class mapping file is included. A compatible trained model file must be placed at the expected location before using prediction features.

## Run the Application

### Start the backend

```bash
python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8001
```

### Start the frontend

Open another terminal, activate the virtual environment, and run:

```bash
streamlit run app/frontend/streamlit_app.py
```

### Application URLs

| Service | URL |
|---|---|
| Streamlit Frontend | http://localhost:8501 |
| FastAPI Backend | http://127.0.0.1:8001 |
| API Documentation | http://127.0.0.1:8001/docs |

## Dataset

The project was developed using the HAM10000 skin lesion image dataset.

Dataset images and metadata are not included in this repository. Obtain the dataset from its original distribution source and review its applicable license and usage conditions before using or redistributing it.

## Medical Disclaimer

SkinAI is an educational and research-oriented AI-assisted application. Its predictions are not confirmed medical diagnoses and must not replace professional medical examination, clinical judgment, or treatment.

Always consult a qualified dermatologist or healthcare professional for medical advice.

## Privacy

Patient records, uploaded images, local databases, generated reports, and other private application data are excluded from this public repository.

## Author

**Yugant Nehete**

Final-Year Engineering Project  
Artificial Intelligence and Data Science

---

If you find this project interesting, feel free to explore the repository and its implementation.