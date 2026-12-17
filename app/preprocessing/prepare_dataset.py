import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

# ---------------------------------------
# Paths
# ---------------------------------------

BASE_DIR = Path("data/raw/HAM10000")

METADATA_FILE = BASE_DIR / "ham10000_metadata_2026-09-18.csv"
IMAGE_DIR = BASE_DIR / "Images"

OUTPUT_DIR = Path("data/processed")

# ---------------------------------------
# Create output directory
# ---------------------------------------

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------
# Load metadata
# ---------------------------------------

df = pd.read_csv(METADATA_FILE)

print("Total records:", len(df))

# ---------------------------------------
# Keep required columns
# ---------------------------------------

df = df[
    [
        "isic_id",
        "diagnosis_2"
    ]
].copy()

# ---------------------------------------
# Remove missing labels
# ---------------------------------------

df = df.dropna(subset=["diagnosis_2"])

print("Records after cleaning:", len(df))

# ---------------------------------------
# Check classes
# ---------------------------------------

print("\nClass distribution:")
print(df["diagnosis_2"].value_counts())

# ---------------------------------------
# Create image paths
# ---------------------------------------

df["image_path"] = df["isic_id"].apply(
    lambda x: str(IMAGE_DIR / f"{x}.jpg")
)

# ---------------------------------------
# Verify images exist
# ---------------------------------------

df["image_exists"] = df["image_path"].apply(
    lambda x: Path(x).exists()
)

missing = (~df["image_exists"]).sum()

print("\nMissing images:", missing)

# Keep only existing images
df = df[df["image_exists"]].copy()

# Remove helper column
df.drop(columns=["image_exists"], inplace=True)

# ---------------------------------------
# Create numeric labels
# ---------------------------------------

classes = sorted(df["diagnosis_2"].unique())

class_to_index = {
    class_name: index
    for index, class_name in enumerate(classes)
}

df["label"] = df["diagnosis_2"].map(class_to_index)

# ---------------------------------------
# Train / Validation / Test split
# ---------------------------------------

train_df, temp_df = train_test_split(
    df,
    test_size=0.20,
    random_state=42,
    stratify=df["label"]
)

val_df, test_df = train_test_split(
    temp_df,
    test_size=0.50,
    random_state=42,
    stratify=temp_df["label"]
)

# ---------------------------------------
# Save datasets
# ---------------------------------------

train_df.to_csv(
    OUTPUT_DIR / "train.csv",
    index=False
)

val_df.to_csv(
    OUTPUT_DIR / "validation.csv",
    index=False
)

test_df.to_csv(
    OUTPUT_DIR / "test.csv",
    index=False
)

# ---------------------------------------
# Save class mapping
# ---------------------------------------

class_mapping = pd.DataFrame({
    "label": list(range(len(classes))),
    "class_name": classes
})

class_mapping.to_csv(
    OUTPUT_DIR / "class_mapping.csv",
    index=False
)

# ---------------------------------------
# Results
# ---------------------------------------

print("\nDataset preparation completed!")

print("\nClasses:")
for index, class_name in enumerate(classes):
    print(f"{index}: {class_name}")

print("\nDataset sizes:")
print("Training   :", len(train_df))
print("Validation :", len(val_df))
print("Testing    :", len(test_df))

print("\nFiles created:")
print(OUTPUT_DIR / "train.csv")
print(OUTPUT_DIR / "validation.csv")
print(OUTPUT_DIR / "test.csv")
print(OUTPUT_DIR / "class_mapping.csv")