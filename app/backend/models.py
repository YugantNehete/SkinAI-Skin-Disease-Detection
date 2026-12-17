
from sqlalchemy import Column, Integer, String, Float, DateTime, Date, JSON
from datetime import datetime

from .database import Base


class Patient(Base):

    __tablename__ = "patients"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    name = Column(
        String,
        nullable=False
    )

    age = Column(
        Integer,
        nullable=False
    )

    gender = Column(
        String,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )


class Analysis(Base):

    __tablename__ = "analyses"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    patient_id = Column(
        Integer,
        nullable=False
    )

    image_path = Column(
        String,
        nullable=True
    )

    predicted_disease = Column(
        String,
        nullable=True
    )

    confidence = Column(
        Float,
        nullable=True
    )

    model_version = Column(
        String,
        nullable=True
    )

    # Store all ViT prediction categories and scores.
    # JSON is supported by SQLite through SQLAlchemy.
    prediction_probabilities = Column(
        JSON,
        nullable=True
    )

    # Patient symptom history
    symptom_onset_date = Column(
        Date,
        nullable=True
    )

    symptom_region = Column(
        String,
        nullable=True
    )

    symptom_duration = Column(
        String,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )
