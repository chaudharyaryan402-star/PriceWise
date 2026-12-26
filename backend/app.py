from flask import Flask, jsonify, request
from flask_cors import CORS
from pathlib import Path

import json
import numpy as np
import pandas as pd

from backend.live_prices import get_live_prices
from backend.seller_comparison import compare_seller_prices
from backend.live_history import save_live_history, read_live_history
from backend.price_history import get_price_history


app = Flask(__name__)
CORS(app)

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                "https://pricewiseintelligence.vercel.app"
            ]
        }
    }
)

# ==========================================
# PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "ml" / "price_model.json"

DATA_PATH = BASE_DIR / "dataset" / "product_prices.csv"

CATALOG_PATH = BASE_DIR / "backend" / "catalog" / "iphones.json"


# ==========================================
# LOAD TRAINED MODEL
# ==========================================

with open(MODEL_PATH, "r", encoding="utf-8") as file:
    model_data = json.load(file)

FEATURES = model_data["features"]

INTERCEPT = float(model_data["intercept"])

COEFFICIENTS = np.array(
    model_data["coefficients"],
    dtype=float
)


# ==========================================
# LOAD TRAINING DATASET
# ==========================================

df = pd.read_csv(DATA_PATH)

df["date"] = pd.to_datetime(df["date"])

START_DATE = df["date"].min()

PRODUCTS = df["product_name"].dropna().unique().tolist()

SELLERS = df["seller"].dropna().unique().tolist()


# ==========================================
# RECOMMENDATION FUNCTION
# ==========================================

def generate_recommendation(current_price, predicted_price):

    if predicted_price <= 0:
        raise ValueError("Predicted price must be positive.")

    difference = current_price - predicted_price

    difference_percent = (
        difference / predicted_price
    ) * 100

    if difference_percent >= 10:

        decision = "WAIT"

        explanation = (
            "Current price is significantly higher "
            "than the predicted price."
        )

    elif difference_percent <= -5:

        decision = "BUY NOW"

        explanation = (
            "Current price is below the predicted price."
        )

    else:

        decision = "MONITOR"

        explanation = (
            "Current price is close to the predicted price."
        )

    return {
        "current_price": round(current_price, 2),
        "predicted_price": round(predicted_price, 2),
        "difference": round(difference, 2),
        "difference_percent": round(difference_percent, 2),
        "decision": decision,
        "explanation": explanation
    }


# ==========================================
# EXPLAINABLE AI
# ==========================================

def explain_prediction(feature_values):

    contributions = []

    for feature, coefficient in zip(
        FEATURES, COEFFICIENTS
    ):

        value = float(feature_values.get(feature, 0))

        contribution = float(coefficient * value)

        if value != 0:

            contributions.append({
                "feature": feature,
                "input_value": round(value, 2),
                "coefficient": round(float(coefficient), 4),
                "contribution": round(contribution, 2),
                "impact": (
                    "increases predicted price"
                    if contribution > 0
                    else "decreases predicted price"
                    if contribution < 0
                    else "no impact"
                )
            })

    contributions.sort(
        key=lambda item: abs(item["contribution"]),
        reverse=True
    )

    return {
        "base_price": round(INTERCEPT, 2),
        "top_factors": contributions[:5],
        "explanation": (
            "The model calculates the predicted price "
            "using the base price and feature contributions."
        )
    }


# ==========================================
# PRICE PREDICTION FUNCTION
# ==========================================

