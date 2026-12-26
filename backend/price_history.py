
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "dataset" / "product_prices.csv"


def get_price_history(product_name):
    """
    Get historical price information for a product.
    """

    df = pd.read_csv(DATA_PATH)

    # Validate product
    product_data = df[
        df["product_name"].str.lower() == product_name.lower()
    ].copy()

    if product_data.empty:
        raise ValueError("Product not found.")

    product_data["date"] = pd.to_datetime(product_data["date"])

    product_data = product_data.sort_values("date")

    prices = product_data["price"]

    first_price = float(prices.iloc[0])
    latest_price = float(prices.iloc[-1])

    if latest_price > first_price:
        trend = "INCREASING"
    elif latest_price < first_price:
        trend = "DECREASING"
    else:
        trend = "STABLE"

    return {
        "product_name": product_name,
        "total_records": int(len(product_data)),
        "lowest_price": round(float(prices.min()), 2),
        "highest_price": round(float(prices.max()), 2),
        "average_price": round(float(prices.mean()), 2),
        "first_price": round(first_price, 2),
        "latest_price": round(latest_price, 2),
        "trend": trend,
        "history": [
            {
                "date": row["date"].strftime("%Y-%m-%d"),
                "seller": row["seller"],
                "price": round(float(row["price"]), 2)
            }
            for _, row in product_data.iterrows()
        ]
    }
