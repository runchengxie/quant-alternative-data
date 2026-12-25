# US1 试点 · 两个季度的财报披露

[六市场披露与扩样](markets.zh-CN.md) · [IR CSV](../artifacts/us1/announcements.csv)

本页的时间缺口指申报附件。另行核对的新闻稿时间不能用来填补附件时间。

[English](us1.md) · [首页](../README.zh-CN.md) · [研究待办](todo.zh-CN.md)

本试点比较英特尔和 AMD 在 2026 年第一、二季度的披露。十家公司已覆盖两家，目前只能检验流程，不能说明选股效果。

## 英特尔

| 主题 | 2026 年第一季度 | 2026 年第二季度 | 来源 |
|---|---|---|---|
| 订单 | 未找到 | 未找到 | 8-K 附件 99.1 和 10-Q |
| 客户端产品平均售价同比 | +16% | +27% | 10-Q |
| 服务器产品平均售价同比 | +27% | +48% | 10-Q |
| 库存，百万美元 | 12,426 | 12,492 | 8-K 附件 99.1 |
| 下季度收入指引，十亿美元 | 13.8–14.8 | 15.8–16.8 | 8-K 附件 99.1 |

价格两行是同比增速。英特尔说明，上涨既来自定价，也来自高端产品占比提高，所以不能当作同款产品的涨价幅度。订单“未找到”，是指检索订单、积压订单等英文词后，没有发现公司订单披露。管理层关于需求强劲的表述没有算作订单。

第二季度收入同比增长 25.4%，下一季度同比增长 20.9%。每个增速都用同一份公告里的两个数字计算。英特尔自 2025 年 9 月 12 日起不再合并 Altera，可比性受到影响。这两个增速都是事后结果。

## AMD

[一季度公告](https://ir.amd.com/financial-information/sec-filings/content/0000002488-26-000072/q12026991.htm)和[二季度公告](https://ir.amd.com/financial-information/sec-filings/content/0000002488-26-000121/q22026991.htm)显示，库存从 80.45 亿美元升至 84.68 亿美元。下一季度收入指引中点从 112 亿美元升至 130 亿美元，两次均上下浮动 3 亿美元。两次指引对应不同季度。程序将中点和英特尔的区间指标分别记录。

AMD 只提取了收入、库存和指引。价格与订单为空表示未提取。下一季度结果待补。选样晚于公告发布，准确发布时间尚未核实，不能进入历史回放。

## 还缺什么

- **问答。** 没有获得授权的电话会文字稿，因此只报告仅用申报文件的基线。
- **发布时间。** 准确发布时刻未知。记录保留申报日期，`published_at` 留空。因此英特尔的时点关联返回 `undated_release`。
- **收益。** 没有获准使用的价格来源，因此不报告 5 日或 20 日收益。计算只用合成价格测试过。
- **其他公司。** 其余八家标记为 `not_collected`。
- **复核。** 记录只提取过一遍，没有独立复核。

英特尔的文件来自[英特尔投资者关系网站](https://www.intc.com/filings-reports/all-sec-filings)，该网站提供其 SEC 申报文件的副本。SEC.gov 拒绝了本环境的自动请求，因此尚未与 EDGAR 原件比对。

十家公司是研究者自定的半导体分组。名单于 2026 年 12 月 24 日固定，当时没有查看任何收益，但英特尔的这些业绩已经公开。选择英特尔是因为它的文件可以下载。两项选择都存在选择偏差。

## 复现

在仓库根目录运行，只需 Python 3.11+ 标准库。

```sh
python3 -B -m src.quant_alternative_data us1
python3 -B -m src.quant_alternative_data us1 --ticker AMD
python3 -B -m src.quant_alternative_data us1 --as-of 2026-12-31T00:00:00+00:00
python3 -B -m unittest tests.test_us1
```

前两条命令给出事后视图。第三条找不到可用记录，因为发布时间未知。

如需对照原文，把七份文件下载到 Git 之外，再核对哈希和引文。

[配置归档路径](local-archive.zh-CN.md)

```sh
root=$(python3 -B -m src.quant_alternative_data archive path) || exit 1
mkdir -p "$root/tasks" || exit 1
run=$(mktemp -d "$root/tasks/us1-XXXXXXXX") || exit 1
python3 -c "import json; print(*[s['url'] for s in json.load(open('artifacts/us1/pilot.json'))['sources']], sep='\n')" |
  (cd "$run" && xargs -n 1 curl -fsSLO)
python3 -B -m src.quant_alternative_data us1 --verify "$run"
```

## 关联规则

1. 来源的可用时间取 `published_at` 和 `first_seen_at` 中较晚的一个，两者都必须带时区。缺少任一时间，就不进入回放。
2. 原始业绩公告可用后的第一个收盘价为起点。信号只使用该收盘之前可用的来源，之后发布的 10-Q 或更正不会改变信号。
3. 下季度增速必须在起点之后首次可用，并早于截止时间。
4. 收益从起点收盘算到第 5 或第 20 个交易日收盘。行业收益是其余九家公司的等权平均。
5. 缺少任何一个价格时，结果留空并列出公司，不会悄悄剔除同行。尚未走完的窗口同样留空。
6. 分析师提问单独计数，不能作为公司数据。管理层回答不会进入仅用申报文件的基线。文字稿必须记录授权。

调用方需要提供完整的交易日历，以及经过拆股和分红调整的价格。代码无法发现日历缺日或价格未调整。没有数字的表述暂不记录。

[记录、引文和来源链接](../artifacts/us1/pilot.json)。`tests/test_us1.py` 中 `SyntheticTests` 的例子全部为虚构。
