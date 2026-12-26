
def compare_seller_prices(product_name, seller_prices):
    """
    Compare prices from different sellers for one product.
    """

    if not seller_prices:
        raise ValueError("No seller prices provided.")

    for seller, price in seller_prices.items():
        if not isinstance(price, (int, float)) or price <= 0:
            raise ValueError(f"Invalid price for {seller}.")

    cheapest_seller = min(seller_prices, key=seller_prices.get)
    highest_price = max(seller_prices.values())
    lowest_price = min(seller_prices.values())

    return {
        "product_name": product_name,
        "seller_prices": seller_prices,
        "cheapest_seller": cheapest_seller,
        "lowest_price": round(lowest_price, 2),
        "highest_price": round(highest_price, 2),
        "savings": round(highest_price - lowest_price, 2),
        "recommendation": (
            f"Buy from {cheapest_seller} for the lowest available price."
        )
    }
