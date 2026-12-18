-- customer_id is created per order; customer_unique_id identifies the person.
-- Zip prefixes lost their leading zero in the source export (24k rows): restore it.
SELECT
    customer_id,
    customer_unique_id,
    LPAD(customer_zip_code_prefix, 5, '0') AS zip_prefix,
    customer_city                          AS city,
    customer_state                         AS state
FROM raw.customers
