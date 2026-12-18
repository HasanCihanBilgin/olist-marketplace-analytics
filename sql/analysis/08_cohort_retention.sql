-- Monthly cohorts: share of customers ordering again N months after their
-- first month (same-month repeats are excluded: they are mostly split baskets).
WITH activity AS (
    SELECT DISTINCT
        c.customer_unique_id,
        c.cohort_month,
        DATE_DIFF('month', c.cohort_month, o.purchase_month) AS months_since_first
    FROM marts.dim_customers c
    JOIN marts.fct_orders o USING (customer_unique_id)
    WHERE o.customer_order_number IS NOT NULL
      AND o.in_analysis_window
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS customers
    FROM marts.dim_customers
    WHERE cohort_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY 1
)
SELECT
    a.cohort_month,
    s.customers                                           AS cohort_customers,
    a.months_since_first,
    COUNT(*)                                              AS active_customers,
    ROUND(COUNT(*) * 1.0 / s.customers, 4)                AS retention_rate
FROM activity a
JOIN cohort_size s USING (cohort_month)
WHERE a.months_since_first BETWEEN 1 AND 12
GROUP BY 1, 2, 3
ORDER BY 1, 3
