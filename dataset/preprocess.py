import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

df = pd.read_csv(BASE_DIR / "it_tickets.csv")

# Dataset dimensions
print("\nDataset Shape:")
print(df.shape)

# Column names
print("\nColumn Names:")
print(df.columns.tolist())

# Missing values
print("\nMissing Values:")
print(df.isnull().sum())

# Duplicate records
print("\nDuplicate Rows:")
print(df.duplicated().sum())

# Duplicate ticket IDs
print("\nDuplicate Ticket IDs:")
print(df["ticket_id"].duplicated().sum())

# Category distribution
print("\nCategory Distribution:")
print(df["category"].value_counts())

# Subcategory distribution
print("\nSubcategory Distribution:")
print(df["subcategory"].value_counts())

# Priority distribution
print("\nPriority Distribution:")
print(df["priority"].value_counts())

# Repeated ticket descriptions
print("\nRepeated Descriptions:")
print(df["description"].duplicated().sum())

# Data types
print("\nData Types:")
print(df.dtypes)

# Preview
print("\nFirst Five Records:")
print(df.head())

print("\nDataset inspection completed.")
