-- One row per order. Timestamps typed; data-quality flags added instead of
-- silently dropping rows, so every exclusion is visible downstream.
SELECT
    order_id,
    customer_id,
    order_status,
    CAST(order_purchase_timestamp      AS TIMESTAMP) AS purchased_at,
    CAST(order_approved_at             AS TIMESTAMP) AS approved_at,
    CAST(order_delivered_carrier_date  AS TIMESTAMP) AS handed_to_carrier_at,
    CAST(order_delivered_customer_date AS TIMESTAMP) AS delivered_at,
    CAST(order_estimated_delivery_date AS TIMESTAMP) AS estimated_delivery_at,
    -- 166 orders show the carrier pick-up before the purchase: a source clock/entry error
    CAST(order_delivered_carrier_date AS TIMESTAMP)
        < CAST(order_purchase_timestamp AS TIMESTAMP)                    AS dq_carrier_before_purchase,
    -- 8 orders are "delivered" but have no delivery date
    order_status = 'delivered' AND order_delivered_customer_date IS NULL AS dq_delivered_without_date
FROM raw.orders
