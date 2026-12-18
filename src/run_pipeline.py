"""
Build the DuckDB warehouse: raw -> staging -> marts.

Each .sql file in sql/staging and sql/marts holds one SELECT statement.
The file name becomes the table name, e.g. sql/marts/fct_orders.sql
-> table marts.fct_orders. Files run in alphabetical order inside each
layer, so dependencies are expressed with numeric prefixes where needed.

Usage:  python src/run_pipeline.py
"""
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SQL_DIR = ROOT / "sql"
DB_PATH = ROOT / "warehouse" / "olist.duckdb"

RAW_TABLES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}


def load_raw(con: duckdb.DuckDBPyConnection) -> None:
    """Load every CSV as text. Types are set explicitly in staging,
    so nothing is silently changed on load (e.g. zip codes keep their text)."""
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for table, file in RAW_TABLES.items():
        path = (RAW_DIR / file).as_posix()
        con.execute(f"""
            CREATE OR REPLACE TABLE raw.{table} AS
            SELECT * FROM read_csv('{path}', header = true, all_varchar = true)
        """)
        n = con.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
        print(f"  raw.{table:<22} {n:>10,}")


def build_layer(con: duckdb.DuckDBPyConnection, layer: str) -> None:
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {layer}")
    for sql_file in sorted((SQL_DIR / layer).glob("*.sql")):
        table = sql_file.stem.split("__")[-1]   # "01__stg_orders" -> "stg_orders"
        sql = sql_file.read_text().strip().rstrip(";")
        start = time.perf_counter()
        con.execute(f"CREATE OR REPLACE TABLE {layer}.{table} AS {sql}")
        n = con.execute(f"SELECT count(*) FROM {layer}.{table}").fetchone()[0]
        print(f"  {layer}.{table:<{30 - len(layer)}} {n:>10,}   {time.perf_counter() - start:.1f}s")


def main() -> None:
    missing = [f for f in RAW_TABLES.values() if not (RAW_DIR / f).exists()]
    if missing:
        raise SystemExit(f"Missing raw files {missing}. Run: python src/download_data.py")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB_PATH)) as con:
        print("Loading raw layer")
        load_raw(con)
        for layer in ("staging", "marts"):
            print(f"Building {layer} layer")
            build_layer(con, layer)
    print(f"Warehouse ready -> {DB_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
