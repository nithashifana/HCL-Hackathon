
import pandas as pd
from pathlib import Path

# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_PATH = BASE_DIR / "it_tickets_cleaned.csv"

OUTPUT_PATH = BASE_DIR / "it_tickets_features.csv"

# ==========================================
# LOAD DATASET
# ==========================================

df = pd.read_csv(INPUT_PATH)

print("Original dataset shape:", df.shape)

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
# 1. COMBINED TEXT
# ==========================================

df["combined_text"] = (
    df["title"].str.strip()
    + " "
    + df["description"].str.strip()
)

# ==========================================
# 2. RETRIEVAL TEXT
# ==========================================

df["retrieval_text"] = (
    df["combined_text"]
    + " "
    + df["affected_service"]
    + " "
    + df["error_code"]
).str.strip()

# ==========================================
# 3. DESCRIPTION LENGTH
# ==========================================

df["description_length"] = (
    df["description"].str.len()
)

# ==========================================
# 4. TITLE LENGTH
# ==========================================

df["title_length"] = (
    df["title"].str.len()
)

# ==========================================
# 5. WORD COUNT
# ==========================================

df["word_count"] = (
    df["description"]
    .str.split()
    .str.len()
)

# ==========================================
# 6. ERROR CODE AVAILABILITY
# ==========================================

df["has_error_code"] = (
    df["error_code"]
    .ne("")
    .astype(int)
)

# ==========================================
# 7. IMPACT SCORE
# ==========================================

impact_mapping = {
    "individual": 1,
    "department": 2,
    "organization": 3
}

df["impact_score"] = (
    df["impact"]
    .str.strip()
    .str.lower()
    .map(impact_mapping)
)

# ==========================================
# 8. URGENCY SCORE
# ==========================================

urgency_mapping = {
    "low": 1,
    "medium": 2,
    "high": 3
}

df["urgency_score"] = (
    df["urgency"]
    .str.strip()
    .str.lower()
    .map(urgency_mapping)
)

# Validate numerical mappings

for column in ["impact_score", "urgency_score"]:

    if df[column].isna().any():

        original_column = column.replace("_score", "")

        invalid_values = df.loc[
            df[column].isna(),
            original_column
        ].unique()

        raise ValueError(
            f"Unknown values in {original_column}: "
            f"{invalid_values}"
        )

    df[column] = df[column].astype(int)

# ==========================================
# CONVERT CREATION TIMESTAMP
# ==========================================

df["created_at"] = pd.to_datetime(
    df["created_at"],
    errors="raise"
)

# ==========================================
# 9. CREATED HOUR
# ==========================================

df["created_hour"] = (
    df["created_at"].dt.hour
)

# ==========================================
# 10. CREATED DAY
# ==========================================

df["created_day"] = (
    df["created_at"].dt.dayofweek
)

# Monday = 0
# Sunday = 6

# ==========================================
# 11. WEEKEND INDICATOR
# ==========================================

df["is_weekend"] = (
    df["created_day"]
    .isin([5, 6])
    .astype(int)
)

# ==========================================
# ENGINEERED FEATURE LIST
# ==========================================

engineered_features = [
    "combined_text",
    "retrieval_text",
    "description_length",
    "title_length",
    "word_count",
    "has_error_code",
    "impact_score",
    "urgency_score",
    "created_hour",
    "created_day",
    "is_weekend"
]

# ==========================================
# VALIDATE FEATURES
# ==========================================

assert len(df) == 2000

assert df["ticket_id"].is_unique

assert not df[
    engineered_features
].isnull().any().any()

assert df["has_error_code"].isin([0, 1]).all()

assert df["is_weekend"].isin([0, 1]).all()

assert df["created_hour"].between(0, 23).all()

assert df["created_day"].between(0, 6).all()

assert df.shape[1] == 32

# ==========================================
# SAVE FEATURE DATASET
# ==========================================

df.to_csv(OUTPUT_PATH, index=False)

# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n===== FEATURE ENGINEERING SUMMARY =====")

print("\nFinal dataset shape:")
print(df.shape)

print("\nNew features added:")
for feature in engineered_features:
    print(feature)

print("\nImpact score distribution:")
print(df["impact_score"].value_counts())

print("\nUrgency score distribution:")
print(df["urgency_score"].value_counts())

print("\nError code availability:")
print(df["has_error_code"].value_counts())

print("\nEngineered feature statistics:")

print(
    df[
        [
            "description_length",
            "title_length",
            "word_count",
            "impact_score",
            "urgency_score",
            "created_hour",
            "created_day",
            "is_weekend"
        ]
    ].describe()
)

print("\nMissing values in new features:")
print(df[engineered_features].isnull().sum())

print("\nSample engineered features:")
print(
    df[
        ["ticket_id"] + engineered_features
    ].head().to_string(index=False)
)

print("\nAll feature validation checks passed.")

print("\nFeature engineering completed successfully!")

print("\nDataset saved to:")
print(OUTPUT_PATH)
