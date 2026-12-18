SELECT
    order_id,
    CAST(payment_sequential   AS INTEGER)       AS payment_sequential,
    payment_type,
    CAST(payment_installments AS INTEGER)       AS installments,
    CAST(payment_value        AS DECIMAL(10, 2)) AS payment_value
FROM raw.order_payments
WHERE payment_type <> 'not_defined'          -- 3 rows, all with value 0
