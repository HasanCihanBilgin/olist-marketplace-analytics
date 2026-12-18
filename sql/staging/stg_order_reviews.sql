-- The source has 547 orders with more than one review and review_ids that are
-- reused across orders. Keep one review per order: the most recently answered.
SELECT
    review_id,
    order_id,
    CAST(review_score AS INTEGER)                          AS review_score,
    NULLIF(TRIM(review_comment_message), '')               AS review_comment,
    CAST(review_creation_date    AS TIMESTAMP)             AS review_created_at,
    CAST(review_answer_timestamp AS TIMESTAMP)             AS review_answered_at
FROM raw.order_reviews
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY CAST(review_answer_timestamp AS TIMESTAMP) DESC, review_id
) = 1
