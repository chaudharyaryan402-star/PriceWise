
import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CSV_PATH = ROOT / "dataset" / "product_prices.csv"
DB_PATH = ROOT / "dataset" / "live_prices.db"
OUTPUT_PATH = ROOT / "dataset" / "combined_price_history.csv"

# 1. Read existing historical CSV
csv_df = pd.read_csv(CSV_PATH)

csv_df["source"] = "historical_csv"
csv_df["checked_at"] = None

# 2. Read live price history from SQLite
connection = sqlite3.connect(DB_PATH)

live_df = pd.read_sql_query(
    """
    SELECT
        product_name,
        platform AS seller,
        price,
        checked_at
    FROM live_history
    """,
    connection
)

connection.close()

live_df["source"] = "live_database"
live_df["date"] = pd.to_datetime(
    live_df["checked_at"], utc=True
).dt.strftime("%Y-%m-%d")

live_df["discount"] = None
live_df["rating"] = None

# 3. Standardize product names and seller names
for df in [csv_df, live_df]:
    df["product_name"] = (
        df["product_name"]
        .astype(str)
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", " ", regex=True)
    )

    df["seller"] = (
        df["seller"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    df["price"] = pd.to_numeric(
        df["price"], errors="coerce"
    )

# 4. Select common columns
columns = [
    "date",
    "checked_at",
    "product_name",
    "seller",
    "price",
    "discount",
    "rating",
    "source"
]

csv_df = csv_df[columns]
live_df = live_df[columns]

# 5. Combine both datasets
combined = pd.concat(
    [csv_df, live_df],
    ignore_index=True
)

# 6. Validate records
combined["date"] = pd.to_datetime(
    combined["date"], errors="coerce"
)

combined = combined.dropna(
    subset=["date", "product_name", "seller", "price"]
)

combined = combined[combined["price"] > 0]

# 7. Remove exact duplicate observations only
combined = combined.drop_duplicates(
    subset=[
        "date",
        "checked_at",
        "product_name",
        "seller",
        "price",
        "source"
    ]
)

combined = combined.sort_values(
    ["product_name", "date", "seller"]
)

# 8. Save combined dataset
combined["date"] = combined["date"].dt.strftime("%Y-%m-%d")

combined.to_csv(OUTPUT_PATH, index=False)

# 9. Display report
print("\nDATA PREPARATION COMPLETED")
print("--------------------------------")
print("Historical CSV records:", len(csv_df))
print("Live database records:", len(live_df))
print("Combined valid records:", len(combined))
print("Unique products:", combined["product_name"].nunique())

print("\nProducts:")
print(combined["product_name"].value_counts().to_string())

print("\nRecords by source:")
print(combined["source"].value_counts().to_string())

print("\nSaved file:")
print(OUTPUT_PATH)
