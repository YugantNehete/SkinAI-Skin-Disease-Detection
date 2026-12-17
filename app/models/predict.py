import json
from pathlib import Path

import torch
import torch.nn as nn
from PIL import Image
from torchvision import transforms
from torchvision.models import vit_b_16


# ============================================================
# 1. PATHS
# ============================================================

MODEL_PATH = Path("models/trained/skinai_vit_best.pth")
CLASS_MAPPING_PATH = Path("models/trained/class_mapping.json")


# ============================================================
# 2. DEVICE
# ============================================================

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print("Device:", device)


# ============================================================
# 3. LOAD CLASS MAPPING
# ============================================================

with open(CLASS_MAPPING_PATH, "r", encoding="utf-8") as file:
    class_to_index = json.load(file)

class_names = [
    class_name
    for class_name, index in sorted(
        class_to_index.items(),
        key=lambda item: int(item[1])
    )
]

num_classes = len(class_names)

print("\nClasses:")

for index, class_name in enumerate(class_names):
    print(f"{index}: {class_name}")


# ============================================================
# 4. CREATE MODEL
# ============================================================

model = vit_b_16(weights=None)

model.heads.head = nn.Linear(
    model.heads.head.in_features,
    num_classes
)


# ============================================================
# 5. LOAD TRAINED MODEL
# ============================================================

checkpoint = torch.load(
    MODEL_PATH,
    map_location=device
)

model.load_state_dict(
    checkpoint["model_state_dict"]
)

model = model.to(device)

model.eval()

print("\n✅ Trained ViT model loaded successfully!")


# ============================================================
# 6. IMAGE PREPROCESSING
# ============================================================

transform = transforms.Compose([
    transforms.Resize((224, 224)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# ============================================================
# 7. PREDICTION FUNCTION
# ============================================================

def predict_image(image_path):

    image = Image.open(image_path).convert("RGB")

    image_tensor = transform(image)

    image_tensor = image_tensor.unsqueeze(0)

    image_tensor = image_tensor.to(device)


    with torch.no_grad():

        outputs = model(image_tensor)

        probabilities = torch.softmax(
            outputs,
            dim=1
        )

        confidence, predicted_index = torch.max(
            probabilities,
            dim=1
        )


    predicted_index = predicted_index.item()

    confidence = confidence.item()

    predicted_class = class_names[predicted_index]


    # --------------------------------------------------------
    # ALL CLASS PROBABILITIES
    # --------------------------------------------------------

    all_probabilities = probabilities[0].cpu().numpy()

    results = []

    for index, probability in enumerate(all_probabilities):

        results.append({
            "class": class_names[index],
            "confidence": float(probability * 100)
        })


    results.sort(
        key=lambda x: x["confidence"],
        reverse=True
    )


    return {
        "prediction": predicted_class,
        "confidence": confidence * 100,
        "all_predictions": results
    }


# ============================================================
# 8. TEST PREDICTION
# ============================================================

if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("SkinAI - Image Prediction")
    print("=" * 60)

    image_path = input(
        "\nEnter image path: "
    ).strip().strip('"')


    if not Path(image_path).exists():

        print("\n❌ Image not found.")

    else:

        result = predict_image(image_path)


        print("\nPrediction")
        print("-----------------------------")

        print(
            "Predicted Class:",
            result["prediction"]
        )

        print(
            f"Confidence: {result['confidence']:.2f}%"
        )


        print("\nAll Class Probabilities")
        print("-----------------------------")

        for item in result["all_predictions"]:

            print(
                f"{item['class']}: "
                f"{item['confidence']:.2f}%"
            )