def calculate_prediction(data):

    product_name = str(data["product_name"]).strip()
    seller = str(data["seller"]).strip()

    discount = float(data["discount"])
    rating = float(data["rating"])

    prediction_date = pd.to_datetime(
        data["date"],
        errors="raise"
    )

    if pd.isna(prediction_date):
        raise ValueError("Invalid date.")

    if not product_name:
        raise ValueError("Product name is required.")

    if not seller:
        raise ValueError("Seller is required.")

    if not 0 <= discount <= 100:
        raise ValueError("Discount must be between 0 and 100.")

    if not 0 <= rating <= 5:
        raise ValueError("Rating must be between 0 and 5.")

    days_since_start = (
        prediction_date - START_DATE
    ).days

    # Limit extrapolation to the training period
    max_training_days = int(
        (df["date"].max() - START_DATE).days
    )

    safe_days = max(
        0,
        min(days_since_start, max_training_days)
    )

    feature_values = {
        "days_since_start": safe_days,
        "discount": discount,
        "rating": rating
    }

    # Product features
    for product in PRODUCTS:
        feature_values[f"product_name_{product}"] = int(
            product_name == product
        )

    # Seller features
    for store in SELLERS:
        feature_values[f"seller_{store}"] = int(
            seller == store
        )

    # Maintain training feature order
    input_values = np.array([
        feature_values.get(feature, 0)
        for feature in FEATURES
    ], dtype=float)

    predicted_price = float(
        INTERCEPT + np.dot(
            COEFFICIENTS,
            input_values
        )
    )

    warnings = []

    if days_since_start > max_training_days:
        warnings.append(
            "Prediction date is outside the training period. "
            "The date feature has been limited."
        )

    if product_name not in PRODUCTS:
        warnings.append(
            "This product is not in the training dataset. "
            "Prediction may be unreliable."
        )

    if seller not in SELLERS:
        warnings.append(
            "This seller is not in the training dataset."
        )

    if not np.isfinite(predicted_price) or predicted_price <= 0:
        raise ValueError(
            "Model cannot generate a valid price for this product."
        )

    return (
        predicted_price,
        feature_values,
        warnings
    )

# ==========================================
# HOME API
# ==========================================

@app.route("/")
def home():

    return jsonify({
        "status": "success",
        "message": "PriceWise API is running"
    })


# ==========================================
# PRODUCTS API
# ==========================================

@app.route("/api/products", methods=["GET"])
def get_products():

    products = [
        {
            "id": 1,
            "name": "Samsung Galaxy S24",
            "price": 24999,
            "seller": "Amazon"
        },
        {
            "id": 2,
            "name": "HP Laptop",
            "price": 59999,
            "seller": "Flipkart"
        }
    ]

    return jsonify(products)


# ==========================================
# IPHONE CATALOG API
# ==========================================

@app.route("/api/iphones", methods=["GET"])
def get_iphones():

    try:

        with open(
            CATALOG_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            catalog = json.load(file)

        return jsonify({
            "status": "success",
            "brand": catalog.get("brand", "Apple"),
            "products": catalog.get("products", []),
            "storage_variants": catalog.get(
                "storage_variants", []
            )
        })

    except (OSError, json.JSONDecodeError) as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# ==========================================
# PRICE PREDICTION API
# ==========================================

@app.route("/api/predict", methods=["POST"])
def predict_price():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "status": "error",
            "message": "Please provide valid JSON."
        }), 400

    required_fields = [
        "date",
        "product_name",
        "seller",
        "discount",
        "rating"
    ]

    missing_fields = [
        field for field in required_fields
        if field not in data
    ]

    if missing_fields:

        return jsonify({
            "status": "error",
            "message": "Missing required fields.",
            "missing_fields": missing_fields
        }), 400

    try:

        predicted_price, feature_values, warnings = (
            calculate_prediction(data)
        )

        return jsonify({
            "status": "success",
            "product_name": data["product_name"],
            "seller": data["seller"],
            "currency": "INR",
            "model": "Linear Regression",
            "predicted_price": round(predicted_price, 2),
            "explainability": explain_prediction(
                feature_values
            ),
            "warnings": warnings
        })

    except (ValueError, TypeError, KeyError) as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# ==========================================
# RECOMMENDATION API
# ==========================================

@app.route("/api/recommendation", methods=["POST"])
def recommendation():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "status": "error",
            "message": "Please provide valid JSON."
        }), 400

    required_fields = [
        "date",
        "product_name",
        "seller",
        "discount",
        "rating",
        "current_price"
    ]

    missing_fields = [
        field for field in required_fields
        if field not in data
    ]

    if missing_fields:

        return jsonify({
            "status": "error",
            "message": "Missing required fields.",
            "missing_fields": missing_fields
        }), 400

    try:

        current_price = float(data["current_price"])

        if not np.isfinite(current_price) or current_price <= 0:

            raise ValueError(
                "Current price must be greater than zero."
            )

        predicted_price, feature_values, warnings = (
            calculate_prediction(data)
        )

        result = generate_recommendation(
            current_price,
            predicted_price
        )

        return jsonify({
            "status": "success",
            "product_name": data["product_name"],
            "seller": data["seller"],
            "currency": "INR",
            "model": "Linear Regression",
            "current_price": current_price,
            "predicted_price": round(predicted_price, 2),
            "recommendation": result,
            "explainability": explain_prediction(
                feature_values
            ),
            "warnings": warnings
        })

    except (ValueError, TypeError, KeyError) as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# ==========================================
