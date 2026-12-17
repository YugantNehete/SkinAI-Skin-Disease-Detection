
import json
import math
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn

from PIL import Image, ImageOps
from torchvision import transforms
from torchvision.models import vit_b_16

from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from pytorch_grad_cam.utils.image import show_cam_on_image


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = PROJECT_ROOT / "models" / "trained" / "skinai_vit_best.pth"

CLASS_MAPPING_PATH = (
    PROJECT_ROOT / "models" / "trained" / "class_mapping.json"
)

XAI_OUTPUT_DIR = PROJECT_ROOT / "data" / "xai"

IMAGE_SIZE = 224

# ViT-B/16 uses 14 x 14 image patches for 224 x 224 input.
PATCH_HEIGHT = 14
PATCH_WIDTH = 14


# ============================================================
# DEVICE
# ============================================================

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("SkinAI XAI Device:", device)


# ============================================================
# LOAD AND VALIDATE CLASS MAPPING
# ============================================================

def load_class_mapping():

    if not CLASS_MAPPING_PATH.is_file():
        raise FileNotFoundError(
            f"Class mapping file not found: {CLASS_MAPPING_PATH}"
        )

    try:
        with open(
            CLASS_MAPPING_PATH,
            "r",
            encoding="utf-8"
        ) as file:
            mapping = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            "The class mapping JSON file is invalid."
        ) from error

    if not isinstance(mapping, dict) or not mapping:
        raise ValueError(
            "The class mapping must be a non-empty dictionary."
        )

    validated_mapping = {}

    for class_name, index in mapping.items():

        if not isinstance(class_name, str) or not class_name.strip():
            raise ValueError(
                "The class mapping contains an invalid class name."
            )

        if isinstance(index, bool):
            raise ValueError(
                "The class mapping contains an invalid class index."
            )

        try:
            numeric_index = int(index)
        except (ValueError, TypeError):
            raise ValueError(
                f"Invalid class index for {class_name}."
            )

        if numeric_index < 0:
            raise ValueError(
                f"Negative class index for {class_name}."
            )

        validated_mapping[class_name] = numeric_index

    indices = sorted(validated_mapping.values())

    if len(indices) != len(set(indices)):
        raise ValueError(
            "Duplicate class indices were found in class_mapping.json."
        )

    if indices != list(range(len(indices))):
        raise ValueError(
            "Class indices must be continuous and start from zero."
        )

    return validated_mapping


class_to_index = load_class_mapping()

class_names = [
    class_name
    for class_name, index in sorted(
        class_to_index.items(),
        key=lambda item: item[1]
    )
]

num_classes = len(class_names)

print("\nSkinAI Classes:")

for index, class_name in enumerate(class_names):
    print(f"{index}: {class_name}")


# ============================================================
# LOAD CHECKPOINT
# ============================================================

def load_checkpoint():

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Trained SkinAI model not found: {MODEL_PATH}"
        )

    try:
        try:
            checkpoint = torch.load(
                MODEL_PATH,
                map_location=device,
                weights_only=True
            )

        except TypeError:
            # Compatibility with older PyTorch versions.
            checkpoint = torch.load(
                MODEL_PATH,
                map_location=device
            )

    except Exception as error:
        raise RuntimeError(
            "Unable to load the trained SkinAI checkpoint."
        ) from error

    if not isinstance(checkpoint, dict):
        raise ValueError(
            "The model checkpoint has an unexpected format."
        )

    if "model_state_dict" in checkpoint:
        state_dict = checkpoint["model_state_dict"]
    else:
        # Also supports a checkpoint containing only model weights.
        state_dict = checkpoint

    if not isinstance(state_dict, dict) or not state_dict:
        raise ValueError(
            "The checkpoint does not contain valid model weights."
        )

    return state_dict


# ============================================================
# LOAD VISION TRANSFORMER
# ============================================================

def load_model():

    model_instance = vit_b_16(weights=None)

    model_instance.heads.head = nn.Linear(
        model_instance.heads.head.in_features,
        num_classes
    )

    state_dict = load_checkpoint()

    try:
        model_instance.load_state_dict(
            state_dict,
            strict=True
        )

    except RuntimeError as error:
        raise RuntimeError(
            "The trained checkpoint does not match the SkinAI "
            "ViT architecture or class mapping. Check that the "
            "correct model and class_mapping.json are being used."
        ) from error

    model_instance = model_instance.to(device)

    model_instance.eval()

    return model_instance


model = load_model()

print("\nSkinAI ViT model loaded successfully!")


# ============================================================
# IMAGE TRANSFORMATION
# ============================================================

