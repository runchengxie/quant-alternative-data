# 量化投资中的另类数据研究

[English](README.md)

[本地归档与离线核验](docs/local-archive.zh-CN.md)

[导入巨潮和 SEC 公告索引](docs/filings.zh-CN.md)

[美股与 A 股研究待办](docs/todo.zh-CN.md)

[复核 27 份漏检报告](docs/exceptions.zh-CN.md)

[互动研究页](https://runchengxie.github.io/quant-alternative-data/#zh)

[100 份真实年报的覆盖试验](docs/pilot.zh-CN.md) · [九个研究方向与候选数据源](docs/directions.zh-CN.md)

## 虚构案例演示


一家企业披露了研发样品，客户何时真正收到量产产品？第一个课题为 A 股研究整理每个时间点能看到的研发进展。示例使用 **3 家虚构公司、4 个项目、9 条披露记录**，尚未检验盈利预测或股票收益。

## 还原当日开盘前可见的记录

在仓库根目录运行以下命令。只需 Python 3.11 或更高版本的标准库。

```sh
python3 milestones.py examples/disclosures.csv --as-of 2024-07-09
python3 milestones.py examples/disclosures.csv --as-of 2024-07-21
python3 -m unittest
```

对比 Sensor 项目。公司的一份公告延迟入库，后来又发布了更正。

| 观察日 | 当时可见的最新进展 | 原因 |
|---|---|---|
| 7 月 8 日 | 客户验证 | 7 月 3 日的公告直到 7 月 8 日才入库，当天暂不使用。 |
| 7 月 9 日 | 批量交付 | 此时可见原公告的表述。 |
| 7 月 21 日 | 试产 | 7 月 20 日的更正已可见。 |

观察日按中国当地自然日计算，示例不判断是否开市，也不生成交易指令。输出 CSV 保留事件首次披露日期及当前可见版本的出处。

[研究方案与字段说明](docs/rd.zh-CN.md) · [虚构披露样本](examples/disclosures.csv)

下一步检验控制披露篇幅后，项目进展能否改善收入预测。招聘、专利、中标记录和社交媒体均为候选来源，仍需核对覆盖范围和历史可用时间。
