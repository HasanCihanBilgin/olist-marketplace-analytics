-- English category names. Two categories are missing from Olist's translation
-- table and 610 products have no category at all.
SELECT
    p.product_id,
    COALESCE(
        t.product_category_name_english,
        CASE p.product_category_name
            WHEN 'pc_gamer' THEN 'pc_gamer'
            WHEN 'portateis_cozinha_e_preparadores_de_alimentos' THEN 'portable_kitchen_appliances'
        END,
        'unknown'
    )                                                   AS category,
    CAST(p.product_photos_qty AS INTEGER)               AS photos_qty,
    CAST(p.product_description_lenght AS INTEGER)       AS description_length,  -- typo is in the source
    NULLIF(CAST(p.product_weight_g AS INTEGER), 0)      AS weight_g,            -- 0 g is not a real weight
    CAST(p.product_length_cm AS INTEGER)
        * CAST(p.product_height_cm AS INTEGER)
        * CAST(p.product_width_cm  AS INTEGER)          AS volume_cm3
FROM raw.products p
LEFT JOIN raw.category_translation t
    ON t.product_category_name = p.product_category_name
