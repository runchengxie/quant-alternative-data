# 为什么满一年时查不到价格？

[English](exit-evidence.md) · [原研究设计](decade.zh-CN.md)

## 2026 年 12 月 26 日确定的检查规则

原研究已给出价差和缺价数。这次只查固定到期日有哪些记录缺少依据，不增加新的收益假设。

- 按 72e05a6 版的规则重放 A 股现金与研发两项研究，保留原来的控制变量。先按分数取最高和最低各五分之一，再查看结果。组内等权，同分按代码排序，沿用原有入组条件。只跳过还没满一年或未能分组的年度。
- 核对 6 月首个交易日和原始输入。收盘价、成交量、同日复权因子必须为正。依次区分缺日线记录、成交量不可用、收盘价不可用、复权因子不可用。前一日价格不顺延。
- 到期日，高分组按卖出方向标记跌停风险，低分组按买回方向标记涨停风险。区分收盘触及限制和全天单一价格触及限制。缺少或无法使用的限制价格另计。日线无法证明当时能否成交。
- 仅对原来缺价的记录，向后查沪市 20 个交易日，记录首次满足要求的收盘价，分别统计第 1、5、20 个交易日内累计找到多少。事后取得的上市和退市资料只用来解释缺口、排除更换证券的情况。不能据此判定停牌、推算退市补偿或认定全部损失。
- 原研究的结果保持不变。在每个延后窗口，单独重算原有不利情景。高分组仍然缺价时假设跌 100%，低分组假设涨 100%，两组买卖每边各扣 25 个基点。假设只用于本地压力检查，持有期不等长，无法据此估计损失上限或退市回收额。不模拟下单，不发布信号。

## 记录显示了什么？

