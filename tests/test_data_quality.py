"""
Data quality tests for the warehouse.
They run after the pipeline (locally and in GitHub Actions) and fail the
build if a key is duplicated, a relationship breaks, or totals stop
reconciling between layers.

Usage:  pytest -q
"""
from pathlib import Path

import duckdb
import pytest

DB_PATH = Path(__file__).resolve().parents[1] / "warehouse" / "olist.duckdb"


@pytest.fixture(scope="session")
def con():
    if not DB_PATH.exists():
        pytest.skip("Warehouse not built. Run: python src/run_pipeline.py")
    with duckdb.connect(str(DB_PATH), read_only=True) as c:
        yield c


def scalar(con, sql: str):
    return con.execute(sql).fetchone()[0]


# ---------------------------------------------------------------- uniqueness
@pytest.mark.parametrize("table, key", [
    ("staging.stg_orders", "order_id"),
    ("staging.stg_customers", "customer_id"),
    ("staging.stg_products", "product_id"),
    ("staging.stg_sellers", "seller_id"),
    ("staging.stg_order_reviews", "order_id"),
    ("staging.stg_geolocation", "zip_prefix"),
    ("staging.stg_order_items", "order_id || '-' || order_item_id"),
    ("marts.fct_orders", "order_id"),
    ("marts.dim_customers", "customer_unique_id"),
    ("marts.dim_sellers", "seller_id"),
])
def test_primary_key_is_unique_and_not_null(con, table, key):
    dupes = scalar(con, f"SELECT COUNT(*) - COUNT(DISTINCT {key}) FROM {table}")
    nulls = scalar(con, f"SELECT COUNT(*) FROM {table} WHERE {key} IS NULL")
    assert dupes == 0, f"{dupes} duplicate keys in {table}"
    assert nulls == 0, f"{nulls} null keys in {table}"


# ----------------------------------------------------- referential integrity
@pytest.mark.parametrize("child, fk, parent, pk", [
    ("staging.stg_orders", "customer_id", "staging.stg_customers", "customer_id"),
    ("staging.stg_order_items", "order_id", "staging.stg_orders", "order_id"),
    ("staging.stg_order_items", "product_id", "staging.stg_products", "product_id"),
    ("staging.stg_order_items", "seller_id", "staging.stg_sellers", "seller_id"),
    ("staging.stg_order_reviews", "order_id", "staging.stg_orders", "order_id"),
])
def test_foreign_keys_resolve(con, child, fk, parent, pk):
    orphans = scalar(con, f"""
        SELECT COUNT(*) FROM {child} c
        WHERE NOT EXISTS (SELECT 1 FROM {parent} p WHERE p.{pk} = c.{fk})""")
    assert orphans == 0, f"{orphans} rows in {child} with unknown {fk}"


# ----------------------------------------------------------- accepted values
def test_review_scores_between_1_and_5(con):
    assert scalar(con, "SELECT COUNT(*) FROM staging.stg_order_reviews "
                       "WHERE review_score NOT BETWEEN 1 AND 5") == 0


def test_order_status_values(con):
    statuses = {r[0] for r in con.execute("SELECT DISTINCT order_status FROM staging.stg_orders").fetchall()}
    assert statuses <= {"delivered", "shipped", "canceled", "unavailable",
                        "invoiced", "processing", "created", "approved"}


def test_zip_prefixes_are_five_digits(con):
    for table in ("staging.stg_customers", "staging.stg_sellers", "staging.stg_geolocation"):
        bad = scalar(con, f"SELECT COUNT(*) FROM {table} WHERE NOT regexp_full_match(zip_prefix, '[0-9]{{5}}')")
        assert bad == 0, f"{bad} malformed zip prefixes in {table}"


def test_prices_positive_and_freight_not_negative(con):
    assert scalar(con, "SELECT COUNT(*) FROM staging.stg_order_items WHERE price <= 0 OR freight_value < 0") == 0


def test_geolocation_inside_brazil(con):
    assert scalar(con, "SELECT COUNT(*) FROM staging.stg_geolocation "
                       "WHERE lat NOT BETWEEN -34 AND 5.3 OR lng NOT BETWEEN -74 AND -34") == 0


# --------------------------------------------------------------- timeline
def test_delivery_never_before_purchase(con):
    assert scalar(con, "SELECT COUNT(*) FROM marts.fct_orders WHERE delivery_days < 0") == 0


def test_delivered_orders_have_delivery_metrics(con):
    assert scalar(con, "SELECT COUNT(*) FROM marts.fct_orders "
                       "WHERE is_delivered AND (delivery_days IS NULL OR is_late IS NULL)") == 0


# ----------------------------------------------------------- reconciliation
def test_no_rows_lost_between_layers(con):
    assert scalar(con, "SELECT COUNT(*) FROM raw.orders") == scalar(con, "SELECT COUNT(*) FROM marts.fct_orders")
    assert scalar(con, "SELECT COUNT(*) FROM raw.order_items") == scalar(con, "SELECT COUNT(*) FROM marts.fct_order_items")


def test_item_value_reconciles_raw_to_mart(con):
    raw = scalar(con, "SELECT SUM(CAST(price AS DECIMAL(12,2))) FROM raw.order_items")
    mart = scalar(con, "SELECT SUM(items_value) FROM marts.fct_orders")
    assert raw == mart


def test_payments_match_order_value_for_most_orders(con):
    # Vouchers and rounding create small gaps; more than 1% mismatching orders means a join bug.
    share = scalar(con, """
        SELECT AVG((ABS(payment_value - order_value) > 1)::INT)
        FROM marts.fct_orders WHERE payment_value IS NOT NULL AND order_value IS NOT NULL""")
    assert share < 0.01, f"{share:.2%} of orders have payments that do not match item + freight value"


def test_every_valid_customer_has_one_first_order(con):
    assert scalar(con, """
        SELECT COUNT(*) FROM (
            SELECT customer_unique_id FROM marts.fct_orders
            WHERE customer_order_number = 1
            GROUP BY 1 HAVING COUNT(*) > 1)""") == 0
    assert scalar(con, "SELECT COUNT(*) FROM marts.dim_customers") == scalar(
        con, "SELECT COUNT(DISTINCT customer_unique_id) FROM marts.fct_orders WHERE customer_order_number IS NOT NULL")


def test_analysis_window_has_complete_months(con):
    # Every month in the analysis window must have a realistic number of orders.
    smallest = scalar(con, """
        SELECT MIN(n) FROM (
            SELECT purchase_month, COUNT(*) n FROM marts.fct_orders
            WHERE in_analysis_window GROUP BY 1)""")
    assert smallest > 500
