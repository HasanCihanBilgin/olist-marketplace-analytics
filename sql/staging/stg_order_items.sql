-- One row per item in an order (an order with 3 units of a product has 3 rows).
SELECT
    order_id,
    CAST(order_item_id AS INTEGER)                    AS order_item_id,
    product_id,
    seller_id,
    CAST(shipping_limit_date AS TIMESTAMP)            AS seller_ship_deadline_at,
    CAST(price         AS DECIMAL(10, 2))             AS price,
    CAST(freight_value AS DECIMAL(10, 2))             AS freight_value
FROM raw.order_items
