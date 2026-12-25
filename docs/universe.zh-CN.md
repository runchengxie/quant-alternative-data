# 历史股票池与公告采集

[English](universe.md) · [六市场样本](markets.zh-CN.md) · [待办](todo.zh-CN.md)

先用全部符合条件的证券检查数据覆盖，再用每月按规模重选的股票池做对照。默认区间为 2016 年 1 月至 2025 年 12 月。每个组合只有 120 个月度观测，同一家公司会重复出现。尚未计算收益。

## 两种检查

1. [覆盖诊断](../src/quant_alternative_data/universe/coverage.py)按照完整日历逐月取最后一个交易日，日历还要包含下一个交易日。对当天有记录的证券，用未复权收盘价乘自由流通股本，按结果降序、证券代码升序取前 800。另取月度流动性池中得分最高的 800 只比较重合度。两者都是自定义股票池。研究正式指数需另取各期成分。
2. [时点筛选](../src/quant_alternative_data/universe/selection.py)每次处理一个市场。每月提供一份完整快照，独立核对预计行数、发行人映射和截止时点已知的资格。交易时段使用交易所当地时间，下个交易日执行。月份缺失、数据迟到、合格发行人重复或缺少排名字段时，不生成当月名单。调用方须核实来源和交易日历的完整性。事后重建的名单无法证明历史时点可得。

诊断统计分区缺失、市值字段缺失以及与当前证券主表的差异，不按当前上市状态筛选。对有记录但缺自由流通市值的股票，仅用流通市值作为上界，标出可能改变排名的月份。该办法不能排除整行缺失、价格陈旧或股本修订的影响。测收益前还需处理停牌、换码、退市和公司行为。两种股票池应使用相同交易假设比较信号覆盖、成本与容量。

## 本地复现

```sh
python3 -B -m unittest
uv run --no-project --with duckdb==1.4.3 python -B -m src.quant_alternative_data coverage "$CONTRACT" "$NEW_OUTPUT"
uv run --no-project --with edgartools==6.7.0 python -B -m src.quant_alternative_data us-html "$US1_ARCHIVE"
```

CONTRACT 指向可信的本地 JSON 数据契约。assets 中 trade_cal、instruments、daily、daily_basic、adj_factor 和 universe_by_date 各含 resolved_path。使用上交所开市日期，日数据按 data/trade_date=YYYYMMDD/part.parquet 分区。证券主表提供上市和退市日期，流动性 CSV 包含 trade_date、symbol、liq_metric、selected。NEW_OUTPUT 指向仓库外新的任务目录。程序输出 diagnostic.csv、months.csv 和 summary.json。名单及授权数据保留在私有目录。

## 2026 年 12 月 24 日来源验证

- 美股。US1_ARCHIVE 指向[试点](../artifacts/us1/pilot.json)中英特尔和 AMD 的七份 HTML 文件所在目录。程序先核验指纹，再用 EdgarTools 解析。七份都能读到表格和库存相关文字。本次只验证离线解析。扩大范围时可结合 [SEC 历史索引](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)和 [EdgarTools 本地存储](https://edgartools.readthedocs.io/en/stable/guides/local-storage/)，保留 CIK、申报编号、表单类型、修订及附件原件。区分接收、公开发布和实际取得时间。[SEC 时间说明](https://www.sec.gov/about/webmaster-frequently-asked-questions)
- A 股。实测社区版[巨潮 MCP](https://github.com/youhaozhao/cninfo-mcp) 3.0.0。调用 list_reports，指定 report_type=annual 和 include_variants=true，在 002808 和 300152 两家公司均找到 2023 年两个版本，与[归档编号](../artifacts/studies/cn-expansion-sources.csv)吻合。扩量时保留原始 PDF、查询日期、指纹和更正链。单次检索无法证明完整性。原文及使用条件以[巨潮资讯](https://www.cninfo.com.cn/)为准。仓库不会自行启用 MCP 服务。
