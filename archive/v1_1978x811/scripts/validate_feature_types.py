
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

# Read dataset column names dynamically
columns = pd.read_csv(args.dataset, nrows=0).columns.tolist()

# Read final feature metadata
metadata = pd.read_csv(
    METADATA / "feature_types.csv",
    keep_default_na=False,
    dtype=str
)

# Read exclusion table
exclusion = pd.read_csv(
    METADATA / "exclusion_table.csv"
)

# Check required metadata fields
required_fields = {"column", "type", "reason"}

if not required_fields.issubset(metadata.columns):
    raise ValueError("Required metadata fields are missing.")

# Identify excluded features
excluded = {"child_id", "flourishing_all4"}
excluded.update(exclusion["column"].dropna())

# Identify model input candidates
model_columns = set(columns) - excluded
metadata_columns = set(metadata["column"])

# Check duplicate feature definitions
duplicates = metadata[
    metadata["column"].duplicated(keep=False)
]

# Check missing and unexpected columns
missing_columns = model_columns - metadata_columns
unexpected_columns = metadata_columns - model_columns

# Check excluded columns in metadata
excluded_in_metadata = metadata_columns & excluded

# Check valid feature types and reasons
valid_types = {"continuous", "categorical"}

invalid_types = metadata[
    ~metadata["type"].isin(valid_types)
]

empty_reasons = metadata[
    metadata["reason"].str.strip().eq("")
]

# Display validation summary
print("\n--- Feature Metadata Validation ---")
print("Dataset columns:", len(columns))
print("Excluded columns:", len(set(columns) & excluded))
print("Expected model features:", len(model_columns))
print("Metadata rows:", len(metadata))

print("\n--- Feature Types ---")
print("Continuous:", (metadata["type"] == "continuous").sum())
print("Categorical:", (metadata["type"] == "categorical").sum())

print("\n--- Validation Checks ---")
print("Duplicate entries:", len(duplicates))
print("Missing columns:", len(missing_columns))
print("Unexpected columns:", len(unexpected_columns))
print("Excluded columns in metadata:", len(excluded_in_metadata))
print("Invalid types:", len(invalid_types))
print("Empty reasons:", len(empty_reasons))

# Display problematic columns
if not duplicates.empty:
    print("\nDuplicates:", duplicates["column"].tolist())

if missing_columns:
    print("\nMissing:", sorted(missing_columns))

if unexpected_columns:
    print("\nUnexpected:", sorted(unexpected_columns))

if excluded_in_metadata:
    print("\nExcluded:", sorted(excluded_in_metadata))

if not invalid_types.empty:
    print("\nInvalid types:", invalid_types["column"].tolist())

if not empty_reasons.empty:
    print("\nEmpty reasons:", empty_reasons["column"].tolist())

# Final validation result
if (
    not duplicates.empty
    or missing_columns
    or unexpected_columns
    or excluded_in_metadata
    or not invalid_types.empty
    or not empty_reasons.empty
):
    print("\nStructural validation failed.")
    raise SystemExit(1)

print("\nStructural validation passed.")
print("Source verification is still required.")
