-- Seller scorecard. Order-level metrics use orders where the seller is the
-- main seller; GMV uses every item the seller sold.
WITH item_level AS (
    SELECT
        seller_id,
        ANY_VALUE(seller_state)                 AS state,
        COUNT(DISTINCT order_id)                AS orders,
        COUNT(*)                                AS items_sold,
        SUM(price)                              AS gmv,
        MIN(purchased_at)                       AS first_sale_at,
        MAX(purchased_at)                       AS last_sale_at
    FROM marts.fct_order_items
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY seller_id
),
order_level AS (
    SELECT
        main_seller_id                           AS seller_id,
        COUNT(*) FILTER (WHERE is_delivered)     AS delivered_orders,
        AVG(review_score)                        AS avg_review,
        AVG(is_negative_review::INT)             AS negative_review_rate,
        AVG(is_late::INT) FILTER (WHERE is_delivered)                      AS late_rate,
        AVG(seller_missed_ship_deadline::INT) FILTER (WHERE is_delivered)  AS missed_ship_deadline_rate,
        MEDIAN(handling_days) FILTER (WHERE is_delivered AND NOT dq_carrier_before_purchase) AS median_handling_days,
        COUNT(*) FILTER (WHERE is_negative_review)                         AS negative_reviews
    FROM marts.fct_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY main_seller_id
)
SELECT
    i.*,
    o.delivered_orders,
    o.avg_review,
    o.negative_review_rate,
    o.negative_reviews,
    o.late_rate,
    o.missed_ship_deadline_rate,
    o.median_handling_days
FROM item_level i
LEFT JOIN order_level o USING (seller_id)
