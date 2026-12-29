-- Create analytics schema
CREATE SCHEMA IF NOT EXISTS analytics;


-- 1. Monthly revenue
-- Revenue means product item value,
-- excluding freight charges.

CREATE OR REPLACE VIEW analytics.monthly_revenue AS
SELECT
    DATE_TRUNC(
        'month',
        o.order_purchase_timestamp
    )::DATE AS month,

    COUNT(DISTINCT o.order_id) AS total_orders,

    ROUND(
        SUM(oi.price)::NUMERIC,
        2
    ) AS product_revenue,

    ROUND(
        SUM(oi.freight_value)::NUMERIC,
        2
    ) AS freight_revenue

FROM staging.orders o

JOIN staging.order_items oi
    ON o.order_id = oi.order_id

WHERE o.order_status = 'delivered'

GROUP BY 1;


-- 2. Revenue by product category

CREATE OR REPLACE VIEW analytics.category_revenue AS
SELECT
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'unknown'
    ) AS category,

    COUNT(DISTINCT o.order_id) AS total_orders,

    COUNT(*) AS total_items,

    ROUND(
        SUM(oi.price)::NUMERIC,
        2
    ) AS product_revenue

FROM staging.order_items oi

JOIN staging.orders o
    ON oi.order_id = o.order_id

JOIN staging.products p
    ON oi.product_id = p.product_id

LEFT JOIN staging.category_translation ct
    ON p.product_category_name =
       ct.product_category_name

WHERE o.order_status = 'delivered'

GROUP BY 1;


-- 3. Order status summary

CREATE OR REPLACE VIEW analytics.order_status_summary AS
SELECT
    order_status,
    COUNT(*) AS total_orders

FROM staging.orders

GROUP BY order_status;


-- 4. Customer state summary

CREATE OR REPLACE VIEW analytics.customer_state_summary AS
SELECT
    c.customer_state,

    COUNT(DISTINCT c.customer_id) AS customers,

    COUNT(DISTINCT o.order_id) AS total_orders

FROM staging.customers c

LEFT JOIN staging.orders o
    ON c.customer_id = o.customer_id

GROUP BY c.customer_state;