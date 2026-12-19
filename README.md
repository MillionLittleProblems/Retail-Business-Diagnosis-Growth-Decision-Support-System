# 零售经营诊断与增长决策系统 (Retail Business Diagnosis & Growth Decision Support System)

基于 UCI Online Retail 真实交易明细（2010-12-01 至 2011-12-09，共 541,909 条记录），构建从**数据治理 → DuckDB 数据仓库 → 五大专题分析 → 经营诊断证据链 → 增长策略与验证框架**的完整决策支持系统。

## 快速运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 数据清洗与质量报告
python src/cleaning/clean_data.py

# 3. 构建 DuckDB 数据仓库与五大业务集市
python src/warehouse/build_db.py

# 4. 运行自动化测试
pytest tests/test_pipeline.py -v

# 5. 启动 Streamlit 中文交互应用
streamlit run app/main.py
```

## 核心目录结构
- `docs/`：[业务需求与分析框架](docs/business_requirements.md)、[经营指标体系与定义字典](docs/metric_dictionary.md)
- `src/cleaning/`：数据标准化与质量检测
- `sql/warehouse/` & `sql/marts/`：DuckDB 星型模型与五大业务集市 SQL
- `src/analysis/`：五大专题分析查询模块
- `src/diagnosis/`：经营诊断证据链（事实/推断/假设）与策略引擎
- `app/main.py`：Streamlit 中文交互式应用与报告导出
- `tests/test_pipeline.py`：自动化测试
