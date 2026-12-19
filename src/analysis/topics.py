"""
阶段 4：五大经营专题分析模块
统一从 DuckDB 数据仓库与集市读取数据，供诊断模块与 Streamlit 应用共同调用。
"""

from pathlib import Path
import duckdb
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "warehouse" / "retail.duckdb"


def get_connection() -> duckdb.DuckDBPyConnection:
    """获取只读 DuckDB 连接。"""
    return duckdb.connect(str(DB_PATH), read_only=True)


def get_overview_kpis() -> dict:
    """获取经营总览核心 KPI。"""
    with get_connection() as con:
        row = con.execute("""
            SELECT
                ROUND(SUM(line_amount) FILTER (WHERE is_valid_sale), 2) AS gross_sales,
                ROUND(SUM(line_amount) FILTER (WHERE unit_price > 0), 2) AS net_sales,
                COUNT(DISTINCT invoice_no) FILTER (WHERE is_valid_sale) AS valid_orders,
                COUNT(DISTINCT customer_id) FILTER (WHERE is_valid_sale AND customer_id IS NOT NULL) AS known_customers,
                SUM(quantity) FILTER (WHERE is_valid_sale) AS total_quantity,
                COUNT(DISTINCT invoice_no) FILTER (WHERE is_cancelled) AS cancelled_orders,
                ROUND(ABS(SUM(line_amount) FILTER (WHERE is_cancelled)), 2) AS cancelled_amount
            FROM fact_sales
        """).fetchone()
    gross_sales, net_sales, valid_orders, known_customers, total_quantity, cancelled_orders, cancelled_amount = row
    return {
        "gross_sales": float(gross_sales or 0),
        "net_sales": float(net_sales or 0),
        "valid_orders": int(valid_orders or 0),
        "known_customers": int(known_customers or 0),
        "total_quantity": int(total_quantity or 0),
        "aov": round(gross_sales / valid_orders, 2) if valid_orders else 0.0,
        "cancelled_orders": int(cancelled_orders or 0),
        "cancelled_amount": float(cancelled_amount or 0),
    }


def get_sales_trend() -> pd.DataFrame:
    """专题 1：月度销售表现趋势。"""
    with get_connection() as con:
        return con.execute("SELECT * FROM mart_sales ORDER BY year_month").df()


def get_customer_rfm_summary() -> pd.DataFrame:
    """专题 2：客户 RFM 分群汇总。"""
    with get_connection() as con:
        return con.execute("""
            SELECT
                rfm_segment,
                COUNT(*) AS customer_count,
                ROUND(SUM(monetary), 2) AS total_sales,
                ROUND(AVG(monetary), 2) AS avg_monetary,
                ROUND(AVG(frequency), 2) AS avg_frequency,
                ROUND(AVG(recency_days), 1) AS avg_recency_days
            FROM mart_customer
            GROUP BY rfm_segment
            ORDER BY total_sales DESC
        """).df()


def get_customer_concentration() -> dict:
    """专题 2：客户复购率与头部集中度。"""
    with get_connection() as con:
        df = con.execute("""
            SELECT customer_id, frequency, monetary
            FROM mart_customer
            ORDER BY monetary DESC
        """).df()
    total_cust = len(df)
    total_sales = df["monetary"].sum()
    repeat_cust = int((df["frequency"] >= 2).sum())
    top_10_pct_n = max(1, int(total_cust * 0.1))
    top_20_pct_n = max(1, int(total_cust * 0.2))
    return {
        "total_known_customers": total_cust,
        "repeat_customers": repeat_cust,
        "repeat_rate": round(repeat_cust / total_cust, 4) if total_cust else 0.0,
        "top_10_pct_sales_share": round(df.head(top_10_pct_n)["monetary"].sum() / total_sales, 4) if total_sales else 0.0,
        "top_20_pct_sales_share": round(df.head(top_20_pct_n)["monetary"].sum() / total_sales, 4) if total_sales else 0.0,
    }


def get_top_products(limit: int = 20) -> pd.DataFrame:
    """专题 3：商品销售额排行（排除邮费/手工费等非实体商品编码）。"""
    with get_connection() as con:
        return con.execute(f"""
            SELECT *
            FROM mart_product
            WHERE stock_code NOT IN ('POST', 'DOT', 'M', 'BANK CHARGES', 'AMAZONFEE', 'CRUK')
            ORDER BY gross_sales DESC
            LIMIT {limit}
        """).df()


def get_country_performance(limit: int = 15) -> pd.DataFrame:
    """专题 4：国家与市场表现排行。"""
    with get_connection() as con:
        return con.execute(f"""
            SELECT *
            FROM mart_country
            ORDER BY gross_sales DESC
            LIMIT {limit}
        """).df()


def get_exception_trend() -> pd.DataFrame:
    """专题 5：经营异常与取消交易月度趋势。"""
    with get_connection() as con:
        return con.execute("SELECT * FROM mart_exception ORDER BY year_month").df()


if __name__ == "__main__":
    print("核心 KPI:", get_overview_kpis())
    print("客户集中度:", get_customer_concentration())
    print("\nRFM 分群:\n", get_customer_rfm_summary().to_string(index=False))
    print("\nTop 5 国家:\n", get_country_performance(5).to_string(index=False))
