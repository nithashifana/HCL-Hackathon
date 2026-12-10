
import pandas as pd
from pathlib import Path

# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_PATH = BASE_DIR / "it_tickets_features.csv"

OUTPUT_DIR = BASE_DIR / "splits"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

# ==========================================
# LOAD DATASET
# ==========================================

df = pd.read_csv(INPUT_PATH)

print("Original dataset shape:", df.shape)

assert df["ticket_id"].is_unique

assert df["scenario_id"].notna().all()

assert (
    df.groupby("scenario_id")["subcategory"]
    .nunique() == 1
).all()

assert (
    df.groupby("scenario_id")["category"]
    .nunique() == 1
).all()

# ==========================================
# GROUP-AWARE DATASET SPLITTING
# ==========================================

train_groups = []
validation_groups = []
test_groups = []

for category_id, category_data in df.groupby("category_id"):

    scenarios = (
        category_data["scenario_id"]
        .drop_duplicates()
        .sample(frac=1, random_state=RANDOM_STATE)
        .tolist()
    )

    total_groups = len(scenarios)

    n_validation = max(1, round(total_groups * 0.15))

    n_test = max(1, round(total_groups * 0.15))

    n_train = total_groups - n_validation - n_test

    assert n_train > 0

    train_groups.extend(
        scenarios[:n_train]
    )

    validation_groups.extend(
        scenarios[n_train:n_train + n_validation]
    )

    test_groups.extend(
        scenarios[n_train + n_validation:]
    )

# ==========================================
# CREATE DATASETS
# ==========================================

train_df = df[
    df["scenario_id"].isin(train_groups)
].copy()

validation_df = df[
    df["scenario_id"].isin(validation_groups)
].copy()

test_df = df[
    df["scenario_id"].isin(test_groups)
].copy()

# Shuffle each split

train_df = train_df.sample(
    frac=1,
    random_state=RANDOM_STATE
).reset_index(drop=True)

validation_df = validation_df.sample(
    frac=1,
    random_state=RANDOM_STATE
).reset_index(drop=True)

test_df = test_df.sample(
    frac=1,
    random_state=RANDOM_STATE
).reset_index(drop=True)

# ==========================================
# VALIDATE DATASET SIZES
# ==========================================

assert (
    len(train_df)
    + len(validation_df)
    + len(test_df)
) == len(df)

# ==========================================
# CHECK TICKET ID LEAKAGE
# ==========================================

train_ids = set(train_df["ticket_id"])

validation_ids = set(validation_df["ticket_id"])

test_ids = set(test_df["ticket_id"])

assert train_ids.isdisjoint(validation_ids)

assert train_ids.isdisjoint(test_ids)

assert validation_ids.isdisjoint(test_ids)

# ==========================================
# CHECK SCENARIO LEAKAGE
# ==========================================

train_scenarios = set(train_df["scenario_id"])

validation_scenarios = set(
    validation_df["scenario_id"]
)

test_scenarios = set(test_df["scenario_id"])

assert train_scenarios.isdisjoint(
    validation_scenarios
)

assert train_scenarios.isdisjoint(
    test_scenarios
)

assert validation_scenarios.isdisjoint(
    test_scenarios
)

# ==========================================
# CHECK MAIN CATEGORY COVERAGE
# ==========================================

all_categories = set(df["category"])

assert set(train_df["category"]) == all_categories

assert set(validation_df["category"]) == all_categories

assert set(test_df["category"]) == all_categories

# ==========================================
# SAVE DATASETS
# ==========================================

train_df.to_csv(
    OUTPUT_DIR / "train.csv",
    index=False
)

validation_df.to_csv(
    OUTPUT_DIR / "validation.csv",
    index=False
)

test_df.to_csv(
    OUTPUT_DIR / "test.csv",
    index=False
)

# ==========================================
# DISPLAY SPLIT SUMMARY
# ==========================================

def print_summary(name, dataset):

    print(f"\n===== {name.upper()} DATASET =====")

    print("Records:", len(dataset))

    print(
        "Percentage:",
        round(len(dataset) / len(df) * 100, 2)
    )

    print("Columns:", len(dataset.columns))

    print(
        "Categories:",
        dataset["category"].nunique()
    )

    print(
        "Subcategories:",
        dataset["subcategory"].nunique()
    )

    print(
        "Technical scenarios:",
        dataset["scenario_id"].nunique()
    )

    print("\nCategory distribution:")
    print(dataset["category"].value_counts())

    print("\nPriority distribution:")
    print(dataset["priority"].value_counts())


print_summary("Training", train_df)

print_summary("Validation", validation_df)

print_summary("Testing", test_df)

# ==========================================
# CHECK UNSEEN SUBCATEGORY LABELS
# ==========================================

train_labels = set(train_df["subcategory"])

unseen_validation_labels = (
    set(validation_df["subcategory"]) - train_labels
)

unseen_test_labels = (
    set(test_df["subcategory"]) - train_labels
)

print("\nUnseen validation subcategories:")
print(sorted(unseen_validation_labels))

print("\nUnseen test subcategories:")
print(sorted(unseen_test_labels))

# ==========================================
# FINAL VALIDATION
# ==========================================

print("\n===== FINAL VALIDATION =====")

print("Ticket ID overlap: 0")

print("Scenario overlap: 0")

print("All main categories preserved.")

print("Dataset splitting completed successfully!")

print("\nFiles saved to:")
print(OUTPUT_DIR)
