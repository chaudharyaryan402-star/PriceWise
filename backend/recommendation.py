
def generate_recommendation(current_price, predicted_price):
    """
    Generate a basic purchase recommendation.
    """

    if predicted_price <= 0:
        raise ValueError("Predicted price must be positive.")

    difference = current_price - predicted_price

    difference_percent = (
        difference / predicted_price
    ) * 100

    if difference_percent >= 10:
        decision = "WAIT"
        explanation = (
            "The current price is significantly higher "
            "than the model's predicted price."
        )

    elif difference_percent <= -5:
        decision = "BUY NOW"
        explanation = (
            "The current price is below the model's "
            "predicted price."
        )

    else:
        decision = "MONITOR"
        explanation = (
            "The current price is close to the model's "
            "predicted price. Monitor price changes."
        )

    return {
        "current_price": round(current_price, 2),
        "predicted_price": round(predicted_price, 2),
        "difference": round(difference, 2),
        "difference_percent": round(difference_percent, 2),
        "decision": decision,
        "explanation": explanation
    }
