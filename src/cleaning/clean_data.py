"""
阶段 2：数据治理、标准化与质量检测模块
保留全量原始记录并添加业务状态标记，生成结构化数据质量报告。
"""

import logging
from pathlib import Path
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_FILE = BASE_DIR / "Online Retail.xlsx"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
CLEANED_PARQUET = PROCESSED_DIR / "online_retail_cleaned.parquet"
QUALITY_REPORT_CSV = PROCESSED_DIR / "data_quality_report.csv"


def load_raw_data(file_path: Path = RAW_FILE) -> pd.DataFrame:
    """读取原始 Excel 数据，显式指定关键编码列为字符串避免前导零丢失。"""
    logger.info("正在读取原始数据: %s", file_path)
    df = pd.read_excel(
        file_path,
        dtype={"InvoiceNo": str, "StockCode": str, "Description": str, "Country": str},
    )
    logger.info("原始数据读取完成，共 %d 行，%d 列", len(df), df.shape[1])
    return df


def standardize_data(df: pd.DataFrame) -> pd.DataFrame:
    """标准化字段类型、字符串格式，并派生业务状态标记（不删除原始记录）。"""
    out = df.copy()

    # 字符串标准化
    out["InvoiceNo"] = out["InvoiceNo"].astype(str).str.strip()
    out["StockCode"] = out["StockCode"].astype(str).str.strip()
    out["Description"] = out["Description"].fillna("").astype(str).str.strip()
    out.loc[out["Description"] == "", "Description"] = pd.NA
    out["Country"] = out["Country"].astype(str).str.strip()

    # 数值与日期标准化
    out["InvoiceDate"] = pd.to_datetime(out["InvoiceDate"])
    out["Quantity"] = pd.to_numeric(out["Quantity"], errors="coerce").astype("Int64")
    out["UnitPrice"] = pd.to_numeric(out["UnitPrice"], errors="coerce").astype("float64")

    # CustomerID 转为可空字符串或整数（去除 .0 后缀）
    out["CustomerID"] = (
        out["CustomerID"]
        .dropna()
        .astype(int)
        .astype(str)
        .reindex(out.index)
    )

    # 派生业务标记
    out["is_cancelled"] = out["InvoiceNo"].str.startswith("C", na=False)
    out["is_negative_qty"] = out["Quantity"] < 0
    out["is_zero_or_neg_price"] = out["UnitPrice"] <= 0
    out["is_missing_customer"] = out["CustomerID"].isna()
    out["is_duplicate_row"] = out.duplicated(keep=False)

    # 统一正常销售口径：非取消、数量>0、单价>0
    out["is_valid_sale"] = (
        (~out["is_cancelled"])
        & (out["Quantity"] > 0)
        & (out["UnitPrice"] > 0)
    )

    # 行金额（保留正负，便于计算净销售额与退货冲销）
    out["line_amount"] = out["Quantity"].astype("float64") * out["UnitPrice"]

    return out


def generate_quality_report(df: pd.DataFrame) -> pd.DataFrame:
    """生成结构化数据质量报告。"""
    total = len(df)
    rules = [
        ("DQ-01", "CustomerID", int(df["is_missing_customer"].sum()), "WARN", "客户编号缺失（保留用于整体销售分析，不参与客户复购/RFM）"),
        ("DQ-02", "Description", int(df["Description"].isna().sum()), "WARN", "商品描述缺失"),
        ("DQ-03", "InvoiceNo (C开头)", int(df["is_cancelled"].sum()), "INFO", "取消交易记录（不计入正常销售额，单独统计取消率）"),
        ("DQ-04", "Quantity <= 0", int((df["Quantity"] <= 0).sum()), "INFO", "负数量或零数量记录（含退货与库存调账）"),
        ("DQ-05", "UnitPrice <= 0", int(df["is_zero_or_neg_price"].sum()), "WARN", "零单价或负单价记录（不计入正常销售额）"),
        ("DQ-06", "全字段重复行", int(df.duplicated().sum()), "INFO", "完全重复的明细行（保留并在报告中披露）"),
        ("DQ-07", "有效正常销售(is_valid_sale)", int(df["is_valid_sale"].sum()), "PASS", "满足正常销售口径的交易明细"),
    ]

    report_rows = []
    for rule_id, target, issue_count, status, message in rules:
        report_rows.append(
            {
                "rule_id": rule_id,
                "target": target,
                "checked_count": total,
                "issue_count": issue_count,
                "issue_rate": round(issue_count / total, 4) if total else 0.0,
                "status": status,
                "message": message,
            }
        )
    return pd.DataFrame(report_rows)


def run_cleaning_pipeline() -> None:
    """执行完整的数据清洗与质量报告生成流程。"""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = load_raw_data()
    cleaned_df = standardize_data(raw_df)
    report_df = generate_quality_report(cleaned_df)

    cleaned_df.to_parquet(CLEANED_PARQUET, index=False)
    report_df.to_csv(QUALITY_REPORT_CSV, index=False, encoding="utf-8-sig")

    logger.info("标准化数据已保存至: %s", CLEANED_PARQUET)
    logger.info("数据质量报告已保存至: %s", QUALITY_REPORT_CSV)
    print("\n=== 数据质量报告 ===")
    print(report_df.to_string(index=False))


if __name__ == "__main__":
    run_cleaning_pipeline()
