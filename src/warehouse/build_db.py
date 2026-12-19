"""
阶段 3：DuckDB 数据仓库与数据集市构建脚本
"""

import logging
from pathlib import Path
import duckdb

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "warehouse" / "retail.duckdb"
WAREHOUSE_SQL = BASE_DIR / "sql" / "warehouse" / "build_warehouse.sql"
MARTS_SQL = BASE_DIR / "sql" / "marts" / "build_marts.sql"


def build_database() -> None:
    """执行数据仓库与数据集市 SQL，构建 DuckDB 数据库并输出各表行数校验。"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    try:
        logger.info("正在构建数据仓库表...")
        con.execute(WAREHOUSE_SQL.read_text(encoding="utf-8"))
        logger.info("正在构建分析数据集市...")
        con.execute(MARTS_SQL.read_text(encoding="utf-8"))

        tables = [
            "fact_sales", "dim_date", "dim_product", "dim_customer", "dim_country",
            "mart_sales", "mart_customer", "mart_product", "mart_country", "mart_exception",
        ]
        print("\n=== DuckDB 数据仓库与集市表行数校验 ===")
        for tbl in tables:
            cnt = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            print(f"{tbl:<18}: {cnt:>8,} 行")
        logger.info("DuckDB 数据库构建完成: %s", DB_PATH)
    finally:
        con.close()


if __name__ == "__main__":
    build_database()
