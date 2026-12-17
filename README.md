\# SkinAI – AI-Powered Skin Disease Detection



SkinAI is an AI-powered skin disease detection platform developed as a final-year engineering project in Artificial Intelligence and Data Science.



It uses a Vision Transformer (ViT) deep learning model to analyze skin lesion images and provide AI-generated predictions, explainability visualizations, and supporting medical information.



\## Features



\- \*\*AI Skin Disease Classification:\*\* Vision Transformer (ViT-B/16) based image classification across eight skin lesion categories.

\- \*\*Explainable AI:\*\* Grad-CAM heatmaps to help visualize image regions influencing predictions.

\- \*\*Patient Management:\*\* Register patients and maintain analysis history.

\- \*\*Medical Information Assistant:\*\* Knowledge-based information about skin conditions, symptoms, care, and prevention.

\- \*\*Weather \& Skin Health:\*\* Climate-related skin health information.

\- \*\*Population Health Analytics:\*\* Explore aggregated analysis records and trends.

\- \*\*PDF Medical Reports:\*\* Generate downloadable reports containing prediction results and class probabilities.

\- \*\*Dashboard:\*\* View system statistics and analysis summaries.

\- \*\*REST API:\*\* FastAPI backend integrated with a Streamlit frontend.



\## Technology Stack



| Component | Technology |

|---|---|

| Programming Language | Python |

| Deep Learning | PyTorch |

| AI Architecture | Vision Transformer (ViT-B/16) |

| Explainable AI | Grad-CAM |

| Backend | FastAPI |

| Frontend | Streamlit |

| Database | SQLite |

| Data Processing | Pandas, NumPy |

| Visualization | Plotly |

| Image Processing | Pillow, OpenCV |

| PDF Reports | ReportLab |



\## Project Structure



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

│       └── class\_mapping.json

├── .streamlit/

├── requirements.txt

├── test\_report.py

├── .gitignore

└── README.md

```



\## Installation



\### 1. Clone the repository



```bash

git clone https://github.com/YugantNehete/SkinAI-Skin-Disease-Detection.git

cd SkinAI-Skin-Disease-Detection

```



\### 2. Create a virtual environment



```bash

python -m venv .venv

```



\### 3. Activate the environment



Windows:



```bash

.venv\\Scripts\\activate

```



\### 4. Install dependencies



```bash

pip install -r requirements.txt

```



\## Model Setup



The trained model weights are not currently included in this public repository.



The model file is expected at:



```text

models/trained/skinai\_vit\_best.pth

```



The class mapping file is included in the repository.



Place the compatible trained model weights at the expected location before running prediction features.



\## Running the Application



Start the FastAPI backend:



```bash

python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8001

```



Open a second terminal, activate the virtual environment, and start Streamlit:



```bash

streamlit run app/frontend/streamlit\_app.py

```



Application URLs:



\- Frontend: http://localhost:8501

\- Backend API: http://127.0.0.1:8001

\- API documentation: http://127.0.0.1:8001/docs



\## Dataset



The project was developed using the HAM10000 skin lesion image dataset.



The dataset images and metadata are not included in this repository. Users should obtain the dataset from its original distribution source and review its applicable license and usage conditions before using or redistributing it.



\## Important Medical Disclaimer



SkinAI is an educational and research-oriented AI-assisted tool. Its predictions are not confirmed medical diagnoses and must not replace professional medical examination, clinical judgment, or treatment.



Users should consult a qualified dermatologist or healthcare professional for medical advice.



\## Privacy



Patient records, local databases, uploaded images, generated reports, and other private application data are excluded from this public repository.



\## Author



\*\*Yugant Nehete\*\*



Final-Year Engineering Project

Artificial Intelligence and Data Science
