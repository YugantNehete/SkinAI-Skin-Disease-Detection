
# ============================================================
# SkinAI - Complete Medical Assistant Testing
# Tests all 8 ViT disease categories
# ============================================================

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
# RUN ALL TESTS
# ============================================================

def run_all_tests():

    total_tests = 0
    successful_responses = 0
    failed_responses = 0

    print("\n" + "=" * 70)
    print("       SKINAI MEDICAL INFORMATION ASSISTANT")
    print("              COMPLETE TEST REPORT")
    print("=" * 70)

    for disease_number, disease in enumerate(DISEASES, start=1):

        print("\n")
        print("#" * 70)
        print(f"DISEASE CATEGORY {disease_number}/8")
        print("#" * 70)

        print("\nPredicted Disease:")
        print(disease)

        for question_number, question in enumerate(QUESTIONS, start=1):

            total_tests += 1

            print("\n" + "-" * 70)
            print(f"Question {question_number}: {question}")
            print("-" * 70)

            try:

                response = chatbot_response(
                    disease,
                    question
                )

                if isinstance(response, str) and response.strip():

                    successful_responses += 1

                    print("\nSkinAI Assistant:")
                    print(response)

                    print("\nTest Status: RESPONSE RECEIVED")

                else:

                    failed_responses += 1

                    print("\nTest Status: EMPTY OR INVALID RESPONSE")

            except Exception as error:

                failed_responses += 1

                print("\nTest Status: FAILED")
                print("Error:", error)

    # ========================================================
    # FINAL TEST SUMMARY
    # ========================================================

    print("\n\n" + "=" * 70)
    print("                 FINAL TEST SUMMARY")
    print("=" * 70)

    print("\nTotal Disease Categories:", len(DISEASES))
    print("Total Questions Per Category:", len(QUESTIONS))
    print("Total Tests:", total_tests)

    print("Responses Received:", successful_responses)
    print("Failed Responses:", failed_responses)

    if failed_responses == 0:

        print("\nAll questions received non-empty responses.")

    else:

        print("\nSome questions need further checking.")

    print("\n" + "=" * 70)
    print("             SKINAI TESTING COMPLETED")
    print("=" * 70)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    run_all_tests()
