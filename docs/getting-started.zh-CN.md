# 第一次运行

[English](getting-started.md) · [首页](../README.zh-CN.md) · [用 Java 核对年报](java-audit.zh-CN.md)

在仓库根目录使用 Python 3.11 或更高版本。下面的示例只用标准库，无需下载财报或配置账号。

## 一条更正怎样改变结论？

[虚构样本](../artifacts/examples/disclosures.csv)包含三家公司、四个项目和九条披露记录。运行两次，比较 Sensor 项目。

```sh
python3 -B -m src.quant_alternative_data milestones artifacts/examples/disclosures.csv --as-of 2024-07-09
python3 -B -m src.quant_alternative_data milestones artifacts/examples/disclosures.csv --as-of 2024-07-21
```

| 中国当地日期开始时 | 能看到的阶段 | 原因 |
|---|---|---|
| 7 月 8 日 | 客户验证 | 7 月 3 日的公告到 8 日才入库，当天还不能用 |
| 7 月 9 日 | 批量交付 | 已可看到原公告 |
| 7 月 21 日 | 试产 | 已可看到 20 日发布的更正 |

输出保留原事件日期和当时可见的版本。这是按自然日回看信息的例子，未判断当天是否开市。详见[字段和时间规则](rd.zh-CN.md)。

## 运行其他研究

```sh
python3 -B -m src.quant_alternative_data --help
python3 -B -m src.quant_alternative_data cn1
python3 -B -m src.quant_alternative_data commercial
python3 -B -m src.quant_alternative_data holdout draw
python3 -B -m src.quant_alternative_data us1 --ticker AMD
python3 -B -m src.quant_alternative_data x1 artifacts/x1/public.json --as-of 2026-12-25T09:00:00+08:00
```

| 编号 | 想查什么 | 说明 |
|---|---|---|
| CN1 | 研发阶段、交付与验收 | [汇川案例](pilot.zh-CN.md) · [独立盲审](cn1.zh-CN.md) |
| US1 | 美股业绩公告及后续经营结果 | [英特尔与 AMD](us1.zh-CN.md) |
| X1 | 海外事件如何影响 A 股公司 | [跨市场供应关系](x1.zh-CN.md) |
| M1、M2 | 只用行情时能预测到什么程度 | [海外股票和铜期货基准](market-baselines.zh-CN.md) |

这些编号用于标记研究课题。[代码与数据目录](layout.zh-CN.md)说明了文件位置、旧命令迁移方法和财报接口。

## 数据与测试

使用真实数据前，先看[本地归档](local-archive.zh-CN.md)和[公告索引](filings.zh-CN.md)。公告日期和报告财年不同，例如查到 2025 年底的公告会漏掉 2026 年发布的 2025 财年年报。采集命令会联网。行情测试需要 IANA 时区数据，完整覆盖测试使用 DuckDB 1.4.3。临时目录应位于 Git 仓库外。

```sh
python3 -B -m unittest
uv run --no-project --with duckdb==1.4.3 python -B -m unittest
node --test tests/*.test.mjs
```

[股票池与交易日历](universe.zh-CN.md) · [六个市场的样本](markets.zh-CN.md) · [年报跨年对比](panel.zh-CN.md) · [研究方向](directions.zh-CN.md)
