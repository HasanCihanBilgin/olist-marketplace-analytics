-- Who caused the late deliveries: the seller (handed over to the carrier
-- after the shipping deadline) or the carrier (seller on time, still late)?
SELECT
    CASE WHEN seller_missed_ship_deadline THEN 'Seller missed ship deadline'
         ELSE 'Seller on time' END                         AS seller_handover,
    COUNT(*)                                               AS delivered_orders,
    COUNT(*) FILTER (WHERE is_late)                        AS late_orders,
    ROUND(AVG(is_late::INT), 4)                            AS late_rate,
    ROUND(MEDIAN(handling_days), 1)                        AS median_handling_days,
    ROUND(MEDIAN(transit_days), 1)                         AS median_transit_days,
    ROUND(COUNT(*) FILTER (WHERE is_late) * 1.0
          / SUM(COUNT(*) FILTER (WHERE is_late)) OVER (), 4) AS share_of_all_late_orders
FROM marts.fct_orders
WHERE is_delivered
  AND NOT dq_carrier_before_purchase
  AND seller_missed_ship_deadline IS NOT NULL
GROUP BY 1
ORDER BY 1
