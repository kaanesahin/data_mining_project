
import pandas as pd
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "data" / "metadata"

parser = argparse.ArgumentParser()
parser.add_argument(
    "--dataset",
    type=Path,
    default=ROOT / "data/raw/nsch_2023_ml_ready_full.csv"
)
args = parser.parse_args()

# Read dataset column names dynamically
columns = pd.read_csv(args.dataset, nrows=0).columns.tolist()

# Read existing metadata
draft = pd.read_csv(
    METADATA / "feature_types_reviewed.csv",
    keep_default_na=False
)

exclusion = pd.read_csv(
    METADATA / "exclusion_table.csv"
)

# Identify excluded features
excluded = {"child_id", "flourishing_all4"}
excluded.update(exclusion["column"].dropna())

# Identify model input candidates
model_columns = [
    column for column in columns
    if column not in excluded
]

# Check duplicate metadata entries
if draft["column"].duplicated().any():
    raise ValueError("Duplicate feature definitions found.")

# Match metadata with current dataset
features = pd.DataFrame({"column": model_columns})

features = features.merge(
    draft[["column", "type", "reason"]],
    on="column",
    how="left",
    validate="one_to_one"
)

features = features.fillna("")

# Check valid feature definitions
valid_types = {"continuous", "categorical"}

pending = features[
    ~features["type"].isin(valid_types)
    | features["reason"].str.strip().eq("")
]

# Detect new dataset columns
new_columns = [
    column for column in model_columns
    if column not in set(draft["column"])
]

# Display validation summary
print("\n--- Feature Metadata Validation ---")
print("Dataset columns:", len(columns))
print("Excluded features:", len(set(columns) & excluded))
print("Model input candidates:", len(features))
print("Continuous:", (features["type"] == "continuous").sum())
print("Categorical:", (features["type"] == "categorical").sum())
print("Pending review:", len(pending))
print("New columns:", len(new_columns))

if new_columns:
    print("\nNew columns requiring classification:")
    for column in new_columns:
        print(column)

if not pending.empty:
    print("\nFinal metadata is not ready.")
    print("Complete the pending feature definitions.")
else:
    print("\nStructural validation passed.")
    print("Source verification is still required.")
