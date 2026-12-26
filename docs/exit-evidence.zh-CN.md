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

61 家中已核对[9 家的条款](../artifacts/studies/delisting-terms.csv)。其中 5 家涉及换股，承接股票在原定到期日均有报价。仍需核实个人持有资格、零碎股处理、交割时间和公司行动，不能直接认定可变现金额。[亚星客车现金选择权](https://static.cninfo.com.cn/finalpage/2024-09-06/1221146786.PDF#page=2)要求有效申报。[资金汇付公告](https://static.cninfo.com.cn/finalpage/2024-09-13/1221217961.PDF#page=1)披露的是总体情况，无法判断某个股东是否行权。另有 3 家有股份确权或转让公告。本次未核实任何个人实际回收金额。其余 52 家的条款待查。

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
~~~

复算核对了 77 个原始输入指纹，沿用 CN1 排除规则。每项研究先固定分组，再核查结果。[Java](../src/java/src/main/java/filings/exits/ExitWindow.java) 逐条核对退出窗口，[Python](../src/quant_alternative_data/evaluation/exit_check.py) 独立复查。私有明细、价格检验和回执只保留在任务目录。`chart` 只导出日期和计数。所有汇总均为事后重建。
