"""
Build dashboard/index.html: a single self-contained page (no server, no
external libraries) that can be published with GitHub Pages.
The data comes from reports/tables/*.csv and reports/metrics.json.

Usage:  python src/build_dashboard.py   (after src/analysis.py)
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
TEMPLATE = ROOT / "dashboard" / "template.html"
OUT = ROOT / "dashboard" / "index.html"


def records(name: str) -> list[dict]:
    df = pd.read_csv(TABLES / f"{name}.csv")
    return json.loads(df.to_json(orient="records", date_format="iso"))


def main() -> None:
    metrics = json.loads((ROOT / "reports" / "metrics.json").read_text())
    data = {
        "metrics": metrics,
        "monthly": records("02_monthly_trend"),
        "delay": records("03_review_by_delivery_delay"),
        "rootCause": records("04_late_delivery_root_cause"),
        "states": records("05_delivery_by_state"),
        "promise": records("06_promise_accuracy"),
        "cohorts": records("08_cohort_retention"),
        "sellers": records("09_seller_concentration"),
        "problemSellers": records("10_problem_sellers"),
        "categories": records("11_category_performance"),
    }
    html = TEMPLATE.read_text().replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
    OUT.write_text(html)
    print(f"Saved -> {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
