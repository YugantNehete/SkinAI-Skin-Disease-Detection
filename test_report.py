from app.reports.report_generator import generate_medical_report


output = generate_medical_report(
    output_path="data/reports/test_report.pdf",

    patient_id=10,

    patient_name="Test Patient",

    patient_age=25,

    patient_gender="Male",

    prediction="Melanoma",

    confidence=78.45,

    all_predictions=[
        {
            "disease": "Melanoma",
            "probability": 78.45
        },
        {
            "disease": "Nevus",
            "probability": 12.30
        },
        {
            "disease": "Other",
            "probability": 9.25
        }
    ],

    heatmap_path=None
)


print(
    "Report generated successfully:"
)

print(output)