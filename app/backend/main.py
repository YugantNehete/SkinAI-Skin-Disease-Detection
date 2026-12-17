
from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from pathlib import Path
from datetime import date
from collections import Counter
from io import StringIO
import csv
import uuid
import shutil


from .database import engine, Base, get_db
from . import models

from ..models.predict import predict_image
from ..xai.vit_heatmap import generate_heatmap
from ..chatbot.chatbot import chatbot_response


# ============================================================
# DATABASE INITIALIZATION AND SAFE MIGRATION
# ============================================================

Base.metadata.create_all(bind=engine)


def migrate_analysis_table():

    new_columns = {
        "symptom_onset_date": "DATE",
        "symptom_region": "VARCHAR",
        "symptom_duration": "VARCHAR",
        "prediction_probabilities": "JSON"
    }

    with engine.begin() as connection:

        existing_columns = connection.exec_driver_sql(
            "PRAGMA table_info(analyses)"
        ).fetchall()

        existing_column_names = {
            column[1] for column in existing_columns
        }

        for column_name, column_type in new_columns.items():

            if column_name not in existing_column_names:

                connection.exec_driver_sql(
                    f"ALTER TABLE analyses "
                    f"ADD COLUMN {column_name} {column_type}"
                )

                print(f"Database migration: added {column_name}")

    print("Database migration completed successfully.")


migrate_analysis_table()


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="SkinAI API",
    description="Backend API for Skin Disease Detection System",
    version="1.4.1"
)

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# PYDANTIC MODELS
# ============================================================

class PatientCreate(BaseModel):
    name: str
    age: int
    gender: str


class ChatbotRequest(BaseModel):
    disease: str
    question: str


# ============================================================
# ANALYTICS HELPER FUNCTIONS
# ============================================================

def get_season(month):

    if month in [12, 1, 2]:
        return "Winter"

    if month in [3, 4, 5]:
        return "Summer"

    if month in [6, 7, 8, 9]:
        return "Monsoon"

    return "Post-monsoon"


def get_age_group(age):

    if age is None:
        return "Unknown"

    if age < 18:
        return "Under 18"

    if age <= 29:
        return "18-29"

    if age <= 44:
        return "30-44"

    if age <= 59:
        return "45-59"

    return "60+"


