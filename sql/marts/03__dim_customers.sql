-- One row per real customer (customer_unique_id), describing their first
-- experience and what happened afterwards.
WITH valid AS (
    SELECT * FROM marts.fct_orders
    WHERE customer_order_number IS NOT NULL       -- excludes cancelled / unavailable
),
first_order AS (
    SELECT * FROM valid WHERE customer_order_number = 1
),
second_order AS (
    SELECT customer_unique_id, purchased_at AS second_order_at
    FROM valid WHERE customer_order_number = 2
),
-- A "return" is a new order placed at least 1 day after the first one.
-- Orders on the same day are usually one basket split across sellers,
-- not a customer coming back (869 customers only have same-day "repeats").
returns AS (
    SELECT
        v.customer_unique_id,
        MIN(DATE_DIFF('day', f.purchased_at, v.purchased_at))  AS days_to_return
    FROM valid v
    JOIN first_order f USING (customer_unique_id)
    WHERE DATE_DIFF('day', f.purchased_at, v.purchased_at) >= 1
    GROUP BY v.customer_unique_id
),
totals AS (
    SELECT
        customer_unique_id,
        COUNT(*)                              AS orders,
        SUM(order_value)                      AS total_spend,
        MAX(purchased_at)                     AS last_order_at
    FROM valid
    GROUP BY customer_unique_id
)
SELECT
    f.customer_unique_id,
    f.customer_state                          AS state,
    f.purchased_at                            AS first_order_at,
    f.purchase_month                          AS cohort_month,
    f.order_value                             AS first_order_value,
    f.main_category                           AS first_order_category,
    f.is_delivered                            AS first_order_delivered,
    f.is_late                                 AS first_order_late,
    f.days_vs_promise                         AS first_order_days_vs_promise,
    f.review_score                            AS first_order_review,
    t.orders,
    t.total_spend,
    t.last_order_at,
    t.orders > 1                              AS is_repeat_customer,
    s.second_order_at,
    DATE_DIFF('day', f.purchased_at, s.second_order_at) AS days_to_second_order,
    r.days_to_return IS NOT NULL                        AS returned,
    r.days_to_return,
    COALESCE(r.days_to_return <= 180, FALSE)            AS returned_within_180d,
    -- 180-day follow-up is only complete for customers who started before March 2018
    f.purchased_at < TIMESTAMP '2018-03-01'             AS has_180d_followup
FROM first_order f
JOIN totals t            USING (customer_unique_id)
LEFT JOIN second_order s USING (customer_unique_id)
LEFT JOIN returns r      USING (customer_unique_id)
