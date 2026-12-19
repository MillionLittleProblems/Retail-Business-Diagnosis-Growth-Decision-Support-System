"""
阶段 5：经营诊断与增长策略引擎
基于阶段 4 的真实指标，输出结构化诊断证据链（事实/推断/假设）与可验证策略建议。
"""

from src.analysis.topics import (
    get_overview_kpis,
    get_customer_concentration,
    get_customer_rfm_summary,
    get_country_performance,
)


def build_diagnosis_findings() -> list[dict]:
    """生成基于真实数据的经营诊断证据链。"""
    kpis = get_overview_kpis()
    conc = get_customer_concentration()
    rfm = get_customer_rfm_summary()
    countries = get_country_performance(5)

    cancel_rate_amount = round(kpis["cancelled_amount"] / kpis["gross_sales"] * 100, 2) if kpis["gross_sales"] else 0.0
    uk_sales = float(countries.loc[countries["country"] == "United Kingdom", "gross_sales"].sum())
    uk_share = round(uk_sales / kpis["gross_sales"] * 100, 2) if kpis["gross_sales"] else 0.0

    recall_row = rfm[rfm["rfm_segment"] == "高价值待召回客户"]
    recall_cnt = int(recall_row["customer_count"].iloc[0]) if not recall_row.empty else 0
    recall_sales = float(recall_row["total_sales"].iloc[0]) if not recall_row.empty else 0.0

    return [
        {
            "id": "DIAG-01",
            "title": "头部客户高度集中，大客户流失风险直接影响营收基本盘",
            "fact": f"Top 10% 客户贡献了 {conc['top_10_pct_sales_share']*100:.2f}% 的已知客户销售额，Top 20% 贡献 {conc['top_20_pct_sales_share']*100:.2f}%。",
            "inference": "企业营收高度依赖少数高频大额买家（具有明显的 B2B/批发采购特征），一旦头部客户采购频次下降，整体营收将出现剧烈波动。",
            "hypothesis": "部分头部客户可能存在季节性备货周期或因竞品价格/履约体验切换供应商（需结合客户拜访记录与竞品数据验证）。",
            "next_step": "按月追踪 Top 50 客户的采购间隔与客单价变化，对连续 60 天未下单的头部客户触发人工回访。",
        },
        {
            "id": "DIAG-02",
            "title": "取消及负向交易金额偏高，形成显性营收损耗",
            "fact": f"有效订单 {kpis['valid_orders']:,} 笔，取消订单 {kpis['cancelled_orders']:,} 笔，取消金额达 £{kpis['cancelled_amount']:,.2f}（占正常销售额 {cancel_rate_amount}%）。",
            "inference": "近 8.4% 的正常销售额被取消或退货冲销，显著拉低了净销售额与履约效率。",
            "hypothesis": "大额取消可能源于批发客户错下单、库存不足导致的被动取消，或特定商品描述与实物不符（需结合客服工单与退货原因码验证）。",
            "next_step": "按商品与客户维度拆解高频取消订单，区分“大额批发调账”与“常规零售退货”。",
        },
        {
            "id": "DIAG-03",
            "title": "存在大量高价值待召回客户，复购激活空间明确",
            "fact": f"RFM 分群中「高价值待召回客户」共 {recall_cnt} 人，历史累计消费 £{recall_sales:,.2f}，但平均距数据截止日已 161.9 天未购买。",
            "inference": "该群体历史购买力强，但近期活跃度明显下滑，是性价比最高的存量唤醒池。",
            "hypothesis": "由于数据集仅覆盖 1 年，部分客户可能属于年度/半年度采购周期，未必已彻底流失（需拉长观察窗口至 18-24 个月验证）。",
            "next_step": "针对该群体设计分层触达测试，观察 30/60 天内的复购唤醒率。",
        },
        {
            "id": "DIAG-04",
            "title": "市场结构高度集中于英国本土，海外高客单市场尚未规模化",
            "fact": f"英国本土贡献 {uk_share}% 的正常销售额；海外市场中荷兰（9 名客户，AOV £3,036.66）与爱尔兰（3 名客户，AOV £984.22）客单价远高于英国（£500.87）。",
            "inference": "海外市场目前主要由少数大额批发商支撑，德国、法国等邻近欧洲市场客户数较多（94/87 人）但客单价仍有提升空间。",
            "hypothesis": "海外市场增长受限于跨境物流成本、本地化选品或渠道拓展不足（需结合物流费用与市场推广数据验证）。",
            "next_step": "重点维护荷兰、爱尔兰核心批发客户，并在德法市场测试高客单商品组合推荐。",
        },
    ]


def build_growth_strategies() -> list[dict]:
    """生成可执行、可验证的增长策略建议与效果验证框架。"""
    return [
        {
            "id": "STR-01",
            "name": "高价值待召回客户分级唤醒计划",
            "target": "669 名「高价值待召回客户」",
            "action": "按历史消费额分两档，在 30 天内通过专属客户经理回访或定向新品目录触达，提供阶梯满减或优先备货权益。",
            "priority": "P0（高价值、低触达成本）",
            "verification_metric": "60 天复购唤醒率、唤醒客户平均客单价（AOV）、净销售额增量",
            "control_method": "随机抽取 20% 作为空白对照组，对比实验组与对照组的 60 天复购率差异",
            "limitation": "当前数据缺少营销触达成本与商品毛利率，无法直接计算真实营销 ROI。",
        },
        {
            "id": "STR-02",
            "name": "高频取消订单与高退货商品专项治理",
            "target": "取消金额 Top 20 商品及高频取消客户",
            "action": "核查大额取消订单的业务原因（错单/缺货/质量），优化商品详情页描述与大单二次确认流程。",
            "priority": "P0（直接减少营收损耗）",
            "verification_metric": "月度取消订单率、取消金额占正常销售额比例",
            "control_method": "实施前后 3 个月同口径取消率对比",
            "limitation": "当前数据无退货原因字段，无法区分物流破损、质量问题或客户主观取消。",
        },
        {
            "id": "STR-03",
            "name": "德法等邻近欧洲市场大客户培育",
            "target": "德国（94 客）、法国（87 客）高频零售/中小批发客户",
            "action": "参考荷兰、爱尔兰高客单商品组合，向德法高频客户定向推荐高复购礼盒与季节性热销品。",
            "priority": "P1（中期市场增量）",
            "verification_metric": "德法市场客单价（AOV）、客户复购频次、海外市场营收占比",
            "control_method": "对比参与组合推荐客户与未参与客户的季度客单价变化",
            "limitation": "缺少跨境履约成本与关税数据，无法评估海外订单的净盈利能力。",
        },
    ]
