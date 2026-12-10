
import pandas as pd
from pathlib import Path

# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_PATH = BASE_DIR / "it_tickets_v2.csv"
OUTPUT_PATH = BASE_DIR / "it_tickets_cleaned.csv"

# ==========================================
# LOAD DATASET
# ==========================================

df = pd.read_csv(INPUT_PATH)

print("Original dataset shape:", df.shape)

# ==========================================
# CLEAN TEXT COLUMNS
# ==========================================

text_columns = df.select_dtypes(
    include=["object", "string"]
).columns

for column in text_columns:

    df[column] = df[column].str.strip()

# ==========================================
# HANDLE OPTIONAL ERROR CODES
# ==========================================

df["error_code"] = (
    df["error_code"]
    .fillna("")
    .astype(str)
    .str.strip()
)

# ==========================================
# CHECK MANDATORY FIELDS
# ==========================================

required_columns = [
    col for col in df.columns
    if col != "error_code"
]

for column in required_columns:

    missing = (
        df[column].isna()
        | df[column].astype(str).str.strip().eq("")
    )

    if missing.any():
        raise ValueError(
            f"Missing required values in {column}"
        )

# ==========================================
# REMOVE EXACT DUPLICATE ROWS
# ==========================================

before = len(df)

df = df.drop_duplicates().copy()

print("Duplicate rows removed:", before - len(df))

# ==========================================
# VALIDATE TICKET IDs
# ==========================================

assert df["ticket_id"].is_unique, (
    "Duplicate ticket IDs found"
)

# ==========================================
# CONVERT TIMESTAMPS
# ==========================================

df["created_at"] = pd.to_datetime(
    df["created_at"],
    errors="raise"
)

df["resolved_at"] = pd.to_datetime(
    df["resolved_at"],
    errors="raise"
)

# ==========================================
# VALIDATE TIMESTAMPS
# ==========================================

assert (
    df["resolved_at"] > df["created_at"]
).all(), "Invalid resolution timestamps"

# ==========================================
# CALCULATE RESOLUTION TIME
# ==========================================

calculated_duration = (
    df["resolved_at"] - df["created_at"]
).dt.total_seconds() / 60

assert (
    calculated_duration
    == df["resolution_time_minutes"]
).all(), "Resolution duration mismatch"

df["resolution_time_minutes"] = (
    calculated_duration.astype(int)
)

# ==========================================
# VALIDATE CATEGORY DISTRIBUTION
# ==========================================

assert len(df) == 2000

assert df["category_id"].nunique() == 8

assert df["category"].nunique() == 8

assert df["subcategory"].nunique() == 48

assert (
    df["category"].value_counts() == 250
).all(), "Unbalanced categories"

assert (
    df.groupby("category_id")["category"]
    .nunique() == 1
).all(), "Inconsistent category mapping"

# ==========================================
# VALIDATE PRIORITIES
# ==========================================

valid_priorities = ["P1", "P2", "P3", "P4"]

assert df["priority"].isin(
    valid_priorities
).all(), "Invalid priority values"

# ==========================================
# FINAL DATASET SUMMARY
# ==========================================

print("\n===== CLEANED DATASET SUMMARY =====")

print("\nDataset shape:", df.shape)

print("\nCategory distribution:")
print(df["category"].value_counts())

print("\nPriority distribution:")
print(df["priority"].value_counts())

print("\nDuplicate ticket IDs:")
print(df["ticket_id"].duplicated().sum())

print("\nRepeated descriptions:")
print(df["description"].duplicated().sum())

print("\nTechnical scenarios:")
print(df["scenario_id"].nunique())

print("\nTickets with error codes:")
print(df["error_code"].ne("").sum())

print("\nAverage historical resolution time:")
print(
    round(df["resolution_time_minutes"].mean(), 2),
    "minutes"
)

print("\nMissing values:")
print(df.isnull().sum())

# ==========================================
# SAVE CLEANED DATASET
# ==========================================

df.to_csv(OUTPUT_PATH, index=False)

print("\nAll validation checks passed.")

print("\nCleaned dataset saved successfully:")
print(OUTPUT_PATH)
