-- Sellers ranked by GMV: how concentrated is the marketplace?
WITH ranked AS (
    SELECT
        seller_id, gmv, orders, negative_reviews,
        ROW_NUMBER() OVER (ORDER BY gmv DESC)          AS gmv_rank,
        COUNT(*) OVER ()                               AS sellers
    FROM marts.dim_sellers
)
SELECT
    CEIL(gmv_rank * 10.0 / sellers)::INT               AS gmv_decile,     -- 1 = top 10% of sellers
    COUNT(*)                                           AS sellers,
    ROUND(SUM(gmv), 0)                                 AS gmv_brl,
    ROUND(SUM(gmv) / SUM(SUM(gmv)) OVER (), 4)         AS share_of_gmv,
    ROUND(SUM(negative_reviews) * 1.0 / SUM(SUM(negative_reviews)) OVER (), 4) AS share_of_negative_reviews
FROM ranked
GROUP BY 1
ORDER BY 1
