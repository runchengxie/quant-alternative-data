# 历史股票池与公告采集

[English](universe.md) · [六市场样本](markets.zh-CN.md) · [工程待办](engineering-todo.zh-CN.md)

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

## 2025 财年原版缺口

用 `cn-intake-plan` 的计划、已保存的巨潮索引目录和已下载登记表离线复核。命令输出含公告详情，只在私有任务目录保存。

```sh
python -B -m src.quant_alternative_data fy25-gaps "$PLAN" "$INDEX" "$REGISTRY" --partial
```

用[覆盖图](coverage.html?span=10#zh)核对补录前后的连续财年，并查[原件缺口](research-panel.zh-CN.md)。2016 至 2025 年的结构化财务数据和完整年报原件分开统计。

复核前把其他归档已核实的记录放在私有 CSV 中，字段为 `code,year,url,sha256,path`，其中 path 是以公告编号命名的原件绝对路径。命令可重复加 `--supplement "$CSV"`，逐份核验路径和哈希，保留原快照。只用已核实证券代码和财年的可信清单。三批补采共 1,456 份，另有 X1 的江丰电子公告 1225108970 和单独找回的银之杰公告 1225103586，合并后共 11,458 份不同原件。[12 月 27 日复核](filing-review.zh-CN.md)新增两项版本疑点。原计划仍缺 3,638 份，其中 3,637 份通过新标题检查。批量采集仍暂停，恢复前须重查计划。

预演时未完成的查询记为 pending。正式复核去掉该选项。5,483 个计划查询中有 5,459 个涉及 2025 财年，24 个仅补查往年。逐页核验请求范围、摘要值、机构、证券与公告编号。只取同一主体唯一可识别的原版，保留更正版本的时间顺序。遇到取消、多份原版、存档版本不同或编号冲突就转入复核。无匹配只表示没找到可识别的标题。保留附件网址中的 .pdf 或 .PDF，磁盘文件统一用 .PDF。

2026-12-25 预演使用 8,700 份登记表。3,893 个已核对的查询中，26 项已有原版，3,812 项缺少原版（其中 54 个小写扩展名），29 项标题不明，11 项多份原版，1 项只有带标记版本，14 项无匹配。索引仍在更新。下载前必须重新核对最终清单，不能把预演结果直接当作下载列表。

本次补采限于原任务成功取得 10,000 份并完成全部查询之后，最多增加 5,483 份。由独立任务调用 `fy25_batch.collect`，每次请求前等待 2.2 秒。任何错误均停止，保留已验证回执，不自动重试。仅用作研究，公开时间和可交易时间仍待另行证明。
