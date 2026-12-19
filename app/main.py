"""
阶段 6：零售经营诊断与增长决策系统 - Streamlit 中文交互应用
"""

import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.analysis.topics import (
    get_overview_kpis,
    get_sales_trend,
    get_customer_rfm_summary,
    get_customer_concentration,
    get_top_products,
    get_country_performance,
    get_exception_trend,
)
from src.diagnosis.engine import build_diagnosis_findings, build_growth_strategies

st.set_page_config(
    page_title="零售经营诊断与增长决策系统",
    page_icon="📊",
    layout="wide",
)

st.title("📊 零售经营诊断与增长决策系统")
st.caption("基于 UCI Online Retail 真实交易明细（2010-12 至 2011-12）| 数据治理 → DuckDB 数仓 → 专题分析 → 经营诊断 → 增长策略")

page = st.sidebar.radio(
    "功能导航",
    [
        "1. 经营总览",
        "2. 销售与异常分析",
        "3. 客户与 RFM 分析",
        "4. 商品与市场分析",
        "5. 经营诊断与增长策略",
        "6. 数据质量与报告导出",
    ],
)

kpis = get_overview_kpis()

if page == "1. 经营总览":
    st.subheader("核心经营指标（统一正常销售口径）")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("正常总销售额", f"£{kpis['gross_sales']:,.2f}")
    c2.metric("净销售额（扣减取消）", f"£{kpis['net_sales']:,.2f}")
    c3.metric("有效订单量", f"{kpis['valid_orders']:,}")
    c4.metric("平均客单价 (AOV)", f"£{kpis['aov']:,.2f}")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("已知活跃客户数", f"{kpis['known_customers']:,}")
    c6.metric("销售总件数", f"{kpis['total_quantity']:,}")
    c7.metric("取消订单数", f"{kpis['cancelled_orders']:,}")
    c8.metric("取消/冲销金额", f"£{kpis['cancelled_amount']:,.2f}")

    st.info("口径说明：正常销售额仅统计 Quantity > 0、UnitPrice > 0 且非 C 开头取消订单的明细；原始数据缺失商品成本与营销费用，故不计算毛利与 ROI。")

    sales_df = get_sales_trend()
    fig = px.line(
        sales_df,
        x="year_month",
        y=["gross_sales", "net_sales"],
        markers=True,
        title="月度正常销售额 vs 净销售额趋势",
        labels={"year_month": "月份", "value": "金额 (£)", "variable": "口径"},
    )
    st.plotly_chart(fig, use_container_width=True)

elif page == "2. 销售与异常分析":
    st.subheader("月度销售表现与取消异常追踪")
    sales_df = get_sales_trend()
    exc_df = get_exception_trend()

    fig_orders = px.bar(
        sales_df,
        x="year_month",
        y="valid_orders",
        title="月度有效订单量趋势",
        labels={"year_month": "月份", "valid_orders": "有效订单数"},
    )
    st.plotly_chart(fig_orders, use_container_width=True)

    fig_cancel = px.bar(
        exc_df,
        x="year_month",
        y="cancelled_amount",
        title="月度取消交易金额 (£)",
        labels={"year_month": "月份", "cancelled_amount": "取消金额 (£)"},
        color_discrete_sequence=["#EF553B"],
    )
    st.plotly_chart(fig_cancel, use_container_width=True)
    st.dataframe(sales_df, use_container_width=True)

elif page == "3. 客户与 RFM 分析":
    st.subheader("客户价值分层（RFM）与集中度")
    conc = get_customer_concentration()
    c1, c2, c3 = st.columns(3)
    c1.metric("已知客户复购率", f"{conc['repeat_rate']*100:.2f}%", f"复购 {conc['repeat_customers']:,} / {conc['total_known_customers']:,}")
    c2.metric("Top 10% 客户销售贡献", f"{conc['top_10_pct_sales_share']*100:.2f}%")
    c3.metric("Top 20% 客户销售贡献", f"{conc['top_20_pct_sales_share']*100:.2f}%")

    rfm_df = get_customer_rfm_summary()
    fig_rfm = px.bar(
        rfm_df,
        x="rfm_segment",
        y="total_sales",
        color="customer_count",
        title="RFM 各分群总销售额与客户数",
        labels={"rfm_segment": "RFM 分群", "total_sales": "总销售额 (£)", "customer_count": "客户数"},
    )
    st.plotly_chart(fig_rfm, use_container_width=True)
    st.dataframe(rfm_df, use_container_width=True)

