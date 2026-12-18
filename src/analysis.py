"""
Run the full analysis:
  1. every query in sql/analysis/  -> reports/tables/<name>.csv
  2. statistical models            -> reports/metrics.json
  3. business impact estimates     -> reports/metrics.json
  4. charts                        -> reports/figures/*.png

Usage:  python src/analysis.py   (after src/run_pipeline.py)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import charts  # noqa: E402
from stats_models import (  # noqa: E402
    late_delivery_effect_on_reviews,
    late_first_delivery_effect_on_return,
)

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "warehouse" / "olist.duckdb"
SQL_DIR = ROOT / "sql" / "analysis"
TABLES = ROOT / "reports" / "tables"
METRICS = ROOT / "reports" / "metrics.json"

# Last 12 complete months, used to express impact "per year"
YEAR_START, YEAR_END = "2017-09-01", "2018-09-01"


def run_sql_tables(con) -> dict[str, pd.DataFrame]:
    TABLES.mkdir(parents=True, exist_ok=True)
    results = {}
    for f in sorted(SQL_DIR.glob("*.sql")):
        df = con.execute(f.read_text()).df()
        df.to_csv(TABLES / f"{f.stem}.csv", index=False)
        results[f.stem] = df
        print(f"  table {f.stem:<32} {len(df):>5} rows")
    return results


def impact_estimates(con, reviews_model: dict, t: dict[str, pd.DataFrame]) -> dict:
    """Translate the findings into yearly numbers a manager can act on."""
    last_year = con.execute(f"""
        SELECT
            COUNT(*) FILTER (WHERE is_delivered)                         AS delivered_orders,
            COUNT(*) FILTER (WHERE is_delivered AND is_late)             AS late_orders,
            COUNT(*) FILTER (WHERE is_negative_review)                   AS negative_reviews,
            COUNT(DISTINCT customer_unique_id)                           AS customers,
            SUM(items_value) FILTER (WHERE order_status NOT IN ('canceled', 'unavailable')) AS gmv
        FROM marts.fct_orders
        WHERE purchased_at >= '{YEAR_START}' AND purchased_at < '{YEAR_END}'
    """).df().iloc[0]

    peak = con.execute(f"""
        SELECT
            COUNT(*) FILTER (WHERE is_late AND purchase_month IN ('2017-11-01', '2018-02-01', '2018-03-01')) * 1.0
            / COUNT(*) FILTER (WHERE is_late)                                              AS peak_share_of_late,
            AVG(is_late::INT) FILTER (WHERE purchase_month NOT IN ('2017-11-01', '2018-02-01', '2018-03-01')) AS late_rate_other_months
        FROM marts.fct_orders
        WHERE is_delivered AND purchased_at >= '{YEAR_START}' AND purchased_at < '{YEAR_END}'
    """).df().iloc[0]

    first_time_customers = con.execute(f"""
        SELECT COUNT(*) FROM marts.dim_customers
        WHERE first_order_at >= '{YEAR_START}' AND first_order_at < '{YEAR_END}'
    """).fetchone()[0]

    spend_after_return = con.execute("""
        SELECT AVG(total_spend - first_order_value) FROM marts.dim_customers WHERE returned
    """).fetchone()[0]

    ame = reviews_model["marginal_effect_pp"] / 100
    excess_negative = last_year["late_orders"] * ame

    root = t["04_late_delivery_root_cause"].set_index("seller_handover")
    states = t["05_delivery_by_state"]
    top_late_states = states.nlargest(3, "late_orders")

    problem = t["10_problem_sellers"].set_index("seller_group").loc["Problem sellers"]

    return {
        "period": f"{YEAR_START} to 2018-08-31",
        "orders_delivered_last_12m": int(last_year["delivered_orders"]),
        "late_orders_last_12m": int(last_year["late_orders"]),
        "negative_reviews_last_12m": int(last_year["negative_reviews"]),
        # negative reviews that would not have happened if late orders had been on time
        "negative_reviews_caused_by_lateness_last_12m": int(round(excess_negative)),
        "share_of_negative_reviews_caused_by_lateness": float(excess_negative / last_year["negative_reviews"]),
        # if lateness were cut in half
        "negative_reviews_avoided_if_late_rate_halved": int(round(excess_negative / 2)),
        "share_late_with_seller_on_time": float(root.loc["Seller on time", "share_of_all_late_orders"]),
        "share_late_with_seller_missed_deadline": float(root.loc["Seller missed ship deadline", "share_of_all_late_orders"]),
        "late_rate_when_seller_missed_deadline": float(root.loc["Seller missed ship deadline", "late_rate"]),
        "late_rate_when_seller_on_time": float(root.loc["Seller on time", "late_rate"]),
        "top_3_states_by_late_orders": top_late_states["customer_state"].tolist(),
        "top_3_states_share_of_late_orders": float(top_late_states["late_orders"].sum() / states["late_orders"].sum()),
        "rj_share_of_deliveries": float(states.set_index("customer_state").loc["RJ", "delivered_orders"] / states["delivered_orders"].sum()),
        "rj_share_of_late_orders": float(states.set_index("customer_state").loc["RJ", "late_orders"] / states["late_orders"].sum()),
        "rj_late_rate": float(states.set_index("customer_state").loc["RJ", "late_rate"]),
        # Nov 2017 (Black Friday), Feb and Mar 2018
        "peak_months_share_of_late_orders_last_12m": float(peak["peak_share_of_late"]),
        "late_rate_outside_peak_months_last_12m": float(peak["late_rate_other_months"]),
        "first_time_customers_last_12m": int(first_time_customers),
        "avg_spend_after_return_brl": float(spend_after_return),
        # value of each +1 percentage point of customers who come back
        "gmv_per_1pp_more_returning_customers_brl": float(first_time_customers * 0.01 * spend_after_return),
        "gmv_last_12m_brl": float(last_year["gmv"]),
        "problem_sellers": int(problem["sellers"]),
        "problem_sellers_share_of_gmv": float(problem["share_of_gmv"]),
        "problem_sellers_share_of_negative_reviews": float(problem["share_of_negative_reviews"]),
    }


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit("Warehouse missing. Run: python src/run_pipeline.py")
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        print("SQL analysis tables")
        t = run_sql_tables(con)

        print("Statistical models")
        orders = con.execute("SELECT * FROM marts.fct_orders").df()
        customers = con.execute("SELECT * FROM marts.dim_customers").df()
        reviews_model = late_delivery_effect_on_reviews(orders)
        return_model = late_first_delivery_effect_on_return(customers, orders)

        print("Impact estimates")
        impact = impact_estimates(con, reviews_model, t)

    kpis = t["01_kpi_overview"].iloc[0].to_dict()
    retention = t["07_customer_retention"].iloc[0].to_dict()
    metrics = {
        "kpis": {k: float(v) for k, v in kpis.items()},
        "retention": {k: float(v) for k, v in retention.items()},
        "model_late_delivery_negative_review": reviews_model,
        "model_late_first_delivery_return": return_model,
        "impact": impact,
    }
    METRICS.write_text(json.dumps(metrics, indent=2))
    print(f"  saved {METRICS.relative_to(ROOT)}")

    print("Charts")
    charts.make_all(t, metrics)


if __name__ == "__main__":
    main()
