-- How does the review score change with days early / late versus the promised date?
SELECT
    CASE
        WHEN days_vs_promise <= -10 THEN '1. 10+ days early'
        WHEN days_vs_promise <= -1  THEN '2. 1-9 days early'
        WHEN days_vs_promise  = 0   THEN '3. On the promised day'
        WHEN days_vs_promise <= 3   THEN '4. 1-3 days late'
        WHEN days_vs_promise <= 7   THEN '5. 4-7 days late'
        WHEN days_vs_promise <= 14  THEN '6. 8-14 days late'
        ELSE                             '7. 15+ days late'
    END                                          AS delivery_vs_promise,
    COUNT(*)                                     AS reviewed_orders,
    ROUND(AVG(review_score), 2)                  AS avg_review_score,
    ROUND(AVG(is_negative_review::INT), 4)       AS negative_review_rate,
    ROUND(AVG((review_score = 5)::INT), 4)       AS five_star_rate
FROM marts.fct_orders
WHERE is_delivered
  AND review_score IS NOT NULL
GROUP BY 1
ORDER BY 1