def build_population_analytics(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    region: str | None = None
):

    total_patients = (
        db.query(func.count(models.Patient.id)).scalar() or 0
    )

    all_region_values = (
        db.query(models.Analysis.symptom_region)
        .filter(
            models.Analysis.symptom_region.isnot(None),
            func.trim(models.Analysis.symptom_region) != ""
        )
        .distinct()
        .all()
    )

    available_regions = sorted({
        value[0].strip()
        for value in all_region_values
        if value[0] and value[0].strip()
    }, key=str.casefold)

    query = (
        db.query(models.Analysis, models.Patient)
        .outerjoin(
            models.Patient,
            models.Analysis.patient_id == models.Patient.id
        )
    )

    if start_date:

        query = query.filter(
            models.Analysis.symptom_onset_date >= start_date
        )

    if end_date:

        query = query.filter(
            models.Analysis.symptom_onset_date <= end_date
        )

    if region and region.strip():

        query = query.filter(
            func.lower(
                func.trim(models.Analysis.symptom_region)
            ) == region.strip().casefold()
        )

    records = query.order_by(
        models.Analysis.id.asc()
    ).all()

    analyses = [record[0] for record in records]

    total_analyses = len(analyses)

    unique_patient_ids = {
        analysis.patient_id
        for analysis in analyses
        if analysis.patient_id is not None
    }

    filtered_unique_patients = len(unique_patient_ids)

    prediction_counts = Counter()
    monthly_counts = Counter()
    seasonal_counts = Counter()
    region_counts = Counter()
    region_display_names = {}
    duration_counts = Counter()
    region_condition_counts = Counter()
    seasonal_condition_counts = Counter()

    age_group_patients = {}
    gender_patients = {}
    demographic_records = {}

    records_with_onset_date = 0
    records_with_region = 0
    records_with_duration = 0

    for analysis, patient in records:

        condition = (
            analysis.predicted_disease or "Unknown"
        ).strip() or "Unknown"

        prediction_counts[condition] += 1

        # ONSET DATE AND SEASONAL ANALYSIS

        onset_date = analysis.symptom_onset_date

        if onset_date:

            records_with_onset_date += 1

            month_key = onset_date.strftime("%Y-%m")
            monthly_counts[month_key] += 1

            season = get_season(onset_date.month)

            seasonal_counts[season] += 1

            seasonal_condition_counts[
                (season, condition)
            ] += 1

        # REGION ANALYSIS

        region_value = (
            analysis.symptom_region or ""
        ).strip()

        if region_value:

            records_with_region += 1

            normalized_region = region_value.casefold()

            region_counts[normalized_region] += 1

            if normalized_region not in region_display_names:

                region_display_names[
                    normalized_region
                ] = region_value

            region_condition_counts[
                (region_display_names[normalized_region], condition)
            ] += 1

        # DURATION ANALYSIS

        duration = (
            analysis.symptom_duration or ""
        ).strip()

        if duration:

            records_with_duration += 1
            duration_counts[duration] += 1

        # DEMOGRAPHIC ANALYSIS

        if patient and patient.id is not None:

            demographic_records[patient.id] = {
                "age": patient.age,
                "gender": patient.gender
            }

    # AGE AND GENDER COUNTS

    for patient_data in demographic_records.values():

        age_group = get_age_group(patient_data["age"])

        age_group_patients[age_group] = (
            age_group_patients.get(age_group, 0) + 1
        )

        gender = (
            patient_data["gender"] or "Unknown"
        ).strip() or "Unknown"

        gender_patients[gender] = (
            gender_patients.get(gender, 0) + 1
        )

    # PREDICTION DISTRIBUTION

    prediction_distribution = [

        {
            "condition": condition,
            "count": count
        }

        for condition, count in prediction_counts.most_common()
    ]

    # MONTHLY TRENDS

    monthly_trends = [

        {
            "month": month,
            "count": count
        }

        for month, count in sorted(monthly_counts.items())
    ]

    # SEASONAL TRENDS

    season_order = [
        "Winter",
        "Summer",
        "Monsoon",
        "Post-monsoon"
    ]

    seasonal_trends = [

        {
            "season": season,
            "count": seasonal_counts.get(season, 0)
        }

        for season in season_order
        if seasonal_counts.get(season, 0) > 0
    ]

    # REGION DISTRIBUTION

    region_distribution = [

        {
            "region": region_display_names[region_key],
            "count": count
        }

        for region_key, count in region_counts.most_common()
    ]

    # DURATION DISTRIBUTION

    duration_distribution = [

        {
            "duration": duration,
            "count": count
        }

        for duration, count in duration_counts.most_common()
    ]

    # AGE DISTRIBUTION

    age_order = [
        "Under 18",
        "18-29",
        "30-44",
        "45-59",
        "60+",
        "Unknown"
    ]

    age_distribution = [

        {
            "age_group": age_group,
            "patient_count": age_group_patients.get(age_group, 0)
        }

        for age_group in age_order
        if age_group_patients.get(age_group, 0) > 0
    ]

    # GENDER DISTRIBUTION

    gender_distribution = [

        {
            "gender": gender,
            "patient_count": count
        }

        for gender, count in sorted(
            gender_patients.items(),
            key=lambda item: item[1],
            reverse=True
        )
    ]

    # REGION VS CONDITION

    region_condition_distribution = [

        {
            "region": region_name,
            "condition": condition,
            "count": count
        }

        for (region_name, condition), count
        in sorted(
            region_condition_counts.items(),
            key=lambda item: (
                item[0][0].casefold(),
                item[0][1].casefold()
            )
        )
    ]

    # SEASON VS CONDITION

    seasonal_condition_distribution = [

        {
            "season": season,
            "condition": condition,
            "count": count
        }

        for (season, condition), count
        in sorted(
            seasonal_condition_counts.items(),
            key=lambda item: (
                season_order.index(item[0][0]),
                item[0][1].casefold()
            )
        )
    ]

    # DATA QUALITY WARNINGS

    warnings = []

    if total_analyses == 0:

        warnings.append(
            "No analysis records match the selected filters."
        )

    if records_with_onset_date < 5:

        warnings.append(
            "Fewer than 5 records contain symptom onset dates. "
            "Seasonal and monthly patterns are exploratory only."
        )

    if records_with_region < 5:

        warnings.append(
            "Fewer than 5 records contain historical region data. "
            "Regional comparisons are exploratory only."
        )

    if filtered_unique_patients < 5:

        warnings.append(
            "Fewer than 5 unique patients match the selected filters. "
            "Demographic comparisons are insufficient for reliable "
            "population-level conclusions."
        )

    if total_analyses > 0 and records_with_onset_date < total_analyses:

        warnings.append(
            "Some analyses do not have symptom onset dates and "
            "cannot be included in date-based analysis."
        )

    if total_analyses > 0 and records_with_region < total_analyses:

        warnings.append(
            "Some analyses do not have historical region information."
        )

    # RESPONSE

    return {

        "status": "success",

        "filters": {
            "start_date": (
                start_date.isoformat() if start_date else None
            ),
            "end_date": (
                end_date.isoformat() if end_date else None
            ),
            "region": region.strip() if region else None
        },

        "total_patients": total_patients,
        "total_analyses": total_analyses,
        "filtered_unique_patients": filtered_unique_patients,
        "demographic_sample_size": len(demographic_records),

        "records_with_onset_date": records_with_onset_date,
        "records_with_region": records_with_region,
        "records_with_duration": records_with_duration,

        "records_without_onset_date": (
            total_analyses - records_with_onset_date
        ),

        "records_without_region": (
            total_analyses - records_with_region
        ),

        "records_without_duration": (
            total_analyses - records_with_duration
        ),

        "prediction_distribution": prediction_distribution,
        "monthly_trends": monthly_trends,
        "seasonal_trends": seasonal_trends,
        "region_distribution": region_distribution,
        "duration_distribution": duration_distribution,
        "age_distribution": age_distribution,
        "gender_distribution": gender_distribution,

        "region_condition_distribution": (
            region_condition_distribution
        ),

        "seasonal_condition_distribution": (
            seasonal_condition_distribution
        ),

        "available_regions": available_regions,
        "warnings": warnings,

        "weather_data_available": False,

        "weather_message": (
            "Historical environmental readings are not currently "
            "stored with analysis records. Current weather data "
            "cannot be used as a substitute for historical readings."
        ),

        "interpretation_note": (
            "These charts describe stored AI predictions and "
            "patient-reported symptom history. They do not establish "
            "confirmed diagnoses, disease prevalence, or causation."
        )
    }


