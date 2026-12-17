
# ============================================================
# SkinAI - Complete Medical Assistant Testing
# Tests all 8 ViT disease categories
# ============================================================

from collections import Counter
from app.chatbot.chatbot import chatbot_response


# ============================================================
# ALL 8 MODEL DISEASE CATEGORIES
# ============================================================

DISEASES = [
    "Benign epidermal proliferations",
    "Benign melanocytic proliferations",
    "Benign soft tissue proliferations - Fibro-histiocytic",
    "Benign soft tissue proliferations - Vascular",
    "Indeterminate epidermal proliferations",
    "Malignant adnexal epithelial proliferations - Follicular",
    "Malignant epidermal proliferations",
    "Malignant melanocytic proliferations (Melanoma)"
]


# ============================================================
# QUESTIONS TO TEST
# ============================================================

QUESTIONS = [
    "What is this condition?",
    "What are the symptoms?",
    "Why did this happen?",
    "What should I watch for?",
    "Should I go to a doctor?",
    "What treatment is available?",
    "What medicine is used?",
    "Can I use a cream?",
    "How can I prevent this?",
    "Explain the AI result",
    "What happens if I ignore it?",
    "Hello",
    "What is the weather today?"
]


# ============================================================
# RESPONSE VALIDATION
# ============================================================

def validate_response(response):

    if not isinstance(response, str):
        return False, "Response is not a string"

    cleaned = response.strip()

    if not cleaned:
        return False, "Empty response"

    if len(cleaned) < 10:
        return False, "Response is too short"

    return True, "Valid non-empty response"


# ============================================================
# TEST RUNNER
# ============================================================

def run_all_tests():

    total_tests = 0
    successful_responses = 0
    failed_responses = 0

    category_results = {}
    response_signatures = Counter()
    failures = []

    print("\n" + "=" * 75)
    print("          SKINAI MEDICAL INFORMATION ASSISTANT")
    print("                   COMPLETE TEST REPORT")
    print("=" * 75)

    for disease_number, disease in enumerate(DISEASES, start=1):

        category_success = 0
        category_failed = 0

        print("\n")
        print("#" * 75)
        print(f"DISEASE CATEGORY {disease_number}/8")
        print("#" * 75)

        print("\nPredicted Disease:")
        print(disease)

        for question_number, question in enumerate(QUESTIONS, start=1):

            total_tests += 1

            print("\n" + "-" * 75)
            print(f"Question {question_number}: {question}")
            print("-" * 75)

            try:

                response = chatbot_response(
                    disease,
                    question
                )

                valid, reason = validate_response(response)

                if valid:

                    successful_responses += 1
                    category_success += 1

                    normalized = " ".join(
                        response.lower().split()
                    )

                    response_signatures[
                        (question.lower(), normalized)
                    ] += 1

                    print("\nSkinAI Assistant:")
                    print(response)

                    print("\nTest Status: PASS")

                else:

                    failed_responses += 1
                    category_failed += 1

                    failures.append({
                        "disease": disease,
                        "question": question,
                        "reason": reason
                    })

                    print("\nTest Status: FAIL")
                    print("Reason:", reason)

            except Exception as error:

                failed_responses += 1
                category_failed += 1

                failures.append({
                    "disease": disease,
                    "question": question,
                    "reason": str(error)
                })

                print("\nTest Status: ERROR")
                print("Error:", error)

        category_results[disease] = {
            "passed": category_success,
            "failed": category_failed
        }

        print("\nCategory Summary:")
        print("Passed:", category_success)
        print("Failed:", category_failed)


    # ========================================================
    # FINAL TEST SUMMARY
    # ========================================================

    print("\n\n" + "=" * 75)
    print("                       FINAL TEST SUMMARY")
    print("=" * 75)

    print("\nTotal Disease Categories:", len(DISEASES))
    print("Total Questions Per Category:", len(QUESTIONS))
    print("Total Tests:", total_tests)

    print("\nResponses Received:", successful_responses)
    print("Failed Responses:", failed_responses)

    if total_tests:
        success_rate = (
            successful_responses / total_tests
        ) * 100

        print(f"Response Success Rate: {success_rate:.2f}%")

    print("\nCATEGORY-WISE RESULTS")
    print("-" * 75)

    for disease, result in category_results.items():

        print(f"\n{disease}")
        print("Passed:", result["passed"])
        print("Failed:", result["failed"])

    # ========================================================
    # FAILURES
    # ========================================================

    if failures:

        print("\n\nFAILED TEST CASES")
        print("-" * 75)

        for number, failure in enumerate(failures, start=1):

            print(f"\nFailure {number}")
            print("Disease:", failure["disease"])
            print("Question:", failure["question"])
            print("Reason:", failure["reason"])

    else:

        print("\nAll test cases returned valid non-empty responses.")

    # ========================================================
    # IDENTICAL RESPONSE WARNING
    # ========================================================

    print("\n\nRESPONSE CONSISTENCY CHECK")
    print("-" * 75)

    identical_groups = [
        (key, count)
        for key, count in response_signatures.items()
        if count > 1
    ]

    if identical_groups:

        print(
            "Identical responses were detected for repeated "
            "question/response pairs."
        )

        print(
            "Review these responses to ensure disease-specific "
            "information is being provided."
        )

    else:

        print("No identical question/response pairs detected.")

    # ========================================================
    # FINAL STATUS
    # ========================================================

    print("\n" + "=" * 75)

    if failed_responses == 0:

        print("RESULT: ALL RESPONSE VALIDATION TESTS PASSED")

    else:

        print("RESULT: SOME RESPONSE VALIDATION TESTS FAILED")

    print("=" * 75)

    print(
        "\nNote: Passing these tests confirms that the assistant "
        "returned non-empty text. It does not establish medical "
        "accuracy, clinical safety, or disease-specific correctness."
    )

    print("\nSKINAI TESTING COMPLETED")
    print("=" * 75)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    run_all_tests()
