# 年报里的上年收入变了吗？

[English](revenue-periods.md) · [切换四种读表范围](reading.html?compare=000789&pages=annual#zh) · [看万年青的例子](reading.html?compare=000789#zh)

能读全的 885 对年报中，有 37 对的 2024 年营业收入前后不同，占 4.18%。我们比较了 2024 年报里的本年数和 2025 年报里的上年数。如果回测时把后一个数字填回前一年，入选公司可能跟着变。我们还没检验收益，也不能据此认定原报有错。

这批 A 股年报涉及 950 个证券代码。[一家公司有多个版本](business-mix.zh-CN.md)，单列。余下 949 对里，64 对还没读全。即使已有读数全部正确，差异比例仍可能低至 37/949（3.90%），也可能高达 101/949（10.64%）。前者假设这 64 对金额全相同，后者假设全不同。这个范围只适用于这批文件。

## 同一批文件，换种读法差多少？

每一行都保留上一行的样本。表里分子是金额不同的对数，分母是留下的对数。最后两列继续核对币种、发行人、上市状态和各次披露日的金额。

| 读表范围 | 两份都能读全 | 通过披露日核对 | 两份都有下载回执 |
|---|---:|---:|---:|
| [第一遍](revenue-pairs.zh-CN.md) | 31 / 779 | 12 / 263 | 11 / 251 |
| [接上相邻页](revenue-continuations.zh-CN.md) | 36 / 863 | 14 / 286 | 13 / 273 |
| [补读两列明写年份的表](reading.html?compare=000789&pages=explicit#zh) | 36 / 873 | 14 / 288 | 13 / 275 |
| [再接受「本期、上期」](reading.html?compare=000789&pages=annual#zh) | 37 / 885 | 15 / 297 | 14 / 284 |

核对每份年报的本年数时，如果[排除后来才更新的记录](reading.html?compare=000789&pages=annual&record=dated#zh)，每一行最后两列都会多留下 2 对，金额都不同。最后一行就变成 17 / 299 和 16 / 286。PDF 里的读数始终一样。核对上年数时，仍要找到次年披露当天的比较记录。下载回执只说明我们何时拿到这份文件。

## 新读全的 22 对，原来卡在哪里？

第二遍之后还有 86 对没读全。下表按 Java 第一次检查时遇到的问题分组，每一行都保留失败的记录。

| 第一遍遇到的问题 | 两份都没读出 | 只读出一份 | 两份读全 |
|---|---:|---:|---:|
| 两份都没找到合格的营业收入行 | 16 | 1 | 2 |
| 两份都没确认年份标签 | 1 | 0 | 12 |
| 至少一份跨页 | 0 | 2 | 8 |
| 其他组合 | 24 | 20 | 0 |
| 合计 86 对 | 41 | 23 | 22 |

这 172 份年报里，前两遍已读出 29 份。新程序复现了 28 份，漏掉 1 份。我们沿用原有 29 份读数。余下 143 份新读出 38 份。其中 6 份明写两个年份，6 份在相邻两页重复了同一组年份，补齐 10 对。另有 26 份在同页写明完整年度，两列标着「本期、上期」或同类字样。把「上期」理解为上一财年后，又读全 12 对。新增的 1 对差异就在这里。只读出一份的公司不参加金额比较。

[Java](../src/java/src/main/java/filings/cn/RevenuePeriods.java) 从合并利润表标题往下找，[Python](../src/quant_alternative_data/evaluation/period_columns.py) 从两个金额往回查。必须找到单列的营业收入，不能拿营业总收入代填。只有表头明确标了附注列，才接受金额前的短编号。遇到单位冲突、年份不清、表头注明调整或只列母公司金额就停下。两套程序都读 Poppler 留存的版面，Python 还会读 PDFBox 提取的对应页。66 份候选的表头类型、单位、币种依据、两列金额和印刷精度全部相符。其中 36 份能复用此前提取的页，另取了 30 份。

开发时已经看过这批报表的版式。10 家盲审公司均已排除。两套程序也可能一起误解报表，仍需独立复核公司主体、合并范围、会计政策变动和各版本的可用时间。找不到营业收入时保留缺失。

## 离线复算 2026 年 12 月 29 日（UTC）的结果

先完成[跨页核对](revenue-continuations.zh-CN.md)，沿用其中的路径和运行环境。把 `RESULTS` 指向上次完成的 `OUT`，把 `EXTENSION` 设为仓库外尚未创建的绝对路径。使用当前版 Java 21 审计程序。[校验值](../artifacts/studies/revenue-periods.json)固定了方案、表头规则、上次结果、输入清单、本轮 Java 输出和 PDFBox 回执。样本一旦改变，[Python](../src/quant_alternative_data/evaluation/revenue_periods.py) 会停止。逐份结果只在私有档案中保留。

```sh
set -eC
umask 077
mkdir "$EXTENSION"
python -B -m src.quant_alternative_data revenue-periods manifest \
  "$JOB" "$PREVIOUS" "$RESULTS" "$EXTENSION/saved.csv"
java -Xmx620m -jar "$JAR" cn-statements "$EXTENSION/saved.csv" "$SAVED" \
  --revenue-periods > "$EXTENSION/columns.csv"
python -B -m src.quant_alternative_data revenue-periods pages \
  "$JOB" "$PREVIOUS" "$RESULTS" "$EXTENSION/columns.csv" \
  "$ARCHIVE" "$RUNTIME" "$PDFBOX" "$EXTENSION/box"
python -B -m src.quant_alternative_data revenue-periods review \
  "$JOB" "$PREVIOUS" "$RESULTS" "$EXTENSION/columns.csv" \
  "$EXTRA" "$SAVED" "$BOX" "$EXTENSION/box" "$EXTENSION/review" \
  > "$EXTENSION/periods.mjs"
cmp "$EXTENSION/periods.mjs" docs/revenue-periods.mjs
```

要在两份文件之间暂停，在新建的 `box` 目录里放入 `STOP`，再按[上次的续跑办法](revenue-continuations.zh-CN.md)恢复 `pages` 命令。没有档案时可运行 `python -B -m unittest tests.test_revenue_periods`、`mvn -B -ntp -f src/java/pom.xml -Dtest=RevenuePeriodsTest test` 和 `node tests/revenue-sensitivity.test.mjs`。
