
from pathlib import Path
import sys
import traceback

# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

OUTPUT_PATH = PROJECT_ROOT / "data" / "reports" / "test_report.pdf"


# ============================================================
# IMPORT REPORT GENERATOR
# ============================================================

try:
    from app.reports.report_generator import generate_medical_report

except ImportError as error:
    print("\nERROR: Could not import the report generator.")
    print(error)
    sys.exit(1)


# ============================================================
# TEST DATA
# ============================================================

report_data = {
    "output_path": str(OUTPUT_PATH),

    "patient_id": 10,

    "patient_name": "Test Patient",

    "patient_age": 25,

    "patient_gender": "Male",

    "prediction": "Melanoma",

    "confidence": 78.45,

    "all_predictions": [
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

    "heatmap_path": None
}


# ============================================================
# PDF VALIDATION
# ============================================================

def validate_pdf(file_path):

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            "The PDF file was not created."
        )

    if not file_path.is_file():
        raise ValueError(
            "The output path is not a file."
        )

    file_size = file_path.stat().st_size

    if file_size == 0:
        raise ValueError(
            "The generated PDF is empty."
        )

    with open(file_path, "rb") as file:
        signature = file.read(5)

    if signature != b"%PDF-":
        raise ValueError(
            "The generated file does not have a valid PDF signature."
        )

    return file_size


# ============================================================
# GENERATE REPORT
# ============================================================

def main():

    print("=" * 60)
    print("SkinAI - PDF Medical Report Generator Test")
    print("=" * 60)

    print("\nProject directory:")
    print(PROJECT_ROOT)

    print("\nOutput location:")
    print(OUTPUT_PATH)

    try:

        # Create output directory if necessary.
        OUTPUT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        print("\nGenerating report...")

        output = generate_medical_report(
            **report_data
        )

        print("\nReport generator returned:")
        print(output)

        # Prefer the returned output path if supplied.
        generated_path = (
            Path(output)
            if isinstance(output, (str, Path)) and str(output).strip()
            else OUTPUT_PATH
        )

        if not generated_path.is_absolute():
            generated_path = PROJECT_ROOT / generated_path

        # Validate the generated PDF.
        file_size = validate_pdf(generated_path)

        print("\n" + "=" * 60)
        print("PDF VALIDATION SUCCESSFUL")
        print("=" * 60)

        print("\nGenerated file:")
        print(generated_path.resolve())

        print(f"\nFile size: {file_size:,} bytes")

        print("\nThe PDF exists and has a valid PDF signature.")

    except Exception as error:

        print("\n" + "=" * 60)
        print("PDF REPORT TEST FAILED")
        print("=" * 60)

        print("\nError:")
        print(str(error))

        print("\nTechnical details:")
        traceback.print_exc()


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    main()
