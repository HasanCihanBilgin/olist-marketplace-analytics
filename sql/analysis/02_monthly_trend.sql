-- Monthly orders, GMV and customer experience.
SELECT
    purchase_month,
    COUNT(*)                                                   AS orders,
    ROUND(SUM(items_value), 0)                                 AS gmv_brl,
    ROUND(AVG(order_value), 2)                                 AS avg_order_value_brl,
    ROUND(AVG(is_late::INT) FILTER (WHERE is_delivered), 4)    AS late_delivery_rate,
    ROUND(AVG(review_score), 3)                                AS avg_review_score
FROM marts.fct_orders
WHERE in_analysis_window
  AND order_status NOT IN ('canceled', 'unavailable')
GROUP BY purchase_month
ORDER BY purchase_month
