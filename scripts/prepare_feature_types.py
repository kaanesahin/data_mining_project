
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "data" / "metadata"

parser = argparse.ArgumentParser()
parser.add_argument(
    "--dataset",
    type=Path,
    default=ROOT / "data/raw/nsch_2023_ml_ready_full.csv"
)
args = parser.parse_args()

# Read current dataset columns
columns = pd.read_csv(args.dataset, nrows=0).columns.tolist()

# Read existing feature definitions
metadata = pd.read_csv(
    METADATA / "feature_types.csv",
    keep_default_na=False,
    dtype=str
)

# Read exclusion table
exclusion = pd.read_csv(
    METADATA / "exclusion_table.csv"
)

# Check required fields
required_fields = {"column", "type", "reason"}

if not required_fields.issubset(metadata.columns):
    raise ValueError("Required metadata fields are missing.")

if metadata["column"].duplicated().any():
    raise ValueError("Duplicate feature definitions found.")

# Identify excluded variables
excluded = {"child_id", "flourishing_all4"}
excluded.update(exclusion["column"].dropna())

# Identify model input candidates
model_columns = [
    column for column in columns
    if column not in excluded
]

# Preserve existing feature definitions
features = pd.DataFrame({"column": model_columns})

features = features.merge(
    metadata[["column", "type", "reason"]],
    on="column",
    how="left",
    validate="one_to_one"
)

features = features.fillna("")

# Identify features requiring classification
valid_types = {"continuous", "categorical"}

pending = features[
    ~features["type"].isin(valid_types)
    | features["reason"].str.strip().eq("")
]

# Identify new and obsolete features
new_columns = set(model_columns) - set(metadata["column"])
obsolete_columns = set(metadata["column"]) - set(model_columns)

# Save draft without modifying current metadata
features.to_csv(
    METADATA / "feature_types_draft.csv",
    index=False,
    encoding="utf-8"
)

# Save features requiring further review
pending.to_csv(
    METADATA / "pending_features.csv",
    index=False,
    encoding="utf-8"
)

# Display summary
print("\n--- Feature Metadata Preparation ---")
print("Dataset columns:", len(columns))
print("Excluded columns:", len(set(columns) & excluded))
print("Model input features:", len(features))

print("Continuous:", (features["type"] == "continuous").sum())
print("Categorical:", (features["type"] == "categorical").sum())

print("New features:", len(new_columns))
print("Obsolete features:", len(obsolete_columns))
print("Pending classification:", len(pending))

if new_columns:
    print("\nNew features requiring review:")
    for column in sorted(new_columns):
        print(column)

if obsolete_columns:
    print("\nObsolete features:")
    for column in sorted(obsolete_columns):
        print(column)

print("\nDraft metadata created successfully.")
print("Existing feature_types.csv was not modified.")
print("Source verification must be performed separately.")
