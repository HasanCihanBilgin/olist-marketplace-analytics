-- Top 15 categories by GMV: size, growth and customer experience.
SELECT
    main_category                                              AS category,
    COUNT(*)                                                   AS orders,
    ROUND(SUM(items_value), 0)                                 AS gmv_brl,
    ROUND(AVG(order_value), 2)                                 AS avg_order_value_brl,
    ROUND(AVG(freight_value / NULLIF(items_value, 0)), 4)      AS avg_freight_to_item_value,
    ROUND(AVG(is_late::INT) FILTER (WHERE is_delivered), 4)    AS late_rate,
    ROUND(AVG(review_score), 2)                                AS avg_review_score,
    ROUND(AVG(is_negative_review::INT), 4)                     AS negative_review_rate,
    ROUND(SUM(items_value) FILTER (WHERE purchased_at >= '2018-01-01' AND purchased_at < '2018-09-01')
        / NULLIF(SUM(items_value) FILTER (WHERE purchased_at >= '2017-01-01' AND purchased_at < '2017-09-01'), 0) - 1, 4)
                                                               AS gmv_growth_jan_aug_2018_vs_2017
FROM marts.fct_orders
WHERE in_analysis_window
  AND order_status NOT IN ('canceled', 'unavailable')
GROUP BY 1
ORDER BY gmv_brl DESC
LIMIT 15