# ============================================================
# ROOT ENDPOINT
# ============================================================

@app.get("/")
def root():

    return {
        "message": "SkinAI API is running",
        "status": "success"
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health_check(db: Session = Depends(get_db)):

    try:

        db.query(func.count(models.Patient.id)).scalar()

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )


# ============================================================
# DASHBOARD STATISTICS
# ============================================================

@app.get("/dashboard/stats")
def dashboard_stats(db: Session = Depends(get_db)):

    total_patients = (
        db.query(func.count(models.Patient.id)).scalar() or 0
    )

    total_analyses = (
        db.query(func.count(models.Analysis.id)).scalar() or 0
    )

    recent_records = (
        db.query(
            models.Analysis,
            models.Patient.name
        )
        .join(
            models.Patient,
            models.Analysis.patient_id == models.Patient.id
        )
        .order_by(models.Analysis.created_at.desc())
        .limit(10)
        .all()
    )

    recent_analyses = []

    for analysis, patient_name in recent_records:

        recent_analyses.append({

            "analysis_id": analysis.id,
            "patient_id": analysis.patient_id,
            "patient_name": patient_name,
            "predicted_disease": analysis.predicted_disease,

            "confidence": round(
                float(analysis.confidence or 0), 2
            ),

            "model_version": analysis.model_version,
            "created_at": analysis.created_at
        })

    distribution_records = (
        db.query(
            models.Analysis.predicted_disease,
            func.count(models.Analysis.id)
        )
        .group_by(models.Analysis.predicted_disease)
        .order_by(func.count(models.Analysis.id).desc())
        .all()
    )

    prediction_distribution = [

        {
            "condition": condition or "Unknown",
            "count": count
        }

        for condition, count in distribution_records
    ]

    return {

        "status": "success",
        "total_patients": total_patients,
        "total_analyses": total_analyses,
        "recent_analyses": recent_analyses,
        "prediction_distribution": prediction_distribution
    }


# ============================================================
# ADVANCED POPULATION HEALTH ANALYTICS
# ============================================================

@app.get("/analytics/population")
def population_analytics(

    start_date: date | None = None,

    end_date: date | None = None,

    region: str | None = None,

    db: Session = Depends(get_db)

):

    if start_date and end_date and start_date > end_date:

        raise HTTPException(
            status_code=400,
            detail="Start date cannot be later than end date."
        )

    return build_population_analytics(
        db=db,
        start_date=start_date,
        end_date=end_date,
        region=region
    )


# ============================================================
# POPULATION ANALYTICS CSV EXPORT
# ============================================================

