-- Headline KPIs for the analysis window (Jan 2017 - Aug 2018, complete months only).
-- GMV = value of items sold, excluding freight, cancelled and unavailable orders.
SELECT
    COUNT(*)                                                   AS orders,
    COUNT(DISTINCT customer_unique_id)                         AS customers,
    ROUND(SUM(items_value), 0)                                 AS gmv_brl,
    ROUND(SUM(freight_value), 0)                               AS freight_brl,
    ROUND(AVG(order_value), 2)                                 AS avg_order_value_brl,
    ROUND(AVG(is_late::INT) FILTER (WHERE is_delivered), 4)    AS late_delivery_rate,
    ROUND(AVG((days_vs_promise < 0)::INT) FILTER (WHERE is_delivered), 4) AS early_delivery_rate,
    ROUND(MEDIAN(delivery_days) FILTER (WHERE is_delivered), 1) AS median_delivery_days,
    ROUND(AVG(promised_days) FILTER (WHERE is_delivered), 1)   AS avg_promised_days,
    ROUND(AVG(review_score), 2)                                AS avg_review_score,
    ROUND(AVG(is_negative_review::INT), 4)                     AS negative_review_rate
FROM marts.fct_orders
WHERE in_analysis_window
  AND order_status NOT IN ('canceled', 'unavailable')
