import json
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn

from PIL import Image
from torchvision import transforms
from torchvision.models import vit_b_16

from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from pytorch_grad_cam.utils.image import show_cam_on_image


# ============================================================
# PATHS
# ============================================================

MODEL_PATH = Path("models/trained/skinai_vit_best.pth")
CLASS_MAPPING_PATH = Path("models/trained/class_mapping.json")


# ============================================================
# DEVICE
# ============================================================

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("Device:", device)


# ============================================================
# LOAD CLASS MAPPING
# ============================================================

with open(
    CLASS_MAPPING_PATH,
    "r",
    encoding="utf-8"
) as file:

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
# LOAD VISION TRANSFORMER
# ============================================================

model = vit_b_16(weights=None)

model.heads.head = nn.Linear(
    model.heads.head.in_features,
    num_classes
)


checkpoint = torch.load(
    MODEL_PATH,
    map_location=device
)


model.load_state_dict(
    checkpoint["model_state_dict"]
)

model = model.to(device)

model.eval()


print("\n✅ ViT model loaded successfully!")


# ============================================================
# IMAGE TRANSFORMATION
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
# VI T TARGET LAYER
# ============================================================

target_layers = [
    model.encoder.layers[-1].ln_1
]


# ============================================================
# ViT TOKEN RESHAPING
# ============================================================

def reshape_transform(tensor, height=14, width=14):

    result = tensor[:, 1:, :]

    result = result.reshape(
        tensor.size(0),
        height,
        width,
        tensor.size(2)
    )

    result = result.transpose(
        2,
        3
    ).transpose(
        1,
        2
    )

    return result


# ============================================================
# PREDICTION + HEATMAP
# ============================================================

def generate_heatmap(image_path):

    # --------------------------------------------------------
    # Load image
    # --------------------------------------------------------

    image = Image.open(
        image_path
    ).convert("RGB")


    # --------------------------------------------------------
    # Prepare image
    # --------------------------------------------------------

    image_resized = image.resize(
        (224, 224)
    )

    rgb_image = np.array(
        image_resized
    ).astype(
        np.float32
    ) / 255.0


    # --------------------------------------------------------
    # Tensor
    # --------------------------------------------------------

    input_tensor = transform(
        image
    ).unsqueeze(0).to(device)


    # --------------------------------------------------------
    # Prediction
    # --------------------------------------------------------

    with torch.no_grad():

        outputs = model(
            input_tensor
        )

        probabilities = torch.softmax(
            outputs,
            dim=1
        )

        confidence, predicted_index = torch.max(
            probabilities,
            dim=1
        )


    predicted_index = predicted_index.item()

    confidence = confidence.item() * 100

    predicted_class = class_names[
        predicted_index
    ]


    # --------------------------------------------------------
    # Grad-CAM
    # --------------------------------------------------------

    cam = GradCAM(
        model=model,
        target_layers=target_layers,
        reshape_transform=reshape_transform
    )


    targets = [
        ClassifierOutputTarget(
            predicted_index
        )
    ]


    grayscale_cam = cam(
        input_tensor=input_tensor,
        targets=targets
    )


    grayscale_cam = grayscale_cam[
        0
    ]


    # --------------------------------------------------------
    # Create heatmap overlay
    # --------------------------------------------------------

    visualization = show_cam_on_image(
        rgb_image,
        grayscale_cam,
        use_rgb=True
    )


    # --------------------------------------------------------
    # Save heatmap
    # --------------------------------------------------------

    output_dir = Path(
        "data/xai"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )


    output_path = (
        output_dir /
        f"{Path(image_path).stem}_heatmap.jpg"
    )


    cv2.imwrite(
        str(output_path),
        cv2.cvtColor(
            visualization,
            cv2.COLOR_RGB2BGR
        )
    )


    # --------------------------------------------------------
    # Return result
    # --------------------------------------------------------

    return {
        "prediction": predicted_class,
        "confidence": confidence,
        "heatmap_path": str(output_path)
    }


# ============================================================
# TEST PROGRAM
# ============================================================

if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("SkinAI - XAI Heatmap Test")
    print("=" * 60)


    image_path = input(
        "\nEnter image path: "
    ).strip().strip('"')


    if not Path(image_path).exists():

        print(
            "\n❌ Image not found."
        )

    else:

        result = generate_heatmap(
            image_path
        )


        print("\nPrediction")
        print("-----------------------------")

        print(
            "Predicted Class:",
            result["prediction"]
        )

        print(
            f"Confidence: "
            f"{result['confidence']:.2f}%"
        )

        print(
            "\n🔥 Heatmap saved at:"
        )

        print(
            result["heatmap_path"]
        )