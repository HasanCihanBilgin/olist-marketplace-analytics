-- One row per order: the main table for analysis.
WITH items AS (
    SELECT
        order_id,
        COUNT(*)                               AS items_count,
        COUNT(DISTINCT seller_id)              AS sellers_count,
        SUM(price)                             AS items_value,
        SUM(freight_value)                     AS freight_value,
        MIN(seller_ship_deadline_at)           AS seller_ship_deadline_at,
        -- main seller / category = the one with the highest item value in the order
        ARG_MAX(seller_id, price)              AS main_seller_id,
        ARG_MAX(category,  price)              AS main_category
    FROM marts.fct_order_items
    GROUP BY order_id
),
payments AS (
    SELECT
        order_id,
        SUM(payment_value)                     AS payment_value,
        ARG_MAX(payment_type, payment_value)   AS main_payment_type,
        MAX(installments)                      AS installments
    FROM staging.stg_order_payments
    GROUP BY order_id
),
base AS (
    SELECT
        o.order_id,
        c.customer_unique_id,
        c.state                                                AS customer_state,
        c.zip_prefix                                           AS customer_zip_prefix,
        o.order_status,
        o.purchased_at,
        DATE_TRUNC('month', o.purchased_at)::DATE              AS purchase_month,
        o.purchased_at >= TIMESTAMP '2017-01-01'
            AND o.purchased_at < TIMESTAMP '2018-09-01'        AS in_analysis_window,

        i.items_count, i.sellers_count, i.main_seller_id, i.main_category,
        i.items_value, i.freight_value,
        i.items_value + i.freight_value                        AS order_value,
        p.payment_value, p.main_payment_type, p.installments,

        -- delivery timeline (days, decimals kept)
        o.order_status = 'delivered' AND o.delivered_at IS NOT NULL AS is_delivered,
        DATE_DIFF('minute', o.purchased_at, o.delivered_at) / 1440.0          AS delivery_days,
        DATE_DIFF('minute', o.purchased_at, o.estimated_delivery_at) / 1440.0 AS promised_days,
        DATE_DIFF('day', o.estimated_delivery_at::DATE, o.delivered_at::DATE) AS days_vs_promise,
        o.delivered_at::DATE > o.estimated_delivery_at::DATE                  AS is_late,
        -- who caused the delay? seller handling vs carrier transit
        o.handed_to_carrier_at > i.seller_ship_deadline_at                    AS seller_missed_ship_deadline,
        DATE_DIFF('minute', o.purchased_at, o.handed_to_carrier_at) / 1440.0  AS handling_days,
        DATE_DIFF('minute', o.handed_to_carrier_at, o.delivered_at) / 1440.0  AS transit_days,

        r.review_score,
        r.review_score <= 2                                    AS is_negative_review,
        r.review_comment IS NOT NULL                           AS has_review_comment,

        o.dq_carrier_before_purchase,
        o.dq_delivered_without_date,
        i.order_id IS NULL                                     AS dq_order_without_items
    FROM staging.stg_orders o
    JOIN staging.stg_customers c       ON c.customer_id = o.customer_id
    LEFT JOIN items i                  ON i.order_id    = o.order_id
    LEFT JOIN payments p               ON p.order_id    = o.order_id
    LEFT JOIN staging.stg_order_reviews r ON r.order_id = o.order_id
)
SELECT
    b.*,
    s.state                                                    AS seller_state,
    -- straight-line (haversine) distance from main seller to customer
    ROUND(6371 * 2 * ASIN(SQRT(
        POWER(SIN(RADIANS(gc.lat - gs.lat) / 2), 2)
        + COS(RADIANS(gs.lat)) * COS(RADIANS(gc.lat))
        * POWER(SIN(RADIANS(gc.lng - gs.lng) / 2), 2)
    )), 1)                                                     AS distance_km,
    -- order sequence per real customer (excluding cancelled/unavailable orders)
    CASE WHEN b.order_status NOT IN ('canceled', 'unavailable') THEN
        ROW_NUMBER() OVER (
            PARTITION BY b.customer_unique_id,
                         b.order_status NOT IN ('canceled', 'unavailable')
            ORDER BY b.purchased_at, b.order_id)
    END                                                        AS customer_order_number
FROM base b
LEFT JOIN staging.stg_sellers s      ON s.seller_id  = b.main_seller_id
LEFT JOIN staging.stg_geolocation gs ON gs.zip_prefix = s.zip_prefix
LEFT JOIN staging.stg_geolocation gc ON gc.zip_prefix = b.customer_zip_prefix
