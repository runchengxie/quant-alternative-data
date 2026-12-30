# 日股回测什么时候才能用这份年报？

[English](jp-ledger.md) · [看 6 月 30 日开盘](jp-ledger.html?year=2023#zh) · [切到收盘](jp-ledger.html?year=2023&clock=close#zh) · [跨市场研究](international.zh-CN.md)

2017 至 2025 年，样本里有 18,265 份年报在 3 月 31 日结账。其中 1,279 份在 6 月 30 日申报，没有一份赶在当天开盘前提交。如果模型在当天收盘时就用了全部 1,279 份，至少有 248 份用早了，占 19.4%。公司可能更早公布过业绩。这里仅检查年报的提交时点。

## 多等一天差多少？

从 3 月 31 日起往后数，90 天到 6 月 29 日，三个月到 6 月 30 日。目录按日本当地时间记录提交的分钟。恰好同一分钟提交，无法证明决策前已经拿到年报。提前提交的年报也要另查公布、下载和处理时间。这里没有模拟下单，也没有判断法定披露期限。

| 结账年份 | 3 月底结账 | 截至 6 月 29 日 | 截至 6 月 30 日 | 6 月 30 日当天 | 当天收盘时或更晚 |
|---|---:|---:|---:|---:|---:|
| 2017 | 1,931 | 1,678 | 1,927 | 249 | 24 |
| 2018 | 1,961 | 1,954 | 1,954 | 0 | 周末 |
| 2019 | 1,976 | 1,965 | 1,965 | 0 | 周末 |
| 2020 | 1,987 | 1,757 | 1,856 | 99 | 38 |
| 2021 | 2,017 | 1,749 | 2,014 | 265 | 51 |
| 2022 | 2,055 | 1,795 | 2,046 | 251 | 46 |
| 2023 | 2,091 | 1,801 | 2,084 | 283 | 54 |
| 2024 | 2,111 | 2,094 | 2,094 | 0 | 周末 |
| 2025 | 2,136 | 2,000 | 2,132 | 132 | 35 |
| 合计 | 18,265 | 16,793 | 18,072 | 1,279 | 248 |

开盘取 9 点，收盘按东京市场常规时间。日本交易所集团在 [2023 年公布安排](https://www.jpx.co.jp/english/news/1030/20230920-01.html)，[2024 年 11 月 5 日延长交易时间](https://www.jpx.co.jp/english/corporate/news/news-releases/1030/20241105-01.html)。此前按 15 点收盘，此后按 [15 点半](https://www.jpx.co.jp/english/equities/trading/domestic/01.html)。周末没有开收盘比较。不顺延节假日，也没按交易所成员筛选或检验收益。2016 年 6 月在目录覆盖期以外。

换个结账日，先后次序会变。以 2023 年 1 月 31 日为例，90 天后是 5 月 1 日。往后推三个月，目标月没有 31 日，就取 4 月 30 日。两种算法都算上截止当天。看全部结账日的 30,464 份年报，27,455 份两种算法都能赶上，126 份只赶上 90 天，2,237 份只赶上三个月，646 份都没赶上。

## 怎么数原报和更正？

我们核对了日本时间 2016 年 12 月 29 日至 2026 年 12 月 28 日连续 3,652 天的目录。取回文件的日期是 2026 年 12 月 29 日（UTC）。一天的目录里既可能有当天申报的文件，也可能有对旧记录的更新。可查阅 EDINET 接口说明中的[时间字段](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf#page=50)、[更新记录](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf#page=69)和[申报类型](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf#page=93)。

- 各类记录共 891,912 条，其中 75,510 条是原年报（120 类）。按申报编号去重后有 75,460 份。97 条原年报记录带有申报资料编辑标记。这批存档里没看到原年报撤回或限制公开标记，仍无法证明每份历史年报都能查到。
- 7,100 条更正记录（130 类）有 7,099 个不同编号。按原报编号、同一申报机构和提交先后，7,097 份更正能配到 6,208 份原报。其中 28 条对应关系的证券代码有变化。另有两份更正对应的原报，目录里各有不同的报告期起始日，日期都有值。两份原报都没进合格样本。见[复查结果](jp-reviews.zh-CN.md)。更正文件可能没填结账日，不能只靠财年配对。
- 采集时用了事后取得的 3,812 家公司名录。原报的 EDINET 编号与证券代码都要相符。只取府令代码 `010`、表格代码 `030000`、结账年为 2016 至 2025 年、提交日与目录日一致的记录。还要求 PDF 和结构化文件均可取，且没有编辑、撤回和公开限制标记。筛完有 3,730 家公司的 30,694 份年报。按公司和结账日统计有 30,694 组，按公司和结账年份统计只有 30,625 组。公司可能改过结账日。十年都有记录的公司有 395 家。
- 做时间比较时，先排除同一公司同年有两个结账日的 138 份报告（69 个公司年度），另排除原报编号重复出现的 2 份。只留首尾都算在内有 350 至 380 天、且提交日不早于结账日的报告，还剩 30,464 份。名录和状态标记都带有事后信息，无法还原当年的可投资名单。

这 30,464 份原报中，截至目录末日有 4,614 份查到对应更正。把观察期统一为提交后 365 天，能看满一年的有 29,801 份。其中 3,110 份（10.4%）至少有过一次更正。其余 663 份观察期不够。更正可能只改了文字。在历史预测里直接剔除后来更正过的公司，会提前用到未来信息。

## 下载的 99 套原件读到了什么？

采集程序按目录顺序保存前 99 份合格年报，每套包括 PDF 和结构化压缩包。约定额外检查的那份也在这 99 份之内。99 家公司于 2017 年 1 月 16 日至 3 月 21 日申报，结账日均在 2016 年。每日目录正文共 806,295,196 字节，年报原件共 94,817,088 字节，另有回执和工作文件。30,694 是合格目录记录数。

[Java](../src/java/src/main/java/filings/jp/JapanStatements.java) 直接读取系统生成的 XBRL 文件。[Python](../src/quant_alternative_data/evaluation/jp_statements.py) 借助 [edinet-tools 0.9.1](https://pypi.org/project/edinet-tools/0.9.1/)，分别读取这份文件和申报网页中嵌入的数据。我们核对报告期、主体、币种、合并标记、数据维度和精度。PDF 只核对文件对应关系、大小、文件头与指纹，尚未逐页对照金额。

97 份采用日本会计准则的年报中，79 份用合并口径，18 份要求明确标注单体。核对的是期末总资产、含少数股东损益的当期净利润和经营现金流，币种均为日元。三种读法得到的 291 个金额全部相符。重复披露的同值只算一次，同一口径读到冲突值就停。另有一家用国际准则、一家用美国准则，都没纳入三项比较。三次读数来自同一份申报。早期样本不能代表后续年份的报表格式。

## 离线复算

使用 [Java 21](java-audit.zh-CN.md) 和独立的 Python 3.11 以上环境，安装核过的[读取工具](https://github.com/matthelmer/edinet-tools)。按[输入指纹](../artifacts/studies/japan-ledger.json)校验安装包。研究方案先于完整复算记录。确定开盘、收盘比较时已经见过部分日期统计，包括 2023 年 6 月 30 日的 283 份年报。这项检查属于探索。

`JP` 指向包含 `index`、`reports` 和 `status.json` 的固定私有档案，`DIRECTORY` 指向固定公司名录，`JAR` 指向本版审计程序。`CHECK` 取仓库和档案以外的新目录。路径都用绝对路径，不用软链接。[Python](../src/quant_alternative_data/evaluation/jp_ledger.py) 先核对原始文件、回执和完成状态，再对照 [Java 日期检查](../src/java/src/main/java/filings/jp/JapanWindow.java)。年度统计、30,694 份逐项判断和试读金额中，任何一处不一致都暂停发布。

```sh
set -eC
umask 077
mkdir "$CHECK"
python -B -m src.quant_alternative_data jp-ledger "$JP" "$DIRECTORY" "$CHECK/pilot.csv"
java -Xmx512m -jar "$JAR" jp-window "$DIRECTORY" "$JP/index" > "$CHECK/windows.csv"
java -Xmx512m -jar "$JAR" jp-statements "$CHECK/pilot.csv" "$JP/reports" > "$CHECK/facts.csv"
python -B -m src.quant_alternative_data jp-ledger "$JP" "$DIRECTORY" "$CHECK/review.json" \
  --windows "$CHECK/windows.csv" --statements "$CHECK/facts.csv" --counts > "$CHECK/counts.mjs"
cmp "$CHECK/counts.mjs" docs/jp-evidence.mjs
```

CSV、逐份清单和原件留在私有档案。没有档案时可运行 `python -B -m unittest tests.test_jp_ledger tests.test_jp_statements`、`mvn -B -ntp -f src/java/pom.xml -Dtest=JapanWindowTest,JapanStatementsTest test` 和 `node tests/jp-ledger.test.mjs`。

数据来自[日本金融厅 EDINET](https://disclosure2.edinet-fsa.go.jp/)，由 Filing Atlas 独立整理和计算。参见 2026 年 12 月 11 日更新的[网站使用条款](https://disclosure2dl.edinet-fsa.go.jp/guide/static/submit/WZEK0030.html)。