transform = transforms.Compose([
    transforms.Resize(
        (IMAGE_SIZE, IMAGE_SIZE)
    ),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# ============================================================
# VIT TARGET LAYER
# ============================================================

target_layers = [
    model.encoder.layers[-1].ln_1
]


# ============================================================
# VIT TOKEN RESHAPING
# ============================================================

def reshape_transform(
    tensor,
    height=PATCH_HEIGHT,
    width=PATCH_WIDTH
):
    """
    Convert ViT token output into a spatial feature map.

    Removes the classification token and reshapes the remaining
    patch tokens into a 14 x 14 feature map.
    """

    if tensor.ndim != 3:
        raise ValueError(
            "Unexpected ViT feature tensor dimensions."
        )

    batch_size = tensor.size(0)
    feature_dimension = tensor.size(2)

    patch_tokens = tensor[:, 1:, :]

    expected_tokens = height * width

    if patch_tokens.size(1) != expected_tokens:
        raise ValueError(
            "Unexpected number of ViT patch tokens. "
            "Check the image size and model architecture."
        )

    result = patch_tokens.reshape(
        batch_size,
        height,
        width,
        feature_dimension
    )

    result = result.permute(
        0,
        3,
        1,
        2
    )

    return result


# ============================================================
# IMAGE VALIDATION
# ============================================================

def load_and_prepare_image(image_path):
    """
    Validate the supplied image and prepare RGB and tensor versions.
    """

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    if not image_path.is_file():
        raise ValueError(
            "The supplied image path is not a file."
        )

    try:
        with Image.open(image_path) as source_image:

            image = ImageOps.exif_transpose(
                source_image
            ).convert("RGB")

            if image.width < 1 or image.height < 1:
                raise ValueError(
                    "The image has invalid dimensions."
                )

            image = image.resize(
                (IMAGE_SIZE, IMAGE_SIZE),
                Image.Resampling.BILINEAR
            )

    except (OSError, ValueError) as error:
        raise ValueError(
            "Unable to open the supplied image. "
            "Please use a valid JPG, JPEG or PNG image."
        ) from error

    rgb_image = np.asarray(
        image,
        dtype=np.float32
    ) / 255.0

    input_tensor = transform(
        image
    ).unsqueeze(0).to(device)

    return rgb_image, input_tensor


# ============================================================
# PREDICTION VALIDATION
# ============================================================

def get_prediction(input_tensor):

    model.eval()

    with torch.no_grad():

        outputs = model(input_tensor)

        if outputs.ndim != 2:
            raise RuntimeError(
                "The model returned an unexpected prediction shape."
            )

        if outputs.shape[1] != num_classes:
            raise RuntimeError(
                "The model output does not match the class mapping."
            )

        if not torch.isfinite(outputs).all():
            raise RuntimeError(
                "The model returned invalid prediction values."
            )

        probabilities = torch.softmax(
            outputs,
            dim=1
        )

        confidence, predicted_index = torch.max(
            probabilities,
            dim=1
        )

    predicted_index = int(predicted_index.item())

    confidence = float(confidence.item() * 100)

    if not 0 <= predicted_index < len(class_names):
        raise RuntimeError(
            "The model returned an invalid predicted class."
        )

    if not math.isfinite(confidence):
        raise RuntimeError(
            "The model returned an invalid confidence score."
        )

    predicted_class = class_names[predicted_index]

    return predicted_class, predicted_index, confidence


# ============================================================
# GENERATE GRAD-CAM HEATMAP
# ============================================================

def generate_heatmap(image_path):
    """
    Generate a ViT prediction and Grad-CAM visualization.

    Returns:
        prediction: Predicted class name.
        confidence: Model output score expressed as a percentage.
        heatmap_path: Absolute path to the saved heatmap.

    Important:
        The confidence value is a model score, not a calibrated
        probability or confirmed medical diagnosis.
    """

    image_path = Path(image_path)

    # --------------------------------------------------------
    # LOAD IMAGE
    # --------------------------------------------------------

    rgb_image, input_tensor = load_and_prepare_image(
        image_path
    )

    # --------------------------------------------------------
    # PREDICTION
    # --------------------------------------------------------

    predicted_class, predicted_index, confidence = get_prediction(
        input_tensor
    )

    # --------------------------------------------------------
    # GENERATE GRAD-CAM
    # --------------------------------------------------------

    model.eval()

    targets = [
        ClassifierOutputTarget(predicted_index)
    ]

    try:

        with GradCAM(
            model=model,
            target_layers=target_layers,
            reshape_transform=reshape_transform
        ) as cam:

            grayscale_cam = cam(
                input_tensor=input_tensor,
                targets=targets
            )

    except Exception as error:

        raise RuntimeError(
            "Grad-CAM could not generate the heatmap. "
            "Check the model, target layer and Grad-CAM installation."
        ) from error

    if grayscale_cam is None or len(grayscale_cam) == 0:
        raise RuntimeError(
            "Grad-CAM returned an empty heatmap."
        )

    grayscale_cam = grayscale_cam[0]

    if not np.isfinite(grayscale_cam).all():
        raise RuntimeError(
            "Grad-CAM returned invalid heatmap values."
        )

    grayscale_cam = np.clip(
        grayscale_cam,
        0.0,
        1.0
    )

    # --------------------------------------------------------
    # CREATE HEATMAP OVERLAY
    # --------------------------------------------------------

    visualization = show_cam_on_image(
        rgb_image,
        grayscale_cam,
        use_rgb=True
    )

    if visualization is None or visualization.size == 0:
        raise RuntimeError(
            "Unable to create the Grad-CAM visualization."
        )

    # --------------------------------------------------------
    # SAVE HEATMAP
    # --------------------------------------------------------

    XAI_OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        XAI_OUTPUT_DIR /
        f"{image_path.stem}_heatmap.jpg"
    )

    visualization_bgr = cv2.cvtColor(
        visualization,
        cv2.COLOR_RGB2BGR
    )

    saved = cv2.imwrite(
        str(output_path),
        visualization_bgr
    )

    if not saved or not output_path.is_file():
        raise RuntimeError(
            "Unable to save the Grad-CAM heatmap."
        )

    # --------------------------------------------------------
    # RETURN RESULT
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

    try:

        result = generate_heatmap(
            image_path
        )

        print("\nPrediction")
        print("-" * 40)

        print(
            "Predicted Class:",
            result["prediction"]
        )

        print(
            f"Model Output Score: "
            f"{result['confidence']:.2f}%"
        )

        print(
            "\nHeatmap saved at:"
        )

        print(
            result["heatmap_path"]
        )

        print("\nXAI generation completed successfully.")

    except Exception as error:

        print("\nXAI generation failed:")
        print(str(error))
