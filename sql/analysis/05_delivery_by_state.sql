-- Delivery performance and freight burden by customer state.
SELECT
    customer_state,
    CASE
        WHEN customer_state IN ('AC','AP','AM','PA','RO','RR','TO') THEN 'North'
        WHEN customer_state IN ('AL','BA','CE','MA','PB','PE','PI','RN','SE') THEN 'Northeast'
        WHEN customer_state IN ('DF','GO','MT','MS') THEN 'Center-West'
        WHEN customer_state IN ('ES','MG','RJ','SP') THEN 'Southeast'
        ELSE 'South'
    END                                                        AS region,
    COUNT(*)                                                   AS delivered_orders,
    COUNT(*) FILTER (WHERE is_late)                            AS late_orders,
    ROUND(AVG(is_late::INT), 4)                                AS late_rate,
    ROUND(MEDIAN(delivery_days), 1)                            AS median_delivery_days,
    ROUND(AVG(promised_days), 1)                               AS avg_promised_days,
    ROUND(MEDIAN(distance_km), 0)                              AS median_distance_km,
    ROUND(SUM(freight_value) / SUM(items_value), 4)            AS freight_to_item_value,
    ROUND(AVG(review_score), 2)                                AS avg_review_score
FROM marts.fct_orders
WHERE is_delivered
GROUP BY 1, 2
ORDER BY late_orders DESC
