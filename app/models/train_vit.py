import json
from pathlib import Path

import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from torchvision.models import vit_b_16, ViT_B_16_Weights


# ============================================================
# 1. PATHS
# ============================================================

BASE_DIR = Path(".")

TRAIN_CSV = BASE_DIR / "data/processed/train.csv"
VAL_CSV = BASE_DIR / "data/processed/validation.csv"

MODEL_DIR = BASE_DIR / "models/trained"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "skinai_vit_best.pth"
CLASS_MAPPING_PATH = MODEL_DIR / "class_mapping.json"


# ============================================================
# 2. DEVICE
# ============================================================

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print("Device:", device)


# ============================================================
# 3. LOAD DATA
# ============================================================

train_df = pd.read_csv(TRAIN_CSV)
val_df = pd.read_csv(VAL_CSV)

print("Training images:", len(train_df))
print("Validation images:", len(val_df))


# ============================================================
# 4. CLASS MAPPING
# ============================================================

class_names = sorted(train_df["diagnosis_2"].unique())

class_to_index = {
    class_name: index
    for index, class_name in enumerate(class_names)
}

train_df["label"] = train_df["diagnosis_2"].map(class_to_index)
val_df["label"] = val_df["diagnosis_2"].map(class_to_index)

print("\nClasses:")

for index, class_name in enumerate(class_names):
    print(f"{index}: {class_name}")

with open(CLASS_MAPPING_PATH, "w", encoding="utf-8") as f:
    json.dump(class_to_index, f, indent=4, ensure_ascii=False)


# ============================================================
# 5. IMAGE TRANSFORMS
# ============================================================

weights = ViT_B_16_Weights.DEFAULT

train_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomVerticalFlip(),
    transforms.RandomRotation(15),
    transforms.ColorJitter(
        brightness=0.2,
        contrast=0.2,
        saturation=0.2
    ),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

val_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


# ============================================================
# 6. DATASET CLASS
# ============================================================

class SkinDataset(Dataset):

    def __init__(self, dataframe, transform=None):
        self.dataframe = dataframe.reset_index(drop=True)
        self.transform = transform

    def __len__(self):
        return len(self.dataframe)

    def __getitem__(self, index):

        row = self.dataframe.iloc[index]

        image_path = row["image_path"]
        label = int(row["label"])

        image = Image.open(image_path).convert("RGB")

        if self.transform:
            image = self.transform(image)

        return image, label


# ============================================================
# 7. CREATE DATASETS
# ============================================================

train_dataset = SkinDataset(
    train_df,
    transform=train_transform
)

val_dataset = SkinDataset(
    val_df,
    transform=val_transform
)


# ============================================================
# 8. DATA LOADERS
# ============================================================

# Small batch size because we are using CPU.

BATCH_SIZE = 8

train_loader = DataLoader(
    train_dataset,
    batch_size=BATCH_SIZE,
    shuffle=True,
    num_workers=0
)

val_loader = DataLoader(
    val_dataset,
    batch_size=BATCH_SIZE,
    shuffle=False,
    num_workers=0
)


# ============================================================
# 9. CREATE VISION TRANSFORMER
# ============================================================

print("\nLoading pretrained Vision Transformer...")

model = vit_b_16(weights=weights)


# ============================================================
# 10. REPLACE CLASSIFIER
# ============================================================

num_classes = len(class_names)

model.heads.head = nn.Linear(
    model.heads.head.in_features,
    num_classes
)

model = model.to(device)


# ============================================================
# 11. CLASS WEIGHTS
# ============================================================

class_counts = train_df["label"].value_counts().sort_index()

total_samples = len(train_df)

class_weights = total_samples / (
    len(class_names) * class_counts
)

class_weights = torch.tensor(
    class_weights.values,
    dtype=torch.float32
).to(device)

print("\nClass weights:")

for i, weight in enumerate(class_weights):
    print(f"{i}: {weight.item():.4f}")


# ============================================================
# 12. LOSS FUNCTION
# ============================================================