elif page == "4. 商品与市场分析":
    st.subheader("商品销售排行与国家市场表现")
    top_n = st.slider("选择展示 Top N 数量", min_value=5, max_value=30, value=15)

    col1, col2 = st.columns(2)
    with col1:
        prod_df = get_top_products(top_n)
        fig_prod = px.bar(
            prod_df.sort_values("gross_sales"),
            x="gross_sales",
            y="product_name",
            orientation="h",
            title=f"Top {top_n} 商品销售额排行（已排除邮费等非实体编码）",
            labels={"gross_sales": "销售额 (£)", "product_name": "商品名称"},
        )
        st.plotly_chart(fig_prod, use_container_width=True)

    with col2:
        ctry_df = get_country_performance(top_n)
        fig_ctry = px.scatter(
            ctry_df,
            x="valid_orders",
            y="aov",
            size="gross_sales",
            color="market_type",
            hover_name="country",
            title=f"Top {top_n} 国家市场：订单量 vs 客单价 (气泡大小=销售额)",
            labels={"valid_orders": "有效订单数", "aov": "平均客单价 (£)", "market_type": "市场类型"},
        )
        st.plotly_chart(fig_ctry, use_container_width=True)

    st.dataframe(ctry_df, use_container_width=True)

elif page == "5. 经营诊断与增长策略":
    st.subheader("经营问题诊断证据链（严格区分事实、推断与假设）")
    for item in build_diagnosis_findings():
        with st.expander(f"{item['id']} | {item['title']}", expanded=True):
            st.markdown(f"- **事实（Fact）**：{item['fact']}")
            st.markdown(f"- **推断（Inference）**：{item['inference']}")
            st.markdown(f"- **待验证假设（Hypothesis）**：{item['hypothesis']}")
            st.markdown(f"- **下一步验证**：{item['next_step']}")

    st.subheader("可执行增长策略与效果验证框架")
    for s in build_growth_strategies():
        with st.expander(f"{s['id']} | {s['name']}（{s['priority']}）", expanded=True):
            st.markdown(f"- **目标对象**：{s['target']}")
            st.markdown(f"- **执行动作**：{s['action']}")
            st.markdown(f"- **验证指标**：{s['verification_metric']}")
            st.markdown(f"- **对照/验证方法**：{s['control_method']}")
            st.markdown(f"- **数据局限**：{s['limitation']}")

elif page == "6. 数据质量与报告导出":
    st.subheader("数据质量审查报告")
    dq_path = ROOT_DIR / "data" / "processed" / "data_quality_report.csv"
    if dq_path.exists():
        st.dataframe(pd.read_csv(dq_path), use_container_width=True)

    st.subheader("导出经营诊断与增长策略报告")
    findings = build_diagnosis_findings()
    strategies = build_growth_strategies()
    report_lines = [
        "# 零售经营诊断与增长策略报告",
        "",
        "## 一、核心经营指标",
        f"- 正常总销售额：£{kpis['gross_sales']:,.2f}",
        f"- 净销售额：£{kpis['net_sales']:,.2f}",
        f"- 有效订单量：{kpis['valid_orders']:,}",
        f"- 平均客单价 (AOV)：£{kpis['aov']:,.2f}",
        f"- 取消订单数：{kpis['cancelled_orders']:,}（取消金额 £{kpis['cancelled_amount']:,.2f}）",
        "",
        "## 二、经营诊断证据链",
    ]
    for f in findings:
        report_lines.extend([
            f"### {f['id']} {f['title']}",
            f"- **事实**：{f['fact']}",
            f"- **推断**：{f['inference']}",
            f"- **假设**：{f['hypothesis']}",
            f"- **验证方向**：{f['next_step']}",
            "",
        ])
    report_lines.append("## 三、增长策略与验证框架")
    for s in strategies:
        report_lines.extend([
            f"### {s['id']} {s['name']} ({s['priority']})",
            f"- **目标对象**：{s['target']}",
            f"- **执行动作**：{s['action']}",
            f"- **验证指标**：{s['verification_metric']}",
            f"- **对照方法**：{s['control_method']}",
            f"- **数据局限**：{s['limitation']}",
            "",
        ])
    report_md = "\n".join(report_lines)
    st.download_button(
        label="📥 下载 Markdown 经营诊断报告",
        data=report_md.encode("utf-8"),
        file_name="retail_diagnosis_report.md",
        mime="text/markdown",
    )