@app.get("/analytics/population/export")
def export_population_analytics(

    start_date: date | None = None,

    end_date: date | None = None,

    region: str | None = None,

    db: Session = Depends(get_db)

):

    if start_date and end_date and start_date > end_date:

        raise HTTPException(
            status_code=400,
            detail="Start date cannot be later than end date."
        )

    data = build_population_analytics(
        db=db,
        start_date=start_date,
        end_date=end_date,
        region=region
    )

    output = StringIO()

    writer = csv.writer(output)

    writer.writerow(["SkinAI Population Health Analytics"])
    writer.writerow(["Generated data is aggregated and anonymised."])
    writer.writerow([])

    writer.writerow(["Filter", "Value"])

    writer.writerow([
        "Start date",
        data["filters"]["start_date"] or "All"
    ])

    writer.writerow([
        "End date",
        data["filters"]["end_date"] or "All"
    ])

    writer.writerow([
        "Region",
        data["filters"]["region"] or "All"
    ])

    writer.writerow([])

    writer.writerow(["Overview"])

    writer.writerow(["Total registered patients", data["total_patients"]])
    writer.writerow(["Filtered analyses", data["total_analyses"]])

    writer.writerow([
        "Unique patients in filtered records",
        data["filtered_unique_patients"]
    ])

    writer.writerow([])

    writer.writerow(["Prediction Distribution"])
    writer.writerow(["Condition", "Analysis Count"])

    for item in data["prediction_distribution"]:

        writer.writerow([
            item["condition"],
            item["count"]
        ])

    writer.writerow([])

    writer.writerow(["Monthly Trends"])
    writer.writerow(["Month", "Analysis Count"])

    for item in data["monthly_trends"]:

        writer.writerow([
            item["month"],
            item["count"]
        ])

    writer.writerow([])

    writer.writerow(["Seasonal Trends"])
    writer.writerow(["Season", "Analysis Count"])

    for item in data["seasonal_trends"]:

        writer.writerow([
            item["season"],
            item["count"]
        ])

    writer.writerow([])

    writer.writerow(["Regional Distribution"])
    writer.writerow(["Region", "Analysis Count"])

    for item in data["region_distribution"]:

        writer.writerow([
            item["region"],
            item["count"]
        ])

    writer.writerow([])

    writer.writerow(["Age Group Distribution"])
    writer.writerow(["Age Group", "Unique Patient Count"])

    for item in data["age_distribution"]:

        writer.writerow([
            item["age_group"],
            item["patient_count"]
        ])

    writer.writerow([])

    writer.writerow(["Gender Distribution"])
    writer.writerow(["Gender", "Unique Patient Count"])

    for item in data["gender_distribution"]:

        writer.writerow([
            item["gender"],
            item["patient_count"]
        ])

    writer.writerow([])

    writer.writerow(["Region vs Predicted Category"])
    writer.writerow(["Region", "Predicted Category", "Analysis Count"])

    for item in data["region_condition_distribution"]:

        writer.writerow([
            item["region"],
            item["condition"],
            item["count"]
        ])

    writer.writerow([])

    writer.writerow(["Season vs Predicted Category"])
    writer.writerow(["Season", "Predicted Category", "Analysis Count"])

    for item in data["seasonal_condition_distribution"]:

        writer.writerow([
            item["season"],
            item["condition"],
            item["count"]
        ])

    writer.writerow([])

    writer.writerow(["Data Quality Warnings"])

    for warning in data["warnings"]:

        writer.writerow([warning])

    writer.writerow([])
    writer.writerow([data["interpretation_note"]])
    writer.writerow([data["weather_message"]])

    csv_content = "\ufeff" + output.getvalue()

    return Response(

        content=csv_content,

        media_type="text/csv; charset=utf-8",

        headers={
            "Content-Disposition": (
                "attachment; filename=skinai_population_analytics.csv"
            )
        }
    )


# ============================================================
# REGISTER PATIENT
# ============================================================

@app.post("/patients")
def create_patient(
    patient: PatientCreate,
    db: Session = Depends(get_db)
):

    new_patient = models.Patient(
        name=patient.name,
        age=patient.age,
        gender=patient.gender
    )

    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)

    return {

        "message": "Patient created successfully",
        "patient_id": new_patient.id,
        "name": new_patient.name,
        "age": new_patient.age,
        "gender": new_patient.gender
    }


# ============================================================
# UPLOAD IMAGE AND ANALYZE SKIN
# ============================================================

