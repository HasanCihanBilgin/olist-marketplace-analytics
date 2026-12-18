# Power BI version of the dashboard

The HTML dashboard in `dashboard/` is the main deliverable. This guide rebuilds it in Power BI (about 2 hours) for teams that work in Power BI. Save the result as `powerbi/olist_delivery_experience.pbix` and add screenshots to the README.

## 1. Export the marts to CSV

```bash
python -c "import duckdb; c=duckdb.connect('warehouse/olist.duckdb', read_only=True); [c.execute(f\"COPY marts.{t} TO 'powerbi/{t}.csv' (HEADER)\") for t in ['fct_orders','dim_customers','dim_sellers']]"
```

(Power BI can also read DuckDB through the DuckDB ODBC driver.)

## 2. Load and model

*Get Data → Text/CSV* for the three files. In Power Query set: timestamps → Date/Time, `purchase_month` → Date, values → Decimal, flags → True/False, zip prefixes → Text.

Relationships:
- `dim_customers[customer_unique_id]` 1 → * `fct_orders[customer_unique_id]`
- `dim_sellers[seller_id]` 1 → * `fct_orders[main_seller_id]`
- `Calendar[Date]` 1 → * `fct_orders[purchase_month]`

```DAX
Calendar =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2017, 1, 1 ), DATE ( 2018, 8, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Month", FORMAT ( [Date], "MMM YYYY" ),
    "Month No", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
)
```

Sort `Month` by `Month No`. Add a page-level filter `fct_orders[in_analysis_window] = True`.

## 3. Columns

```DAX
Delivery vs Promise =
VAR d = fct_orders[days_vs_promise]
RETURN
    SWITCH ( TRUE (),
        ISBLANK ( d ), BLANK (),
        d <= -10, "1. 10+ days early",
        d <= -1,  "2. 1-9 days early",
        d = 0,    "3. On the promised day",
        d <= 3,   "4. 1-3 days late",
        d <= 7,   "5. 4-7 days late",
        d <= 14,  "6. 8-14 days late",
        "7. 15+ days late" )

Region =
SWITCH ( TRUE (),
    fct_orders[customer_state] IN { "AC","AP","AM","PA","RO","RR","TO" }, "North",
    fct_orders[customer_state] IN { "AL","BA","CE","MA","PB","PE","PI","RN","SE" }, "Northeast",
    fct_orders[customer_state] IN { "DF","GO","MT","MS" }, "Center-West",
    fct_orders[customer_state] IN { "ES","MG","RJ","SP" }, "Southeast",
    "South" )
```

## 4. Measures

```DAX
Valid Orders =
CALCULATE ( COUNTROWS ( fct_orders ),
    NOT fct_orders[order_status] IN { "canceled", "unavailable" } )

GMV =
CALCULATE ( SUM ( fct_orders[items_value] ),
    NOT fct_orders[order_status] IN { "canceled", "unavailable" } )

Avg Order Value = DIVIDE ( [GMV] + CALCULATE ( SUM ( fct_orders[freight_value] ),
    NOT fct_orders[order_status] IN { "canceled", "unavailable" } ), [Valid Orders] )

Delivered Orders = CALCULATE ( COUNTROWS ( fct_orders ), fct_orders[is_delivered] = TRUE () )

Late Orders = CALCULATE ( [Delivered Orders], fct_orders[is_late] = TRUE () )

Late Rate = DIVIDE ( [Late Orders], [Delivered Orders] )

Avg Review = AVERAGE ( fct_orders[review_score] )

Bad Review Rate =
DIVIDE (
    CALCULATE ( COUNTROWS ( fct_orders ), fct_orders[is_negative_review] = TRUE () ),
    CALCULATE ( COUNTROWS ( fct_orders ), NOT ISBLANK ( fct_orders[review_score] ) ) )

Share of Late Orders (seller on time) =
DIVIDE (
    CALCULATE ( [Late Orders], fct_orders[seller_missed_ship_deadline] = FALSE () ),
    CALCULATE ( [Late Orders], NOT ISBLANK ( fct_orders[seller_missed_ship_deadline] ),
                fct_orders[dq_carrier_before_purchase] = FALSE () ) )

Return Rate 180d =
CALCULATE (
    AVERAGEX ( dim_customers, IF ( dim_customers[returned_within_180d], 1, 0 ) ),
    dim_customers[has_180d_followup] = TRUE () )
```

**Check against SQL** (no filters, analysis window): Valid Orders 97,910 · GMV R$13,449,530 · Late Rate 6.8% · Avg Review 4.12 · Bad Review Rate 13.9%.

## 5. Pages

1. **Overview:** KPI cards (Valid Orders, GMV, Avg Order Value, Late Rate, Avg Review); column chart GMV by Month; slicers for Region and main_category.
2. **Delivery and reviews:** column chart Bad Review Rate by `Delivery vs Promise` (conditional colors: early/on time blue `#257de0`, late orange `#f47230`); two line charts by Month (Late Rate, Avg Review), stacked one above the other.
3. **Where delays happen:** card Share of Late Orders (seller on time); bar chart Late Rate by customer_state (sorted, orange when above 1.5x average); table of states with Delivered Orders, Late Rate, median distance.
4. **Customers and sellers:** card Return Rate 180d; matrix cohort_month × months since first order; table of sellers with ≥30 orders sorted by negative_review_rate.

Titles state the finding ("72% of late orders left the seller on time"), not just the measure.
