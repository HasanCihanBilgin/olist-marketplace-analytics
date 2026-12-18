# What late deliveries cost a marketplace

### An end-to-end analysis of 99,441 real orders from Olist, Brazil

[![pipeline](https://github.com/HasanCihanBilgin/olist-marketplace-analytics/actions/workflows/pipeline.yml/badge.svg)](https://github.com/HasanCihanBilgin/olist-marketplace-analytics/actions/workflows/pipeline.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-SQL%20warehouse-FFF000?logo=duckdb&logoColor=black)
![Tests](https://img.shields.io/badge/data%20quality%20tests-27%20passing-2ea44f)
![License](https://img.shields.io/badge/code-MIT-blue)

**[Live interactive dashboard](https://hasancihanbilgin.github.io/olist-marketplace-analytics/)** · **[One-page decision memo](docs/decision_memo.md)** · **[Data dictionary](docs/data_dictionary.md)**

Olist is a Brazilian e-commerce company that lets small sellers sell on the country's large marketplaces. Its public dataset contains 99,441 real orders (2016–2018) spread over nine messy tables. I treated it the way an analytics team would treat its own data: built a tested warehouse, asked one business question, answered it with statistics instead of guesses, and turned the answer into decisions with a price tag.

> **The question:** GMV more than doubled in a year, but the average review is stuck around 4.1 and almost no one buys twice. What is going wrong, and what should be fixed first?

---

## At a glance

| 26% | +51 pp | 72% | 2.2% |
|:---:|:---:|:---:|:---:|
| of all 1–2 star reviews are caused by late deliveries | higher chance of a bad review when an order is late (after controls) | of late orders left the seller **on time**: the delay is in transit | of customers ever order again; late delivery does not explain it |

**What I would do first:** fix carrier performance in Rio de Janeiro and the Northeast and plan capacity for peak months (they produce 55% of late orders), and treat retention as a separate problem with its own program.

---

## Contents

1. [Findings](#findings)
2. [Recommendations](#recommendations)
3. [How it is built](#how-it-is-built)
4. [Design decisions](#design-decisions)
5. [Data quality](#data-quality)
6. [Tests and CI](#tests-and-ci)
7. [Statistical method](#statistical-method)
8. [Run it yourself](#run-it-yourself)
9. [Repository layout](#repository-layout)
10. [Limitations](#limitations)

---

## Findings

### 1. The promised delivery date decides the review

A late order gets 1–2 stars **62%** of the time; an on-time order **9%**. The effect grows with every day of delay, and a logistic regression that controls for order value, freight share, distance, category, state and month still finds that being late adds **+51 percentage points** to the probability of a bad review (95% CI 49–52, odds ratio 16.4).

![Share of bad reviews by delivery delay](reports/figures/02_delay_vs_negative_reviews.png)

Month by month, the late-delivery rate and the average review move in opposite directions (r = −0.87). In the last 12 months, late orders caused about **2,925 of 11,374 bad reviews (26%)**.

![Late rate and review score by month](reports/figures/03_late_rate_vs_reviews_monthly.png)

### 2. The delay happens after the seller ships

When a seller misses its shipping deadline, 21% of those orders arrive late; when it ships on time, 5% do. But sellers ship on time ten times as often, so **72% of all late orders were already with the carrier on time**. Seller discipline matters, but the bigger lever is the carrier network.

![Late orders by seller handover](reports/figures/05_late_delivery_root_cause.png)

### 3. Rio de Janeiro, the Northeast and three peak months

Rio de Janeiro has 13% of deliveries but **23% of late deliveries** (12.1% late vs 4.5% in São Paulo). Every Northeast state is late 2–5 times as often as São Paulo. November 2017 (Black Friday), February and March 2018 produced **55%** of the last 12 months' late orders; in the other months the late rate was 4.9%.

![Late rate by state](reports/figures/07_late_rate_by_state.png)

### 4. The promise is padded by two weeks

Checkout promises 24 days on average, the median order arrives in 10, and **92% arrive early**. That protects reviews, but a shopper comparing a 24-day promise with a competitor's 10-day one may not buy at all. The dataset has no checkout data, so this is a hypothesis to test, not a finding.

![Delivery versus promised date](reports/figures/06_promise_accuracy.png)

### 5. Retention is a separate, bigger problem

Only **2.2%** of 94,990 customers ever ordered again on a different day, and no monthly cohort gets more than 1% back in any later month. A late first delivery lowers the 180-day return rate from 2.0% to 1.6%, but **after controls the effect is not significant** (odds ratio 0.81, 95% CI 0.61–1.06, p = 0.12). Fixing delivery will fix reviews; it will not fix retention by itself.

![Late delivery effects on reviews and returns](reports/figures/04_late_delivery_effects.png)

![Cohort retention](reports/figures/08_cohort_retention.png)

### 6. A concentrated seller base

The top 10% of sellers make **67% of GMV**. At the other end, 28 "problem sellers" (at least 30 orders and twice the average bad-review rate) make 2.3% of GMV but **5.9% of bad reviews**.

![Seller concentration](reports/figures/09_seller_concentration.png)

---

## Recommendations

| Priority | Action | Expected impact (last 12 months) | How to measure |
|:---:|---|---|---|
| 1 | **Carrier SLA and a second carrier** for Rio de Janeiro and the Northeast (BA, CE, MA first) | ~1,460 fewer bad reviews a year if the late rate is halved | late rate and 1–2 star rate by state, monthly |
| 2 | **Peak-season logistics plan:** carrier capacity booked and earlier seller cut-offs before Black Friday and Q1 | targets 55% of late orders | late rate in peak months vs the 4.9% baseline |
| 3 | **A/B test a shorter delivery promise** in São Paulo, where 95% of orders arrive on time | conversion upside; needs checkout data to size | conversion and late rate, test vs control |
| 4 | **Retention program** independent of delivery: post-delivery offer and reminders around day 74 (median time to return) | ~R$126k GMV a year per +1 pp of returning customers | 180-day return rate by cohort |
| 5 | **Improvement plan for 28 problem sellers:** enforce ship-by deadlines, lower search ranking until they recover | 5.9% of bad reviews at stake | bad-review rate of the group, quarterly |

Impact figures are estimates for prioritisation, built from observational data. Each action should start as a pilot with a control group. The reasoning is in the [decision memo](docs/decision_memo.md).

---

## How it is built

```
 data/raw/  9 CSV files, 125 MB
     │   downloaded from Olist's official repository (src/download_data.py)
     ▼
 raw.*        loaded as text: nothing changes silently on load
     │
     ▼
 staging.*    8 models: explicit types, fixes, de-duplication, data-quality flags
     │
     ▼
 marts.*      fct_orders · fct_order_items · dim_customers · dim_sellers
     │
     ├──► tests/                27 data-quality checks (pytest)
     │
     ├──► sql/analysis/         11 business queries  ─┐
     ├──► src/stats_models.py   logistic regressions ─┼──► reports/ (tables, metrics.json, 9 charts)
     │                                                 │
     └─────────────────────────────────────────────────┴──► dashboard/index.html  (GitHub Pages)
```

| Layer | What it does | Where |
|---|---|---|
| Ingestion | Downloads the 9 files from Olist's GitHub | `src/download_data.py` |
| Warehouse | Builds raw → staging → marts in DuckDB; one `.sql` file = one table | `src/run_pipeline.py`, `sql/staging/`, `sql/marts/` |
| Quality | 27 checks on keys, relationships, values, timelines and totals | `tests/test_data_quality.py` |
| Analysis | 11 SQL queries, 2 logistic regressions, impact sizing | `sql/analysis/`, `src/stats_models.py`, `src/analysis.py` |
| Reporting | 9 static charts, `metrics.json`, an interactive dashboard | `src/charts.py`, `src/build_dashboard.py`, `dashboard/` |
| Automation | Every push rebuilds everything, runs the tests and redeploys the dashboard | `.github/workflows/pipeline.yml` |

The whole pipeline runs in about **10 seconds** on a laptop.

---

## Design decisions

**DuckDB instead of a server database.** The warehouse is one file that anyone can rebuild in seconds and open in DBeaver. The SQL is standard, so the models move to PostgreSQL, BigQuery or Snowflake with little change.

**Layers like a dbt project, without the dependency.** Staging only cleans and types; marts hold business logic. Each table lives in its own `.sql` file, so a reviewer can read the model of any number in the report.

**Raw data is loaded as text.** 23,995 customer zip codes had lost their leading zero in the source export. Loading as text and typing explicitly in staging makes every conversion visible.

**Flag, don't delete.** Rows with source errors (carrier pick-up before purchase, delivered without a date, orders without items) stay in the marts with a `dq_` flag. Every exclusion in the analysis is a visible filter, not a silent loss.

**One real customer, not one ID.** The source creates a new `customer_id` for every order; `customer_unique_id` is the person. Retention is measured on the person, and same-day orders are not counted as returns because they are one basket split across sellers.

**Who is to blame is measured, not assumed.** Comparing the carrier pick-up time with each seller's shipping deadline splits every late order into "seller late" and "carrier late".

**Effects are reported in percentage points as well as odds ratios.** Managers act on "+51 pp more bad reviews", not on "odds ratio 16.4". The marginal effect is computed by hand with a delta-method confidence interval, because statsmodels' built-in version needs far more memory at this size.

**Null results are reported.** The retention model does not support the obvious story (late delivery → customers leave). Saying so changes the recommendation: retention needs its own program.

---

## Data quality

| Issue found in the source | Rows | Handling |
|---|---:|---|
| Zip prefixes lost their leading zero | 23,995 customers | restored to 5 digits |
| Orders with more than one review; `review_id` reused across orders | 547 orders | kept the latest answered review per order |
| Geolocation points outside Brazil | 42 of 1,000,163 | removed before averaging per zip prefix |
| Carrier pick-up recorded before the purchase | 166 orders | flagged, excluded from handling-time metrics |
| "Delivered" orders without a delivery date | 8 orders | flagged, excluded from delivery metrics |
| Orders with no items | 775 orders | flagged |
| Categories missing from Olist's translation table | 2 categories | translated by hand |
| Products without a category | 610 products | labelled `unknown` |
| `not_defined` payments with value 0 | 3 rows | removed |
| Partial months at the start and end (Sep–Dec 2016, Sep–Oct 2018) | 349 orders | outside the analysis window (Jan 2017 – Aug 2018) |
| Same-day "repeat" orders (one basket split across sellers) | 869 customers | not counted as returning customers |

---

## Tests and CI

`tests/test_data_quality.py` runs 27 checks after every build:

- **Keys:** primary keys unique and not null on every staging and mart table.
- **Relationships:** every foreign key resolves (orders → customers, items → orders, products, sellers).
- **Accepted values:** review scores 1–5, known order statuses, 5-digit zip prefixes, positive prices, coordinates inside Brazil.
- **Timeline:** no delivery before purchase; every delivered order has delivery metrics.
- **Reconciliation:** no rows lost between layers; item value in the mart equals the raw total to the cent; payments match item + freight for more than 99% of orders.
- **Scope:** the analysis window contains only complete months.

GitHub Actions (`.github/workflows/pipeline.yml`) runs the full chain on every push: download → build → test → analysis → dashboard → deploy to GitHub Pages. A broken key or a total that stops reconciling fails the build before any number reaches the report.

---

## Statistical method

**Late delivery → bad review.** Logistic regression on 95,082 delivered, reviewed orders in the analysis window. Outcome: review score ≤ 2. Controls: log order value, freight share, item count, multi-seller order, log distance (haversine, seller to customer), category (top 15 + other), customer state, purchase month. Reported as an odds ratio and an average marginal effect with a 95% delta-method confidence interval.

| | Estimate |
|---|---|
| Bad-review rate, on time / late | 9.3% / 62.5% |
| Odds ratio (95% CI) | 16.4 (15.5–17.4) |
| Average marginal effect (95% CI) | +50.8 pp (49.5–52.1) |
| p-value | < 0.001 |

**Late first delivery → return within 180 days.** Two-proportion z-test plus logistic regression with the same controls (region instead of state, since only about 1,100 customers return), on 54,941 customers whose first order was between January 2017 and February 2018, so the 180-day follow-up is complete.

| | Estimate |
|---|---|
| Return rate, on time / late | 2.04% / 1.56% |
| Raw difference (95% CI) | −0.47 pp (−0.89 to −0.05), p = 0.03 |
| Adjusted odds ratio (95% CI) | 0.81 (0.61–1.06), p = 0.12 |

**Impact sizing.** Excess bad reviews = late orders in the last 12 months × marginal effect. Value of retention = first-time customers in the last 12 months × 1 pp × average spend after returning (R$172).

All results are written to [`reports/metrics.json`](reports/metrics.json); the README and the dashboard read their numbers from it.

---

## Run it yourself

```bash
git clone https://github.com/HasanCihanBilgin/olist-marketplace-analytics.git
cd olist-marketplace-analytics
pip install -r requirements.txt

python src/download_data.py     # 9 CSV files from Olist's GitHub (~125 MB)
python src/run_pipeline.py      # raw -> staging -> marts
pytest -q                       # 27 data-quality tests
python src/analysis.py          # tables, models, charts, metrics.json
python src/build_dashboard.py   # dashboard/index.html
```

Or simply `make all`. To explore the warehouse in **DBeaver**: *New connection → DuckDB → Path:* `warehouse/olist.duckdb`, then run any file from `sql/analysis/`.

A Power BI version of the dashboard can be built with [`docs/powerbi_guide.md`](docs/powerbi_guide.md) (DAX measures included).

---

## Repository layout

```
├── .github/workflows/pipeline.yml   CI: build, test, analyse, deploy dashboard
├── dashboard/
│   ├── template.html                dashboard source (HTML, CSS, vanilla JS, no libraries)
│   └── index.html                   generated page with data embedded
├── data/raw/                        filled by src/download_data.py (not committed)
├── docs/
│   ├── decision_memo.md             one-page memo for management
│   ├── data_dictionary.md           every mart column explained
│   └── powerbi_guide.md             DAX measures and page layout
├── reports/
│   ├── figures/                     9 charts
│   ├── tables/                      11 CSV results
│   └── metrics.json                 model results and impact estimates
├── sql/
│   ├── staging/                     8 cleaning models
│   ├── marts/                       4 business tables
│   └── analysis/                    11 analysis queries
├── src/
│   ├── download_data.py             ingestion
│   ├── run_pipeline.py              warehouse build
│   ├── stats_models.py              logistic regressions
│   ├── analysis.py                  queries, models, impact sizing
│   ├── charts.py                    static charts
│   └── build_dashboard.py           dashboard build
├── tests/test_data_quality.py       27 checks
├── Makefile
└── requirements.txt
```

---

## Limitations

- **Observational data.** The models control for the obvious confounders but cannot prove causation. The lateness result is supported by its size, the dose-response pattern (the later, the worse) and the monthly co-movement (r = −0.87).
- **No checkout or traffic data,** so the conversion cost of the padded delivery promise cannot be measured here.
- **Distance is a straight line** between zip-prefix centroids, not road distance.
- **No carrier identifiers,** so carriers cannot be compared with each other directly.
- **"Last 12 months" ends in August 2018,** when the public dataset ends.

---

## Data and license

Data: Olist, *Brazilian E-Commerce Public Dataset*, [github.com/olist/work-at-olist-data](https://github.com/olist/work-at-olist-data), licensed CC BY-NC-SA 4.0. The data is not stored in this repository; it is downloaded at build time.
Code: MIT License (see [LICENSE](LICENSE)).

---

**Hasan Cihan Bilgin** · Computer Engineer, Data Analyst · [GitHub](https://github.com/HasanCihanBilgin)
