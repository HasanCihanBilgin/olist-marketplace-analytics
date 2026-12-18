-- One row per order item, enriched with product, seller and order context.
SELECT
    i.order_id,
    i.order_item_id,
    i.product_id,
    p.category,
    i.seller_id,
    s.state                                     AS seller_state,
    o.purchased_at,
    o.order_status,
    i.price,
    i.freight_value,
    i.seller_ship_deadline_at,
    o.handed_to_carrier_at,
    o.handed_to_carrier_at > i.seller_ship_deadline_at AS seller_missed_ship_deadline
FROM staging.stg_order_items i
JOIN staging.stg_orders  o ON o.order_id  = i.order_id
LEFT JOIN staging.stg_products p ON p.product_id = i.product_id
LEFT JOIN staging.stg_sellers  s ON s.seller_id  = i.seller_id
