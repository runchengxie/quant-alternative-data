# 美股有 335 对同行，到 5 月底为什么还分不出胜负？

[English](us-pair-gaps.md) · [按年查看](profit-pairs.html?market=US#zh) · [原来的配对方法](profit-pairs.zh-CN.md) · [逐年计数](us-pair-data.mjs)

再多等三个月，335 对里只有 16 对能分出胜负。我们用 2019 至 2024 财年的美股年报配对，找出盈利相近的同行，看当年少赚一点、经营现金流却明显更强的那家，次年盈利能不能反超。即使查到 8 月底，我们仍无法确定全部配对的平均反超率是否超过一半。

|次年盈利查到哪天|查全 / 全部|赢|输|查全后的反超率|缺失全输至全赢|
|---|---:|---:|---:|---:|---:|
|5 月 31 日|1,283 / 1,618|760|523|59.26%|47.12% 至 67.57%|
|8 月 31 日|1,299 / 1,618|773|526|59.51%|47.86% 至 67.39%|

我们用次年净利润除以当年年末总资产，比同行高就算赢。没有平局。原来配好的同行保持不变，盈利差距最多 1 个百分点，经营现金流占资产的比重至少领先 5 个百分点。数量按六年加总，反超率和两端的极端假设都先逐年算，再取六年平均。这个范围只考虑原配对里缺结果的影响，没计入抽样误差，也没算股票回报。

## 多等三个月，能解决哪些问题？

335 对里，145 对只缺经营现金流较强的公司，167 对只缺同行，23 对两边都缺。3,236 条公司年度记录因此缺了 358 条。同一家公司可能跨年出现。我们手上的归档本身也可能漏报。

|截至 5 月底，最先卡在哪一步|公司年度记录|
|---|---:|
|归档里没找到同一公司编号、同年 12 月 31 日结账的原版 10-K|281|
|原报不在核对时限内|34|
|原报没有 XBRL 结构化报表标记|5|
|选定的财务字段里，净利润和总资产都没读到|12|
|只缺净利润|26|

只把受时间限制的 34 条再查到 8 月底，补回 18 条公司结果，配对中多了 13 胜、3 负。[2022 财年配对](profit-pairs.html?market=US&year=2022#zh)的 315 对里，能判定的从 234 对增加到 240 对。2024 财年配对的 254 对里，两次都只能判定 195 对。已知结果没有改动。结构化数据缺金额，仍需看原报才能知道报表有没有披露。

## 还缺的这些公司，有什么不同？

我们按美国证监会的公司编号（CIK）查每个年度有没有登记、报送或上市状态的通知。[表格 15](https://www.sec.gov/files/form15.pdf) 涉及终止登记或暂停报送等事项。[表格 25](https://www.sec.gov/files/form25.pdf) 可能只涉及某一类证券撤销上市。仅凭通知无法判定普通股是否退市、为什么缺结果、股东是否亏损。

|截至 5 月底|公司年度记录|表格 15|表格 25|两种都有|至少一种，去重|
|---|---:|---:|---:|---:|---:|
|缺结果|358|217|224|184|257（71.8%）|
|已知结果|2,878|63|165|41|187（6.5%）|
|缺结果中未找到原报的部分|281|213|214|182|245（87.2%）|

两组差距这么大，直接用查全的公司代表全部同行会有风险。未找到原报的 281 条里，有 4 条查到结账日相近的境外发行人年报，没查到相近日期改结账日的 10-K 或过渡年报。我们保留原来的公司、结账日和申报类型。公司重组、编号变更和通知涉及的证券仍需逐一查证。

## 复核口径

- 固定[原配对](profit-pairs.zh-CN.md)及原来的筛选条件。144 家与其他公司共用申报编号的候选公司仍然排除，部分共用关系要到后来才能查到。我们已知道原来各年的反超率，2026 年 12 月 30 日（UTC）在本次比对前保存了[方案指纹和 5 月计数](../artifacts/studies/us-pair-gaps.json)。没有独立时间戳。
- [美国证监会归档](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)标注日期为 2026 年 12 月 26 日，12 月 28 日（UTC）收到。读取同一 CIK 下保存的全部申报记录，包括主文件未链接的历史页。对照[原索引](sec-cash.zh-CN.md)逐项核实自然年 10-K 和 10-K/A，只用唯一一份符合条件的原版 10-K。以 2022 财年配对为例，次年须在 2023 年 12 月 31 日结账。申报日和按纽约时间换算的受理日都要晚于结账日，且最晚为 2024 年 5 月 31 日。延长核对时改为 8 月 31 日。两个日期都由研究选定。
- 按原申报编号、财年和美元单位，取全年净利润 `us-gaap:NetIncomeLoss` 和年末总资产 `us-gaap:Assets`。保留亏损，要求资产为正。沿用[原来的精度](profit-pairs.zh-CN.md)，不用修订或后来年报的比较数。`may` 和 `august` 依次记录赢、输、平、只缺现金流强的一方、只缺另一方、两方都缺。`reasons` 依次记录已知、未找到原报、不在时限内、符合条件的原报不唯一、未标 XBRL、金额冲突、两项都缺、只缺净利润、只缺总资产、总资产不为正。`late` 按同样顺序记录 8 月复查受时间限制的结果。
- 查通知时，两个日期都须落在次年 1 月 1 日至上述 5 月底，含首尾。有些通知在配对之后才出现，不参与初始选股。`known`、`unresolved` 和后者的子集 `absent` 依次计公司年度记录总数、15-12B／15-12G／15-15D 任一种、25／25-NSE 任一种、两组都有、结账日相符的 [NT 10-K](https://www.sec.gov/files/form12b-25.pdf)、其他结账日的 10-K 或过渡年报 10-KT、20-F 或 40-F。后两类的结账日与目标相差不超过 90 天，申报和受理都在各自结账日之后。各项可能重叠，均不计修订。

## 离线复核

使用 Java 21、Maven、Node、Python 3.11 或更新版本、时区数据和 EdgarTools 6.7.0。把 `RANK_JOB` 指向[排名研究输入目录](profit-ranks.zh-CN.md)，`RUN` 和 `BULK` 指向[原索引、报表和有接收记录的压缩包](sec-cash.zh-CN.md)，`CHECK` 指向仓库外未创建的私有目录。均用绝对路径。新下载的归档无法复现原结果。如需中止扫描，创建 `$CHECK/STOP`。输入和审计记录仅留在本地。

[Java](../src/java/src/main/java/filings/us/PairGaps.java) 和 [Python](../src/quant_alternative_data/evaluation/us_pair_gaps.py) 各复核两轮，逐项核对配对身份、原申报编号、盈利比例、缺失原因和通知标记，再对照汇总数量。两套程序共用原归档和样本。

```sh
python -B -m unittest tests.test_us_pair_gaps tests.test_profit_pairs
mvn -B -ntp -f src/java/pom.xml clean verify
node --test --test-isolation=none tests/us-pair-gaps.test.mjs

(
  set -euC
  umask 077
  mkdir "$CHECK"
  mkdir "$CHECK/edgar"
  export EDGAR_NETWORK_MODE=offline EDGAR_LOCAL_DATA_DIR="$CHECK/edgar"
  java -Xmx1600m -jar src/java/target/filing-audit.jar us-pair-gaps \
    "$RANK_JOB/members.csv" "$RUN/screen/index.csv" "$BULK" "$CHECK/STOP" > "$CHECK/private.json"
  python -B -m src.quant_alternative_data us-pair-gaps \
    "$RANK_JOB/members.csv" "$RUN/screen/index.csv" "$RUN/panel.csv" \
    "$BULK" "$CHECK/private.json" "$CHECK/STOP" > "$CHECK/annual.json"
  node --input-type=module - "$CHECK/annual.json" <<'JS'
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {records} from './docs/us-pair-data.mjs';
assert.deepEqual(records,JSON.parse(readFileSync(process.argv[2])));
JS
)
```