@app.post("/upload-image")
def upload_image(

    patient_id: int = Form(...),

    file: UploadFile = File(...),

    symptom_onset_date: date | None = Form(None),

    symptom_region: str | None = Form(None),

    symptom_duration: str | None = Form(None),

    db: Session = Depends(get_db)

):

    # CHECK PATIENT

    patient = (
        db.query(models.Patient)
        .filter(models.Patient.id == patient_id)
        .first()
    )

    if not patient:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # VALIDATE IMAGE

    allowed_types = [
        "image/jpeg",
        "image/png"
    ]

    if file.content_type not in allowed_types:

        raise HTTPException(
            status_code=400,
            detail="Only JPG, JPEG and PNG images are allowed"
        )

    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".jpg", ".jpeg", ".png"]:

        raise HTTPException(
            status_code=400,
            detail="Invalid image extension"
        )

    # SAVE IMAGE

    unique_filename = f"{uuid.uuid4()}{extension}"

    file_path = UPLOAD_DIR / unique_filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # AI PREDICTION AND EXPLAINABILITY

    try:

        prediction_result = predict_image(str(file_path))

        heatmap_result = generate_heatmap(str(file_path))

    except Exception as e:

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"AI prediction failed: {str(e)}"
        )

    predicted_disease = prediction_result["prediction"]

    confidence = prediction_result["confidence"]

    # GET ALL PREDICTION PROBABILITIES

    all_predictions = prediction_result.get(
        "all_predictions",
        []
    )

    if not isinstance(all_predictions, list):
        all_predictions = []

    # SAVE ANALYSIS

    new_analysis = models.Analysis(

        patient_id=patient_id,

        image_path=str(file_path),

        predicted_disease=predicted_disease,

        confidence=confidence,

        model_version="ViT-B/16",

        prediction_probabilities=all_predictions,

        symptom_onset_date=symptom_onset_date,

        symptom_region=(
            symptom_region.strip()
            if symptom_region and symptom_region.strip()
            else None
        ),

        symptom_duration=(
            symptom_duration.strip()
            if symptom_duration and symptom_duration.strip()
            else None
        )
    )

    db.add(new_analysis)
    db.commit()
    db.refresh(new_analysis)

    return {

        "message": "Image analyzed successfully",

        "analysis_id": new_analysis.id,

        "patient_id": patient_id,

        "filename": unique_filename,

        "prediction": predicted_disease,

        "confidence": round(confidence, 2),

        "model": "Vision Transformer ViT-B/16",

        "all_predictions": all_predictions,

        "prediction_probabilities": all_predictions,

        "heatmap_path": heatmap_result["heatmap_path"],

        "symptom_history": {

            "symptom_onset_date": (
                symptom_onset_date.isoformat()
                if symptom_onset_date
                else None
            ),

            "symptom_region": new_analysis.symptom_region,

            "symptom_duration": new_analysis.symptom_duration
        }
    }


# ============================================================
# PATIENT ANALYSIS HISTORY
# ============================================================

@app.get("/patients/{patient_id}/history")
def get_patient_history(
    patient_id: int,
    db: Session = Depends(get_db)
):

    patient = (
        db.query(models.Patient)
        .filter(models.Patient.id == patient_id)
        .first()
    )

    if not patient:

        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    history = (
        db.query(models.Analysis)
        .filter(models.Analysis.patient_id == patient_id)
        .order_by(models.Analysis.created_at.desc())
        .all()
    )

    history_data = []

    for analysis in history:

        saved_probabilities = (
            analysis.prediction_probabilities or []
        )

        history_data.append({

            "analysis_id": analysis.id,

            "patient_id": patient.id,

            "patient_name": patient.name,

            "age": patient.age,

            "gender": patient.gender,

            "predicted_disease": analysis.predicted_disease,

            "confidence": analysis.confidence,

            "model_version": analysis.model_version,

            "image_path": analysis.image_path,

            "all_predictions": saved_probabilities,

            "prediction_probabilities": saved_probabilities,

            "created_at": analysis.created_at,

            "symptom_onset_date": (
                analysis.symptom_onset_date.isoformat()
                if analysis.symptom_onset_date
                else None
            ),

            "symptom_region": analysis.symptom_region,

            "symptom_duration": analysis.symptom_duration
        })

    return {

        "patient_id": patient.id,

        "patient_name": patient.name,

        "age": patient.age,

        "gender": patient.gender,

        "created_at": patient.created_at,

        "total_analyses": len(history_data),

        "history": history_data
    }


# ============================================================
# MEDICAL INFORMATION CHATBOT
# ============================================================

@app.post("/chatbot")
def chatbot(request: ChatbotRequest):

    response = chatbot_response(
        request.disease,
        request.question
    )

    return {

        "disease": request.disease,

        "question": request.question,

        "response": response
    }
