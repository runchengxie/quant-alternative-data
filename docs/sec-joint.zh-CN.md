# 同样的 422 家公司，现金流预测怎么变了？

[English](sec-joint.md) · [切换筛法](cash-forecast.html?market=US&sample=additional&test=extra&joint=dated&year=2024#zh) · [原来的样本](sec-cash.zh-CN.md)

两种筛法拿来评分的 422 家公司完全相同。保留公司首次联合申报之前的年报后，模型训练多用了 11 条记录。2024 财年，把存货、应收和应付三项拆开预测，比只用三项合计多错了 0.1495 个百分点。剔除这些公司的所有年份时，明细多错了 0.1515 个百分点。

我会继续用合计作对照。按日期剔除，六年里明细只赢了两年，平均少错 0.0026 个百分点。去掉 2019 年，合计就反超了。这里预测的是次年经营现金流占资产的比例。先给公司排名，再减去行业平均排名。没有用股票收益打分。

## 六年预测，四种筛法

[原研究](sec-cash.zh-CN.md)查了 2016 至 2025 财年的 10-K。按原来的目录查到一家公司曾与别家共用申报编号，就把这家公司的所有年份都剔除。把搜索范围扩大到完整申报档案后，另找到了四家公司。四家都没配齐模型需要的数据。两种整段剔除的办法，最终拿来评分的公司和预测误差都一样。

| 怎么处理共用过编号的公司 | 评分记录 | 明细比起点少错 | 明细比合计少错 | 每次去掉一年，明细比合计少错 |
| --- | ---: | ---: | ---: | ---: |
| [全部保留](cash-forecast.html?market=US&sample=additional&exclude=0&test=extra#zh) | 2,613 | +0.0888 | +0.0014 | −0.0460 至 +0.0319 |
| [按原目录整段剔除 144 家](cash-forecast.html?market=US&sample=additional&test=extra#zh) | 2,577 | +0.0948 | +0.0005 | −0.0460 至 +0.0309 |
| [查全库，整段剔除 148 家](cash-forecast.html?market=US&sample=additional&joint=ever&test=extra#zh) | 2,577 | +0.0948 | +0.0005 | −0.0460 至 +0.0309 |
| [查全库，从首次联合申报起剔除](cash-forecast.html?market=US&sample=additional&joint=dated&test=extra#zh) | 2,579 | +0.0971 | +0.0026 | −0.0423 至 +0.0331 |

表中误差用百分点表示，正数表示明细模型的平均绝对误差更小。各年权重相同。每次去掉一年只重算平均值，模型不动。最后一栏用来看结果是否依赖个别年份，不能当成置信区间。各次检验也有重复的公司。

[按日期剔除](cash-forecast.html?market=US&sample=additional&joint=dated&year=2019&test=extra#zh)时，申报日和按纽约时间计算的受理日都要看。如果联合申报的两个日期都不晚于次年 5 月 31 日，就从这次筛选起剔除该公司。这里的首次联合申报仅指观察期里第一次查到。当年的预测和次年的结果分开处理。公司当年符合预测条件、次年才遇到联合申报时，保留原预测，拿掉次年结果。2020 财年有一例。每个行业先要求至少五家公司能做预测，再要求至少五家有结果。每年重排名，只用早两年及以前的样本重新拟合。

| 财年 | 训练记录，整段剔除 → 按日期剔除 | 评分记录，整段剔除 → 按日期剔除 | 按日期剔除时，明细比合计少错的百分点 |
| --- | ---: | ---: | ---: |
| 2019 | 489 → 497 | 408 → 410 | +0.2272 |
| 2020 | 878 → 887 | 409 → 409 | −0.0782 |
| 2021 | 1,286 → 1,297 | 465 → 465 | −0.0419 |
| 2022 | 1,695 → 1,706 | 441 → 441 | −0.0176 |
| 2023 | 2,160 → 2,171 | 432 → 432 | +0.0758 |
| 2024 | 2,601 → 2,612 | 422 → 422 | −0.1495 |

多出来的两条评分记录都在 2019 财年。两家公司用到的当年和次年财报都早于首次联合申报。训练名单还多了 2016 财年七条，2017 和 2018 财年各一条，加上 2019 年这两条，合计十一条。2016 年的七条里，四条来自之前被剔除的公司，另三条因行业组重新凑齐五家而入选。同一条年报记录可以参加往后好几年的训练。2020 财年多做了两个预测，能核对结果的数量没变。

## 原来少的 36 条去了哪里？

整段剔除时，30 条来自被剔除的公司。其中 24 条的两份年报都与其他公司共用编号，只在当年或只在次年共用的各一条。还有四条，两份年报都没共用编号。其中两条早于首次联合申报。余下六条在预测时就凑不齐五家同行，2019、2020、2024 财年各两条。每条只算第一个没通过的条件。

一个编号代表一次申报，可以同时涉及几家公司。[SEC 的 XBRL 指南（2026 年 11 月，第 130 页）](https://www.sec.gov/files/edgar/filer-information/specifications/xbrl-guide-2026-11-20.pdf#page=130)解释了怎样在同一份申报里标明其他法人。[CompanyFacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)收录的是适用于整个申报主体的标准项目。我们没把一家公司名下的金额填给另一家，也没用申报编号推断控制关系。

* [核对年末资产](market-queue.zh-CN.md)时，各种结账日都算。九个原始申报编号能同时给不止一家公司匹配到美元计价的正资产金额，九个都涉及相同的两家公司。如果只要求有一家公司匹配到资产，再去完整目录查，就有 1,044 个编号被多家公司使用。
* 现金流预测从 5,431 家 12 月底结账的候选公司出发，涉及 30,079 个原始编号。上面的九个都不在其中。只在候选公司里查，364 个编号被多家使用，涉及 130 家候选公司。原研究扩大到当时核过的其他公司目录，涉及 144 家候选公司。查完整申报档案后，有 560 个共用编号，涉及 148 家候选公司。
* 档案里有 998,668 份公司目录、5,588 个历史分页和一个 16 字节的占位文件。这里数的是目录文件，一份可以列出很多份年报。目录列出的分页都在。此外还有 101 个没列进公司目录的分页，仅一条记录命中这次查的编号。公司编号、申报编号、表格类型、期末日、申报日和受理时间都和已收录的记录一致，不重复计数。如果在这类分页里找到无法核对的申报，或联合申报的日期等信息冲突，两种新筛法都会整段剔除相关候选公司。这批没有留下这样的疑点。

## 核对记录与限制

我们先看过原来的两组总数，2026 年 12 月 30 日按 UTC 记录[方案指纹](../artifacts/studies/sec-joint.json)。第一次全库扫描因为有未列进目录的分页而停下。我们已经拆过原来的 36 条差额，当时还没看这些分页与已收录内容的重合情况，也没看新预测结果，随后补记了处理规则。两份方案都没有独立时间戳。[原研究](sec-cash.zh-CN.md)记录了 12 月的两份快照、行业代码、排除条件、金额复核和算法。现在的目录可能包含后来才有的变动。按日期筛选能避免用后来的联合申报直接删掉早年的公司，仍然无法确认当时已经收到文件、各公司相互独立、当年上市状态或投资敞口是否重复。

沿用[美股复算](sec-cash.zh-CN.md)和[资产核对](market-queue.zh-CN.md)的私有输入。用绝对路径，`CHECK` 另选新目录。核对结果和成员指纹留在仓库外。在该目录放入 STOP 文件可以中断扫描。第二次运行也要用同一份本地档案。

```sh
set -eC
umask 077
mkdir "$CHECK"
mvn -B -ntp -f src/java/pom.xml clean verify
java -Xmx1400m -jar src/java/target/filing-audit.jar us-joint "$BULK" "$RUN/screen/index.csv" "$ASSETS/coverage.csv" "$RUN/model/accounts.csv" "$CHECK/STOP" > "$CHECK/audit.json"
python -B -m src.quant_alternative_data us-joint "$BULK" "$RUN/screen/index.csv" "$ASSETS/coverage.csv" "$RUN/panel.csv" "$RUN/model/accounts.csv" "$CHECK/audit.json" > "$CHECK/chart.mjs"
cmp "$CHECK/chart.mjs" docs/sec-joint-data.mjs
```

[Java](../src/java/src/main/java/filings/us/SubmissionLinks.java) 和 [Python](../src/quant_alternative_data/evaluation/sec_links.py) 分别读压缩包。[预测复算](../src/java/src/main/java/filings/cash/JointReports.java)与[样本比较](../src/quant_alternative_data/evaluation/sec_joint.py)核对命中的申报记录、首次联合日期、每年每种筛法四个阶段的成员、训练条数和全部预测误差。误差允许相差 10⁻¹⁰。两边共用同一份 SEC 档案。没有私有数据时，运行 `python -B -m unittest tests.test_sec_links tests.test_sec_joint`、`mvn -B -ntp -f src/java/pom.xml -Dtest=SubmissionLinksTest,JointReportsTest test` 和 `node tests/sec-joint.test.mjs`。见[复用记录](reuse.zh-CN.md)。
