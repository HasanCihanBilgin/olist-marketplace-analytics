# Data dictionary: mart tables

All tables live in `warehouse/olist.duckdb`, schema `marts`.

## marts.fct_orders — one row per order (99,441)

| Column | Type | Meaning |
|---|---|---|
| order_id | text | Order key |
| customer_unique_id | text | The real customer (one person can have many `customer_id`s in the source) |
| customer_state, customer_zip_prefix | text | Delivery address of this order |
| order_status | text | delivered, shipped, canceled, unavailable, invoiced, processing, created, approved |
| purchased_at | timestamp | Purchase time |
| purchase_month | date | First day of the purchase month |
| in_analysis_window | bool | Purchase between 2017-01-01 and 2018-08-31 (complete months) |
| items_count, sellers_count | int | Items and distinct sellers in the order |
| main_seller_id, main_category | text | Seller / category of the most expensive item |
| items_value | decimal | Sum of item prices (GMV of the order) |
| freight_value | decimal | Sum of freight charged |
| order_value | decimal | items_value + freight_value |
| payment_value | decimal | Sum of payments |
| main_payment_type, installments | text, int | Largest payment method; maximum installments |
| is_delivered | bool | Status delivered **and** a delivery date exists |
| delivery_days | double | Days from purchase to delivery |
| promised_days | double | Days from purchase to the delivery date promised at checkout |
| days_vs_promise | int | Delivery date minus promised date (calendar days; positive = late) |
| is_late | bool | Delivered after the promised date |
| seller_missed_ship_deadline | bool | Handed to the carrier after the seller's shipping deadline |
| handling_days | double | Purchase to carrier pick-up |
| transit_days | double | Carrier pick-up to delivery |
| review_score | int | 1–5 (latest review for the order) |
| is_negative_review | bool | review_score ≤ 2 |
| has_review_comment | bool | Review includes a written comment |
| seller_state | text | State of the main seller |
| distance_km | double | Straight-line distance, main seller to customer (zip-prefix centroids) |
| customer_order_number | int | 1 = customer's first valid order; null for cancelled / unavailable orders |
| dq_carrier_before_purchase | bool | Source error: carrier pick-up recorded before purchase (166 orders) |
| dq_delivered_without_date | bool | Source error: delivered status without a date (8 orders) |
| dq_order_without_items | bool | Order has no item rows (775 orders) |

## marts.fct_order_items — one row per order item (112,650)

order_id, order_item_id, product_id, category, seller_id, seller_state, purchased_at, order_status, price, freight_value, seller_ship_deadline_at, handed_to_carrier_at, seller_missed_ship_deadline.

## marts.dim_customers — one row per real customer (94,990)

| Column | Meaning |
|---|---|
| customer_unique_id | Customer key |
| state | State on the first order |
| first_order_at, cohort_month | First valid order and its month |
| first_order_value, first_order_category | Value and main category of the first order |
| first_order_delivered, first_order_late, first_order_days_vs_promise, first_order_review | First experience |
| orders, total_spend, last_order_at | Lifetime totals (valid orders only) |
| is_repeat_customer | More than one valid order (includes same-day split baskets) |
| returned, days_to_return | Ordered again at least 1 day after the first order |
| returned_within_180d | Returned within 180 days |
| has_180d_followup | First order before March 2018, so the 180-day window is complete |

## marts.dim_sellers — seller scorecard (3,053 sellers with valid orders)

seller_id, state, orders, items_sold, gmv, first_sale_at, last_sale_at, delivered_orders, avg_review, negative_review_rate, negative_reviews, late_rate, missed_ship_deadline_rate, median_handling_days. Order-level metrics use the orders where the seller is the main seller.
