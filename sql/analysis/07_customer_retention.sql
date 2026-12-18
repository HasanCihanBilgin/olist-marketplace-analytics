-- How many customers come back, and how fast?
SELECT
    COUNT(*)                                                        AS customers,
    ROUND(AVG(returned::INT), 4)                                    AS ever_returned_rate,
    ROUND(AVG(returned_within_180d::INT) FILTER (WHERE has_180d_followup), 4) AS returned_within_180d_rate,
    ROUND(MEDIAN(days_to_return), 0)                                AS median_days_to_return,
    ROUND(AVG(total_spend) FILTER (WHERE returned), 2)              AS avg_lifetime_spend_returning,
    ROUND(AVG(total_spend) FILTER (WHERE NOT returned), 2)          AS avg_lifetime_spend_one_time,
    ROUND(SUM(total_spend - first_order_value) FILTER (WHERE returned)
          / SUM(total_spend), 4)                                    AS share_of_spend_from_returns
FROM marts.dim_customers
