from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "data/metadata"

features = pd.read_csv(
    METADATA / "feature_types_reviewed.csv",
    keep_default_na=False
)

profile = pd.read_csv(
    METADATA / "data_profile.csv"
)

course = pd.read_csv(
    METADATA / "course_feature_review.csv"
)

official = pd.read_csv(
    METADATA / "official_feature_review.csv"
)

# Select remaining unclassified features
pending = features.loc[
    features["type"] == "", ["column"]
].copy()

# Add dataset profile
pending = pending.merge(
    profile[["column", "dtype_raw", "n_unique_mapped"]],
    on="column",
    how="left",
    validate="one_to_one"
)

# Add course variable definitions
pending = pending.merge(
    course[["column", "source_context"]]
    .drop_duplicates("column"),
    on="column",
    how="left"
)

# Add official NSCH definitions
pending = pending.merge(
    official[
        ["column", "description", "response_definition"]
    ].drop_duplicates("column"),
    on="column",
    how="left"
)

pending["proposed_type"] = ""
pending["reason"] = ""

# Save review file
output = METADATA / "remaining_feature_review.csv"

pending.to_csv(
    output,
    index=False,
    encoding="utf-8"
)

print("Remaining features:", len(pending))
print("Review file created:", output)