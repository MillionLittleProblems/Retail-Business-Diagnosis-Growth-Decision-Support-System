"""
自动化测试：验证数据质量报告、DuckDB 数据仓库、核心指标口径一致性与诊断引擎。
"""

import sys
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.analysis.topics import (
    get_overview_kpis,
    get_sales_trend,
    get_customer_rfm_summary,
    get_customer_concentration,
)
from src.diagnosis.engine import build_diagnosis_findings, build_growth_strategies


def test_quality_report_exists_and_valid():
    dq_path = ROOT_DIR / "data" / "processed" / "data_quality_report.csv"
    assert dq_path.exists(), "数据质量报告不存在"
    df = pd.read_csv(dq_path)
    assert len(df) == 7
    assert df["checked_count"].iloc[0] == 541909


def test_overview_kpis_consistency():
    kpis = get_overview_kpis()
    sales_df = get_sales_trend()
    assert abs(kpis["gross_sales"] - sales_df["gross_sales"].sum()) < 1.0
    assert kpis["valid_orders"] == int(sales_df["valid_orders"].sum())
    assert kpis["gross_sales"] > kpis["net_sales"] > 0


def test_customer_rfm_and_concentration():
    rfm = get_customer_rfm_summary()
    conc = get_customer_concentration()
    assert int(rfm["customer_count"].sum()) == conc["total_known_customers"]
    assert 0 < conc["repeat_rate"] < 1
    assert 0 < conc["top_10_pct_sales_share"] < conc["top_20_pct_sales_share"] < 1


def test_diagnosis_and_strategies():
    findings = build_diagnosis_findings()
    strategies = build_growth_strategies()
    assert len(findings) >= 4
    assert len(strategies) >= 3
    for f in findings:
        assert all(k in f for k in ("fact", "inference", "hypothesis", "next_step"))