[按日期查看](exits.html#zh)。Java 和 Python 核对了 18,326 条分组记录，结果一致。现金与研发研究有重叠。共计 205 次缺价，其中 29 次重复。按证券代码和原定到期日去重后，15,657 次观察中有 176 次缺价，涉及 173 只证券。全部缺少当日日线，没有一次仅因复权因子缺失。

| 原分组 | 记录数 | 高分组 / 低分组缺价 | 到期时已退市 | 20 个交易日内找到后续报价 |
|---|---:|---:|---:|---:|
| 现金 | 11,812 | 92 / 60 | 51 | 54 |
| 研发 | 6,514 | 27 / 26 | 28 | 18 |
| 按证券和日期去重 | 15,657 | 共 176 | 61 | 63 |

现金研究中，高分组 92 次缺价里有 41 次已退市，低分组 60 次里有 10 次。两边都删掉，偏差未必互相抵消。现金研究查到报价的记录里，18 次全天处在不利方向的涨跌停价，另有 142 次收盘触及该限制，2 次限制证据不足。研发研究对应为 9、75 和 0 次。日线无法说明委托排队顺序和可成交数量。

### 缺价依据

核对本地保留的[上市与退市日期](https://tushare.pro/document/2?doc_id=25)、[停复牌记录](https://tushare.pro/document/2?doc_id=214)和[涨跌停价](https://tushare.pro/document/2?doc_id=183)。停复牌回执包含 507,827 行，查询范围从 2008 年 1 月到 2026 年 9 月 17 日。只接受明确标记 S 且未注明日内时段的记录。查不到记录时，不能据此认定可交易。

- 61 家公司在到期时已退市。另有 112 次匹配到当日全天停牌记录，涵盖 2018 年 6 月 1 日的全部 51 次缺价。
- 2019 年 6 月 3 日另有 3 家处于暂停上市期间。见[金亚科技，5 月 13 日起](https://www.szse.cn/certificate/secondb/GEMdynamice/t20190510_567085.html)、[龙力生物，5 月 15 日起](https://disc.static.szse.cn/download/disc/disk01/finalpage/2019-05-11/c297053e-b3c9-4873-84e5-e774c058009b.PDF#page=1)和[保千里，5 月 24 日起](https://www.sse.com.cn/disclosure/announcement/listing/stock/c/c_20190517_72734475.shtml)。[核对清单](../artifacts/studies/listing-suspensions.csv)只适用于已核实的日期。

1、5、20 个交易日内分别累计找回 11、37、63 次报价。查看这些缺口后，我们另外查了 60、120 和 252 个交易日内的覆盖数，累计为 88、102、106 次。找到有效报价、股票退市或到 2026 年 12 月 2 日时停止，以最早发生的为准。8 家在重新出现报价前退市。还有 1 家到 252 个交易日仍缺价。单独复查发现，[金亚科技在 2020 年 6 月 18 日进入退市整理期交易](https://static.cninfo.com.cn/finalpage/2020-06-18/1207939820.PDF#page=1)，对应第 255 个交易日，未计入上述数据。

### 退市以后，股东能拿到什么？

[61 家公司的公开出处](../artifacts/studies/delisting-terms.csv)都已收录。可在[名录](exits.html?notice=600747#zh)里搜公司简称、原代码或退市板块代码。下表按本次选用的主要证据分类。一家公司还可能有其他安排。

| 主要证据 | 公司数 | 能确认什么 |
|---|---:|---|
| 换股 | 5 | 能核对比例和承接股票。5 只承接股票在原定到期日都有报价。个人持有资格、零碎股处理和交割日仍要另查。 |
| 现金选择权 | 1 | 符合条件的股东[可以按每股 6.42 元申报](https://static.cninfo.com.cn/finalpage/2024-09-06/1221146786.PDF#page=2)。[总汇款额](https://static.cninfo.com.cn/finalpage/2024-09-13/1221217961.PDF#page=1)无法说明某个股东是否行权。 |
| 股份确权 | 49 | 公告说明登记办法。其中[深天地的公告](https://www.tfzq.com/8960378932557775107.html)列出原代码，退市板块代码来自[后来的股东会公告](https://static.cninfo.com.cn/finalpage/2025-06-04/1223762854.PDF#page=1)。 |
| 转让日公告 | 6 | [大连大福](https://pdf.dfcfw.com/pdf/H2_AN202006161385360414_1.pdf#page=1)和[宋都股份](https://pdf.dfcfw.com/pdf/H2_AN202309111598202041_1.pdf#page=1)列出了开始转让日。另四份原公告见下表。只写预计最晚期限的公告不归入这一类。 |

大连大福更正公告所列的开始转让日是 2020 年 6 月 19 日，比 6 月 1 日的观察日晚 18 天。即使后来能查到报价，原来那天仍然缺价。华业资本的[摘牌公告](https://static.cninfo.com.cn/finalpage/2020-01-31/1207285956.PDF#page=1)写 2020 年 2 月 5 日，[确权公告](https://finance.sina.com.cn/roll/2020-02-21/doc-iimxyqvz4579927.shtml)写 2 月 6 日。两天都落在同一持有期里，所以保留证券主表日期并注明分歧。如果其中一天超出持有期，程序会停止核对。

名录链接公司和券商公告，部分原件由财经网站转载。公司简称方便搜索，匹配时用原交易所代码和退市日期。退市板块代码与换股所得的承接股票代码分别保存。所引文件日期取主要文件的发布页日期或存档日期，PDF 采用存档日期，均按北京时间（UTC+8）。这个日期无法证明首次公开时间。对照文件还可能更晚。

2026 年 12 月 26 日，Java 从原始 18,326 条分组记录开始，Python 从去重后的 176 次缺价开始，两边核对结果一致。7 份主要文件晚于原定到期日，1 家的两份文件有日期分歧。两份列明开始转让日的公告中，有 1 份的开始日迟于到期日。文件日期早于到期日也不足以证明当时已经能取得文件。本次只作事后核对，原有 176 次缺价的分类和后续报价日期都没改。没有据此推算个人实际交割情况、回收金额或新收益。

### 补查四份转让公告（2026 年 12 月 28 日 UTC）

在[全国股转系统](https://www.neeq.com.cn/disclosure/snadc_announcement.html)按退市板块代码和公告日期查找。四份原件的第一页都列了原交易所代码和退市板块代码。下表最后一列保留首轮采用的后续文件。公告列出的日期只说明转让安排，无法证明实际成交，也无法确定每个持有人的回收金额。

| 公司与板块代码 | 公告日期 | 公告所列开始日 | 初期每周竞价次数 | 首轮依据 |
|---|---|---|---:|---|
| [刚泰控股 · 400097](exits.html?notice=600687#zh) | [2021-08-26](https://www.neeq.com.cn/uploads/1/file/public/202108/20210826170734_op1r01wkah.pdf#page=1) | 2021-08-30 | 3 | [公司公告](https://pdf.dfcfw.com/pdf/H2_AN202511121780004415_1.pdf#page=1) |
| [宜华生活 · 400099](exits.html?notice=600978#zh) | [2021-12-06](https://www.neeq.com.cn/uploads/1/file/public/202112/20211206154058_hd50wfpex0.pdf#page=1) | 2021-12-08 | 3 | [报告第 5 页](https://static.sse.com.cn/disclosure/bond/announcement/company/c/new/2026-08-27/122405_20260827_CU4C.pdf#page=5) |
| [中昌数据 · 400172](exits.html?notice=600242#zh) | [2023-08-16](https://www.neeq.com.cn/disclosure/2023/2023-08-16/1692171324_568770.pdf#page=1) | 2023-08-18 | 3 | [公司公告](https://pdf.dfcfw.com/pdf/H2_AN202605251822853664_1.pdf#page=1) |
| [粤泰集团 · 400191](exits.html?notice=600393#zh) | [2023-09-06](https://www.neeq.com.cn/disclosure/2023/2023-09-06/1693985593_619064.pdf#page=1) | 2023-09-08 | 5 | [法院公告](https://pccz.court.gov.cn/pcajxxw/pcgg/ggxq?id=DEA1160FF1C13009AE61FC7CC13A435D) |

刚泰、宜华的开始日分别比原定的 2021 年 6 月 1 日晚 90 天、190 天。宜华后报列出的进入板块时间是 12 月 18 日，但[12 月 22 日的公告](https://www.neeq.com.cn/disclosure/2021/2021-12-22/1640160938_287499.pdf#page=1)已经记载了 17 日的交易。转让安排采用原公告的 8 日，首次实际成交日仍待核实。中昌、粤泰的开始日早于 2024 年 6 月 3 日。中昌[公告调整转让频率](https://www.neeq.com.cn/disclosure/2023/2023-08-31/1693470769_511418.pdf#page=1)，从 2023 年 9 月 4 日起由每周三次改为每周一次。仅凭最初的安排无法判断到期时的流动性。

仍用原来的 18,326 条分组记录和 176 次去重缺价，Java 和 Python 分别复核。改用四份原公告后，晚于原定到期日的主要文件从 7 份变为 6 份。查到具体开始日的 6 家中有 3 家迟于到期日。61 家的证据仍齐全，保留一处退市日期分歧。没有改动价格、缺价分类或收益。

## 离线复现

将原研究私有目录设为 `DECADE`，同一版行情清单设为 `CONTRACT`，仓库外独立的空目录设为 `RUN`。`SUSPEND` 指向已核对的 `suspend_d.parquet`，旁边须有 `suspend_d.receipt.json`。本次使用 Python 3.13、DuckDB 1.4.3 和 Java 21。行情平台代码为 e952518，实际数据版本单独记录。证券主表截至 2026 年 12 月 2 日，日线、复权因子和涨跌停价截至 12 月 18 日。复现时保留来源版本和指纹。

~~~sh
set -eu
umask 077
set -C
mvn -B -ntp -f src/java/pom.xml clean verify
evidence() { python -B -m src.quant_alternative_data exit-evidence "$@"; }
evidence stage "$CONTRACT" "$DECADE" "$RUN/private"
java -Xmx320m -jar src/java/target/filing-audit.jar cn-exits "$RUN/private" > "$RUN/audit.csv"
evidence check "$RUN/private" "$RUN/audit.csv" > "$RUN/diagnostics.json"
evidence trace "$RUN/private" "$RUN/audit.csv" "$CONTRACT" "$SUSPEND" "$RUN/events"
evidence chart "$RUN/events/summary.json" > "$RUN/counts.mjs"
cmp docs/exit-counts.mjs "$RUN/counts.mjs"
evidence notices > "$RUN/notices.mjs"
cmp docs/exit-notices.mjs "$RUN/notices.mjs"
java -Xmx240m -jar src/java/target/filing-audit.jar cn-notices \
  "$RUN/private/positions.csv" artifacts/studies/delisting-terms.csv > "$RUN/timing.json"
python -B - "$RUN" <<'PY'
import json, sys
from pathlib import Path
run = Path(sys.argv[1])
java = json.loads((run / "timing.json").read_bytes())
python = json.loads((run / "events/summary.json").read_bytes())["notice_timing"]
if java != python:
    raise SystemExit("Date counts differ")
print(java)
PY
~~~

复算核对了 77 个原始输入指纹，沿用 CN1 排除规则。每项研究先固定分组，再核查结果。[Java](../src/java/src/main/java/filings/exits/ExitWindow.java) 逐条核对退出窗口，[Python](../src/quant_alternative_data/evaluation/exit_check.py) 独立复查。私有明细、价格检验和回执只保留在任务目录。`chart` 只导出日期和计数。所有汇总均为事后重建。

`notices` 只接受固定的[公开文件索引](../artifacts/studies/delisting-terms.csv)，不读分组数据。`cn-notices` 只输出核对计数。
