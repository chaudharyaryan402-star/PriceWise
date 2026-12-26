import pandas as pd
from pathlib import Path

dataset_path = (
    Path(__file__).resolve().parent.parent
    / "dataset"
    / "product_prices.csv"
)

df = pd.read_csv(dataset_path)

print("Dataset loaded successfully!")

print("\nFirst 5 records:")
print(df.head())

print("\nDataset shape:")
print(df.shape)

print("\nMissing values:")
print(df.isnull().sum())

print("\nProduct names:")
print(df["product_name"].unique())

print("\nAverage price:")
print(df.groupby("product_name")["price"].mean())