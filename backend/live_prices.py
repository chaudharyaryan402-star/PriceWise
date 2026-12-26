import os
from pathlib import Path
from dotenv import load_dotenv
from apify_client import ApifyClient

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True, interpolate=False)


def get_live_prices(product_name):
    token = (os.getenv("APIFY_API_TOKEN") or "").strip()

    if not token:
        raise ValueError("API token missing from .env")

    print("API token loaded successfully")

    client = ApifyClient(token)

    run = client.actor(
        "mechniverse/india-price-comparison"
    ).call(
        run_input={
            "type": "search",
            "query": product_name
        }
    )

    if not run or not run.default_dataset_id:
        raise RuntimeError("No dataset returned by Apify")

    return list(
        client.dataset(run.default_dataset_id).iterate_items()
    )


if __name__ == "__main__":
    results = get_live_prices("Samsung Galaxy S24 256GB")
    print(results)
