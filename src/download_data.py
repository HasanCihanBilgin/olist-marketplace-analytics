"""
Download the Olist public dataset (9 CSV files, ~120 MB) from Olist's
official GitHub repository into data/raw/.

Source: https://github.com/olist/work-at-olist-data (license: CC BY-NC-SA 4.0)
Usage:  python src/download_data.py
"""
from pathlib import Path
from urllib.request import urlretrieve

BASE_URL = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets"
FILES = [
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        target = RAW_DIR / name
        if target.exists() and target.stat().st_size > 0:
            print(f"exists   {name}")
            continue
        urlretrieve(f"{BASE_URL}/{name}", target)
        print(f"download {name} ({target.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
