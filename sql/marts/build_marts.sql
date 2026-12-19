-- 阶段 3.3：构建五大分析数据集市

-- 1. 销售分析集市（按月度汇总）
CREATE OR REPLACE TABLE mart_sales AS
SELECT
    d.year_month,
    COUNT(DISTINCT f.invoice_no) FILTER (WHERE f.is_valid_sale) AS valid_orders,
    COUNT(DISTINCT f.customer_id) FILTER (WHERE f.is_valid_sale AND f.customer_id IS NOT NULL) AS active_customers,
    COALESCE(SUM(f.quantity) FILTER (WHERE f.is_valid_sale), 0) AS total_quantity,
    ROUND(COALESCE(SUM(f.line_amount) FILTER (WHERE f.is_valid_sale), 0), 2) AS gross_sales,
    ROUND(COALESCE(SUM(f.line_amount) FILTER (WHERE f.unit_price > 0), 0), 2) AS net_sales,
    ROUND(
        COALESCE(SUM(f.line_amount) FILTER (WHERE f.is_valid_sale), 0)
        / NULLIF(COUNT(DISTINCT f.invoice_no) FILTER (WHERE f.is_valid_sale), 0),
        2
    ) AS aov,
    ROUND(
        COALESCE(SUM(f.quantity) FILTER (WHERE f.is_valid_sale), 0) * 1.0
        / NULLIF(COUNT(DISTINCT f.invoice_no) FILTER (WHERE f.is_valid_sale), 0),
        2
    ) AS upt
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year_month
ORDER BY d.year_month;

-- 2. 客户分析集市（含 RFM 计算，截止日取数据最大日期 2011-12-09）
CREATE OR REPLACE TABLE mart_customer AS
WITH cust_base AS (
    SELECT
        customer_id,
        ANY_VALUE(country) AS country,
        DATEDIFF('day', MAX(CAST(invoice_date AS DATE)), DATE '2011-12-09') AS recency_days,
        COUNT(DISTINCT invoice_no) AS frequency,
        ROUND(SUM(line_amount), 2) AS monetary,
        SUM(quantity) AS total_quantity,
        MIN(CAST(invoice_date AS DATE)) AS first_order_date,
        MAX(CAST(invoice_date AS DATE)) AS last_order_date
    FROM fact_sales
    WHERE is_valid_sale AND customer_id IS NOT NULL
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT
        *,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
    FROM cust_base
)
SELECT
    *,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN '高价值核心客户'
        WHEN f_score >= 4 AND m_score >= 3 THEN '高频忠诚客户'
        WHEN r_score >= 4 AND f_score <= 2 THEN '近期新客/低频客'
        WHEN r_score <= 2 AND (f_score >= 3 OR m_score >= 3) THEN '高价值待召回客户'
        ELSE '一般发展客户'
    END AS rfm_segment
FROM rfm_scores;

-- 3. 商品分析集市
CREATE OR REPLACE TABLE mart_product AS
WITH total_orders AS (
    SELECT COUNT(DISTINCT invoice_no) AS all_valid_orders
    FROM fact_sales
    WHERE is_valid_sale
)
SELECT
    f.stock_code,
    COALESCE(p.product_name, '未知商品') AS product_name,
    COUNT(DISTINCT f.invoice_no) FILTER (WHERE f.is_valid_sale) AS valid_orders,
    ROUND(
        COUNT(DISTINCT f.invoice_no) FILTER (WHERE f.is_valid_sale) * 1.0
        / NULLIF(MAX(t.all_valid_orders), 0),
        4
    ) AS order_coverage_rate,
    COALESCE(SUM(f.quantity) FILTER (WHERE f.is_valid_sale), 0) AS valid_quantity,
    ROUND(COALESCE(SUM(f.line_amount) FILTER (WHERE f.is_valid_sale), 0), 2) AS gross_sales,
    ROUND(ABS(COALESCE(SUM(f.line_amount) FILTER (WHERE f.is_cancelled OR f.is_negative_qty), 0)), 2) AS cancelled_amount,
    COALESCE(ABS(SUM(f.quantity) FILTER (WHERE f.is_cancelled OR f.is_negative_qty)), 0) AS cancelled_quantity
FROM fact_sales f
LEFT JOIN dim_product p ON f.stock_code = p.stock_code
CROSS JOIN total_orders t
GROUP BY f.stock_code, p.product_name;

-- 4. 市场分析集市
CREATE OR REPLACE TABLE mart_country AS
SELECT
    f.country,
    c.market_type,
    COUNT(DISTINCT f.invoice_no) FILTER (WHERE f.is_valid_sale) AS valid_orders,
    COUNT(DISTINCT f.customer_id) FILTER (WHERE f.is_valid_sale AND f.customer_id IS NOT NULL) AS known_customers,
    COALESCE(SUM(f.quantity) FILTER (WHERE f.is_valid_sale), 0) AS total_quantity,
    ROUND(COALESCE(SUM(f.line_amount) FILTER (WHERE f.is_valid_sale), 0), 2) AS gross_sales,
    ROUND(
        COALESCE(SUM(f.line_amount) FILTER (WHERE f.is_valid_sale), 0)
        / NULLIF(COUNT(DISTINCT f.invoice_no) FILTER (WHERE f.is_valid_sale), 0),
        2
    ) AS aov
FROM fact_sales f
JOIN dim_country c ON f.country = c.country
GROUP BY f.country, c.market_type
ORDER BY gross_sales DESC;

-- 5. 经营异常与风险分析集市
CREATE OR REPLACE TABLE mart_exception AS
SELECT
    d.year_month,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE f.is_cancelled) AS cancelled_rows,
    COUNT(DISTINCT f.invoice_no) FILTER (WHERE f.is_cancelled) AS cancelled_orders,
    ROUND(ABS(COALESCE(SUM(f.line_amount) FILTER (WHERE f.is_cancelled), 0)), 2) AS cancelled_amount,
    COUNT(*) FILTER (WHERE f.is_zero_or_neg_price) AS zero_or_neg_price_rows,
    COUNT(*) FILTER (WHERE f.is_missing_customer) AS missing_customer_rows,
    ROUND(COALESCE(SUM(f.line_amount) FILTER (WHERE f.is_valid_sale AND f.is_missing_customer), 0), 2) AS missing_customer_sales
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year_month
ORDER BY d.year_month;
