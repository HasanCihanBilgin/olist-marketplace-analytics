-- How accurate is the delivery date Olist promises at checkout?
SELECT
    days_vs_promise,
    COUNT(*)                                      AS delivered_orders
FROM marts.fct_orders
WHERE is_delivered
  AND days_vs_promise BETWEEN -40 AND 20
GROUP BY 1
ORDER BY 1