# SELLER COMPARISON API
# ==========================================

@app.route("/api/compare-sellers", methods=["POST"])
def compare_sellers():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "status": "error",
            "message": "Please send valid JSON."
        }), 400

    product_name = data.get("product_name")

    seller_prices = data.get("seller_prices")

    if not product_name or not isinstance(seller_prices, dict):

        return jsonify({
            "status": "error",
            "message": (
                "Product name and seller prices are required."
            )
        }), 400

    try:

        result = compare_seller_prices(
            product_name,
            seller_prices
        )

        return jsonify({
            "status": "success",
            "comparison": result
        })

    except (ValueError, TypeError) as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# ==========================================
# PRICE HISTORY API
# ==========================================

@app.route("/api/price-history", methods=["GET"])
def price_history():

    product_name = request.args.get(
        "product_name", ""
    ).strip()

    if not product_name:

        return jsonify({
            "status": "error",
            "message": "Product name is required."
        }), 400

    try:

        rows = read_live_history(product_name)

        if not rows:

            try:

                result = get_price_history(product_name)

            except ValueError:

                result = {
                    "history": [],
                    "lowest_price": None,
                    "highest_price": None,
                    "average_price": None,
                    "trend": "Collecting data"
                }

            return jsonify({
                "status": "success",
                "price_history": result
            })

        prices = [
            float(row["price"])
            for row in rows
        ]

        return jsonify({
            "status": "success",
            "price_history": {
                "history": rows,
                "lowest_price": min(prices),
                "highest_price": max(prices),
                "average_price": round(
                    sum(prices) / len(prices), 2
                ),
                "trend": "Collecting data"
            }
        })

    except Exception as error:

        app.logger.exception("Price history failed")

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# ==========================================
# LIVE PRICE SEARCH API
# ==========================================

@app.route("/api/live-prices", methods=["POST"])
def live_prices():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "status": "error",
            "message": "Please provide valid JSON."
        }), 400

    product_name = data.get("product_name", "")

    if not isinstance(product_name, str):

        return jsonify({
            "status": "error",
            "message": "Invalid product name."
        }), 400

    product_name = product_name.strip()

    if not product_name:

        return jsonify({
            "status": "error",
            "message": "Product name is required."
        }), 400

    try:

        results = get_live_prices(product_name)

        if not results:

            return jsonify({
                "status": "error",
                "message": "No products found."
            }), 404

        for item in results:

            if isinstance(item, dict):

                history_results = item.get("results", [])

                if isinstance(history_results, list) and history_results:

                    try:

                        save_live_history(
                            product_name,
                            history_results
                        )

                    except Exception:
                        app.logger.exception(
                            "Could not save live history"
                        )

        return jsonify({
            "status": "success",
            "product_name": product_name,
            "currency": "INR",
            "live_prices": results
        })

    except Exception as error:

        app.logger.exception("Live search failed")

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 502


# ==========================================
# START FLASK SERVER
# ==========================================

@app.route("/api/mobiles", methods=["GET"])
def get_mobiles():

    catalog_path = (
        BASE_DIR / "backend" / "catalog" / "mobiles.json"
    )

    try:
        with open(catalog_path, "r", encoding="utf-8") as file:
            catalog = json.load(file)

        products = []

        for brand, models in catalog.items():
            for model in models:
                products.append({
                    "brand": brand,
                    "name": model
                })

        return jsonify({
            "status": "success",
            "brands": list(catalog.keys()),
            "products": products,
            "total": len(products)
        })

    except (OSError, json.JSONDecodeError) as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )