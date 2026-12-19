-- 阶段 3.1：构建 DuckDB 数据仓库（事实表与维度表）

CREATE OR REPLACE TABLE fact_sales AS
SELECT
    ROW_NUMBER() OVER () AS sale_id,
    InvoiceNo AS invoice_no,
    StockCode AS stock_code,
    Description AS description,
    Quantity AS quantity,
    InvoiceDate AS invoice_date,
    CAST(InvoiceDate AS DATE) AS date_key,
    UnitPrice AS unit_price,
    line_amount,
    CustomerID AS customer_id,
    Country AS country,
    is_cancelled,
    is_negative_qty,
    is_zero_or_neg_price,
    is_missing_customer,
    is_duplicate_row,
    is_valid_sale
FROM read_parquet('data/processed/online_retail_cleaned.parquet');

CREATE OR REPLACE TABLE dim_date AS
SELECT DISTINCT
    CAST(invoice_date AS DATE) AS date_key,
    EXTRACT(YEAR FROM invoice_date) AS year,
    EXTRACT(MONTH FROM invoice_date) AS month,
    STRFTIME(invoice_date, '%Y-%m') AS year_month,
    EXTRACT(DAY FROM invoice_date) AS day,
    EXTRACT(ISODOW FROM invoice_date) AS day_of_week
FROM fact_sales
ORDER BY date_key;

CREATE OR REPLACE TABLE dim_product AS
SELECT
    stock_code,
    ANY_VALUE(description) FILTER (WHERE description IS NOT NULL) AS product_name,
    COUNT(*) AS total_records,
    MIN(unit_price) FILTER (WHERE unit_price > 0) AS min_valid_price,
    MAX(unit_price) FILTER (WHERE unit_price > 0) AS max_valid_price
FROM fact_sales
GROUP BY stock_code;

CREATE OR REPLACE TABLE dim_customer AS
SELECT
    customer_id,
    ANY_VALUE(country) AS primary_country,
    MIN(invoice_date) AS first_purchase_date,
    MAX(invoice_date) AS last_purchase_date
FROM fact_sales
WHERE customer_id IS NOT NULL
GROUP BY customer_id;

CREATE OR REPLACE TABLE dim_country AS
SELECT
    country,
    CASE WHEN country = 'United Kingdom' THEN '本土市场' ELSE '海外市场' END AS market_type
FROM fact_sales
GROUP BY country;