criterion = nn.CrossEntropyLoss(
    weight=class_weights
)


# ============================================================
# 13. OPTIMIZER
# ============================================================

optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=1e-4,
    weight_decay=1e-4
)


# ============================================================
# 14. TRAINING SETTINGS
# ============================================================

EPOCHS = 5

best_f1 = 0.0


# ============================================================
# 15. TRAINING LOOP
# ============================================================

for epoch in range(EPOCHS):

    print("\n" + "=" * 60)
    print(f"Epoch {epoch + 1}/{EPOCHS}")
    print("=" * 60)

    # --------------------------------------------------------
    # TRAIN
    # --------------------------------------------------------

    model.train()

    train_predictions = []
    train_labels = []

    running_loss = 0.0

    for batch_index, (images, labels) in enumerate(train_loader):

        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()

        outputs = model(images)

        loss = criterion(outputs, labels)

        loss.backward()

        optimizer.step()

        running_loss += loss.item()

        predictions = torch.argmax(outputs, dim=1)

        train_predictions.extend(
            predictions.cpu().numpy()
        )

        train_labels.extend(
            labels.cpu().numpy()
        )

        if (batch_index + 1) % 100 == 0:
            print(
                f"Batch {batch_index + 1}/{len(train_loader)} "
                f"Loss: {loss.item():.4f}"
            )

    train_loss = running_loss / len(train_loader)

    train_accuracy = accuracy_score(
        train_labels,
        train_predictions
    )

    train_f1 = f1_score(
        train_labels,
        train_predictions,
        average="macro",
        zero_division=0
    )


    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    model.eval()

    val_predictions = []
    val_labels = []

    val_running_loss = 0.0

    with torch.no_grad():

        for images, labels in val_loader:

            images = images.to(device)
            labels = labels.to(device)

            outputs = model(images)

            loss = criterion(outputs, labels)

            val_running_loss += loss.item()

            predictions = torch.argmax(
                outputs,
                dim=1
            )

            val_predictions.extend(
                predictions.cpu().numpy()
            )

            val_labels.extend(
                labels.cpu().numpy()
            )

    val_loss = val_running_loss / len(val_loader)

    val_accuracy = accuracy_score(
        val_labels,
        val_predictions
    )

    val_precision = precision_score(
        val_labels,
        val_predictions,
        average="macro",
        zero_division=0
    )

    val_recall = recall_score(
        val_labels,
        val_predictions,
        average="macro",
        zero_division=0
    )

    val_f1 = f1_score(
        val_labels,
        val_predictions,
        average="macro",
        zero_division=0
    )


    # --------------------------------------------------------
    # RESULTS
    # --------------------------------------------------------

    print("\nTraining Results")
    print("----------------")
    print(f"Loss      : {train_loss:.4f}")
    print(f"Accuracy  : {train_accuracy:.4f}")
    print(f"Macro F1  : {train_f1:.4f}")

    print("\nValidation Results")
    print("------------------")
    print(f"Loss      : {val_loss:.4f}")
    print(f"Accuracy  : {val_accuracy:.4f}")
    print(f"Precision : {val_precision:.4f}")
    print(f"Recall    : {val_recall:.4f}")
    print(f"Macro F1  : {val_f1:.4f}")


    # --------------------------------------------------------
    # SAVE BEST MODEL
    # --------------------------------------------------------

    if val_f1 > best_f1:

        best_f1 = val_f1

        torch.save(
            {
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "num_classes": num_classes,
                "best_val_f1": best_f1
            },
            MODEL_PATH
        )

        print("\n✅ Best model saved!")
        print("Path:", MODEL_PATH)


# ============================================================
# 16. TRAINING COMPLETE
# ============================================================

print("\n" + "=" * 60)
print("TRAINING COMPLETED")
print("=" * 60)

print("Best Validation Macro F1:", best_f1)

print("\nModel saved at:")
print(MODEL_PATH)

print("\nClass mapping saved at:")
print(CLASS_MAPPING_PATH)