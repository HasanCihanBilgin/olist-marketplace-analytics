-- 1M rows -> one point per zip prefix. 42 points fall outside Brazil's bounding
-- box (bad geocoding) and are removed before averaging.
SELECT
    LPAD(geolocation_zip_code_prefix, 5, '0') AS zip_prefix,
    AVG(CAST(geolocation_lat AS DOUBLE))      AS lat,
    AVG(CAST(geolocation_lng AS DOUBLE))      AS lng,
    COUNT(*)                                  AS source_points
FROM raw.geolocation
WHERE CAST(geolocation_lat AS DOUBLE) BETWEEN -34 AND 5.3
  AND CAST(geolocation_lng AS DOUBLE) BETWEEN -74 AND -34
GROUP BY 1
