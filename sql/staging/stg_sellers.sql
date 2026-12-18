SELECT
    seller_id,
    LPAD(seller_zip_code_prefix, 5, '0') AS zip_prefix,
    LOWER(TRIM(seller_city))              AS city,
    seller_state                          AS state
FROM raw.sellers
