
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_PATH = BASE_DIR / "it_tickets_cleaned.csv"

OUTPUT_DIR = BASE_DIR / "eda_charts"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# LOAD DATASET
# ==========================================

df = pd.read_csv(INPUT_PATH)

sns.set_theme(style="whitegrid")

print("Dataset loaded successfully:", df.shape)

# ==========================================
# FUNCTION TO SAVE CHARTS
# ==========================================

def save_chart(filename):

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Chart saved:", filename)

# ==========================================
# 1. CATEGORY DISTRIBUTION
# ==========================================

plt.figure(figsize=(12, 6))

df["category"].value_counts().plot(
    kind="barh",
    color="steelblue"
)

plt.title("IT Ticket Category Distribution")
plt.xlabel("Number of Tickets")
plt.ylabel("Category")

save_chart("01_category_distribution.png")

# ==========================================
# 2. PRIORITY DISTRIBUTION
# ==========================================

priority_counts = (
    df["priority"]
    .value_counts()
    .reindex(["P1", "P2", "P3", "P4"])
)

plt.figure(figsize=(8, 5))

priority_counts.plot(
    kind="bar",
    color=["red", "orange", "gold", "green"]
)

plt.title("Ticket Priority Distribution")
plt.xlabel("Priority")
plt.ylabel("Number of Tickets")
plt.xticks(rotation=0)

save_chart("02_priority_distribution.png")

# ==========================================
# 3. SUBCATEGORY DISTRIBUTION
# ==========================================

plt.figure(figsize=(12, 16))

df["subcategory"].value_counts().sort_values().plot(
    kind="barh",
    color="teal"
)

plt.title("Subcategory Distribution")
plt.xlabel("Number of Tickets")
plt.ylabel("Subcategory")

save_chart("03_subcategory_distribution.png")

# ==========================================
# 4. AVERAGE RESOLUTION TIME BY CATEGORY
# ==========================================

average_resolution = (
    df.groupby("category")["resolution_time_minutes"]
    .mean()
    .sort_values()
)

plt.figure(figsize=(12, 6))

average_resolution.plot(
    kind="barh",
    color="purple"
)

plt.title("Average Historical Resolution Time by Category")
plt.xlabel("Resolution Time (Minutes)")
plt.ylabel("Category")

save_chart("04_resolution_time_by_category.png")

# ==========================================
# 5. ERROR CODE AVAILABILITY
# ==========================================

has_error_code = (
    df["error_code"]
    .fillna("")
    .astype(str)
    .str.strip()
    .ne("")
)

error_counts = [
    int(has_error_code.sum()),
    int((~has_error_code).sum())
]

plt.figure(figsize=(7, 7))

plt.pie(
    error_counts,
    labels=["With Error Code", "Without Error Code"],
    autopct="%1.1f%%",
    colors=["steelblue", "lightgray"],
    startangle=90
)

plt.title("Error Code Availability")

save_chart("05_error_code_availability.png")

# ==========================================
# 6. IMPACT DISTRIBUTION
# ==========================================

plt.figure(figsize=(8, 5))

df["impact"].value_counts().plot(
    kind="bar",
    color="darkcyan"
)

plt.title("Business Impact Distribution")
plt.xlabel("Impact")
plt.ylabel("Number of Tickets")
plt.xticks(rotation=0)

save_chart("06_impact_distribution.png")

# ==========================================
# 7. CATEGORY VS PRIORITY HEATMAP
# ==========================================

category_priority = pd.crosstab(
    df["category"],
    df["priority"]
).reindex(
    columns=["P1", "P2", "P3", "P4"],
    fill_value=0
)

plt.figure(figsize=(10, 7))

sns.heatmap(
    category_priority,
    annot=True,
    fmt="d",
    cmap="Blues"
)

plt.title("Category vs Priority Distribution")
plt.xlabel("Priority")
plt.ylabel("Category")

save_chart("07_category_priority_heatmap.png")

# ==========================================
# 8. DESCRIPTION LENGTH DISTRIBUTION
# ==========================================

description_length = df["description"].str.len()

plt.figure(figsize=(9, 5))

sns.histplot(
    description_length,
    bins=25,
    kde=True,
    color="steelblue"
)

plt.title("Ticket Description Length Distribution")
plt.xlabel("Number of Characters")
plt.ylabel("Number of Tickets")

save_chart("08_description_length.png")

# ==========================================
# 9. HISTORICAL RESOLUTION TIME DISTRIBUTION
# ==========================================

plt.figure(figsize=(9, 5))

sns.histplot(
    df["resolution_time_minutes"],
    bins=25,
    kde=True,
    color="teal"
)

plt.title("Historical Resolution Time Distribution")
plt.xlabel("Resolution Time (Minutes)")
plt.ylabel("Number of Tickets")

save_chart("09_resolution_time_distribution.png")

# ==========================================
# 10. TECHNICAL SCENARIO DISTRIBUTION
# ==========================================

scenario_counts = df["scenario_id"].value_counts()

plt.figure(figsize=(10, 5))

sns.histplot(
    scenario_counts,
    discrete=True,
    color="purple"
)

plt.title("Tickets per Technical Scenario")
plt.xlabel("Number of Tickets per Scenario")
plt.ylabel("Number of Scenarios")

save_chart("10_scenario_distribution.png")

# ==========================================
# FINAL STATISTICAL SUMMARY
# ==========================================

summary = f"""
ALGONOVA DATASET ANALYSIS REPORT

Total Records: {len(df)}
Total Columns: {len(df.columns)}
Main Categories: {df["category"].nunique()}
Subcategories: {df["subcategory"].nunique()}
Technical Scenarios: {df["scenario_id"].nunique()}

Duplicate Ticket IDs:
{df["ticket_id"].duplicated().sum()}

Repeated Descriptions:
{df["description"].duplicated().sum()}

Category Distribution:
{df["category"].value_counts().to_string()}

Priority Distribution:
{df["priority"].value_counts().to_string()}

Tickets with Error Codes:
{has_error_code.sum()}

Average Description Length:
{description_length.mean():.2f} characters

Average Historical Resolution Time:
{df["resolution_time_minutes"].mean():.2f} minutes

Resolution Time Statistics:
{df["resolution_time_minutes"].describe().to_string()}

Data Source: Synthetic

Note:
Historical resolution times are simulated.
They do not represent measured AI-assisted MTTR.
"""

print(summary)

with open(
    OUTPUT_DIR / "eda_summary.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write(summary)

print("\nEDA completed successfully!")
print("All charts saved to:", OUTPUT_DIR)