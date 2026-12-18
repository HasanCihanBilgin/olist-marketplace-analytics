-- "Problem sellers": at least 30 orders and a negative-review rate at least
-- twice the marketplace average. How much of the damage do they cause?
WITH thresholds AS (
    SELECT AVG(is_negative_review::INT) * 2 AS bad_rate
    FROM marts.fct_orders
    WHERE order_status NOT IN ('canceled', 'unavailable')
),
flagged AS (
    SELECT
        s.*,
        s.orders >= 30 AND s.negative_review_rate >= t.bad_rate AS is_problem_seller
    FROM marts.dim_sellers s
    CROSS JOIN thresholds t
)
SELECT
    CASE WHEN is_problem_seller THEN 'Problem sellers' ELSE 'All other sellers' END AS seller_group,
    COUNT(*)                                                  AS sellers,
    SUM(orders)                                               AS orders,
    ROUND(SUM(gmv), 0)                                        AS gmv_brl,
    ROUND(SUM(gmv) / SUM(SUM(gmv)) OVER (), 4)                AS share_of_gmv,
    SUM(negative_reviews)                                     AS negative_reviews,
    ROUND(SUM(negative_reviews) * 1.0 / SUM(SUM(negative_reviews)) OVER (), 4) AS share_of_negative_reviews,
    ROUND(SUM(negative_reviews) * 1.0 / SUM(delivered_orders), 4)              AS negative_reviews_per_delivered_order,
    ROUND(AVG(missed_ship_deadline_rate), 4)                  AS avg_missed_ship_deadline_rate,
    ROUND(AVG(late_rate), 4)                                  AS avg_late_rate
FROM flagged
GROUP BY 1
ORDER BY 1 DESC
