# 拆开现金流，预测会更准吗？

[English](cash-forecast.md) · [看沪深 A 股](cash-forecast.html?market=CN#zh) · [看美股 2022 年的例外](cash-forecast.html?market=US&year=2022#zh) · [回到原报](cash-accounts.zh-CN.md)

沪深 A 股有六年能做检验。只用当年的利润和经营现金流预测次年排名，平均差了 18.190 个百分点。加上存货、应收和应付三项调整的合计，误差降到 17.804 个百分点。三项分开用，误差是 17.963 个百分点。六年里，每年都是合计更准。改善幅度很小，也不能据此推断股价会涨。

美股只有三年共 113 条公司年度记录。三项分开加进去，有两年预测更准，平均误差却增加了 0.064 个百分点。只要去掉 2022 年，结果就变成误差减少 0.209 个百分点。美股结果很受这一年影响。

## 差一个百分点是什么意思？

先用次年经营现金流净额除以次年末总资产，再在当年同一市场内排名。把名次除以样本数，再减去行业平均值。假如一家公司的预测值和实际值相差 0.10，就记作差了 10 个百分点。每年的三种预测都用同一批公司，先算当年误差绝对值的平均数，再让各年占同样的权重。一家公司可以出现多年。

起点用当年经营现金流净额和合并净利润。第二种加一项，把三笔调整按报表上的正负号加起来。第三种把三笔调整分别加进去。所有金额都除以当年末总资产。合计法先加后排名，分项法逐项排名。两边的排名方法和要估计的系数个数都不同，这次无法分辨哪一项造成了差异。

### 沪深 A 股

|财年|检验记录|训练记录|起点误差|合计误差|分项误差|起点减分项|合计减分项|
|---|---:|---:|---:|---:|---:|---:|---:|
|2019|2827|3896|18.534|18.170|18.306|0.227|-0.136|
|2020|2993|6443|18.926|18.658|18.772|0.154|-0.114|
|2021|3599|9270|17.973|17.578|17.756|0.217|-0.178|
|2022|3954|12263|18.363|17.859|18.100|0.263|-0.240|
|2023|4259|15862|17.610|17.267|17.416|0.194|-0.149|
|2024|4495|19816|17.736|17.292|17.426|0.310|-0.134|
|各年等权|共 22,127| |18.190|17.804|17.963|+0.228|−0.159|

### 美股原始申报

|财年|检验记录|训练记录|起点误差|合计误差|分项误差|起点减分项|合计减分项|
|---|---:|---:|---:|---:|---:|---:|---:|
|2022|37|63|12.844|12.757|13.453|-0.609|-0.696|
|2023|38|101|16.264|15.904|16.020|0.244|-0.116|
|2024|38|138|13.877|13.813|13.704|0.173|0.108|
|各年等权|共 113| |14.329|14.158|14.392|−0.064|−0.235|

末两列表示分项法少错了多少个百分点，先算差再四舍五入。事先约定的主要比较是分项对起点，其次是分项对合计。还可以从表里算出，合计法在两地九次比较中都比起点准。这是看完这组结果后的观察。如果据此选模型，得换一批没看过的年份验证。

## 去掉一年会怎样？

每次从平均数中去掉一个检验年，保留原预测结果和当时用的训练记录。沪深 A 股的主要比较落在 +0.211 至 +0.242 个百分点之间，次要比较为 −0.167 至 −0.142。美股分别为 −0.218 至 +0.209 和 −0.406 至 −0.004。这个范围只表示结果对单个年份有多敏感，不能当作置信区间。可以[逐年核对](cash-forecast.html?market=US&test=extra#zh)。

## 哪些公司进了样本？

我们在 2026 年 12 月 28 日 UTC 算出这组结果之前写下比较方法。此前已经看过盈利、股价和研发研究，也读过个别年报。问题来自 [Barth、Cram 和 Nelson（2001）](https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows)。这里预测的排名、选的三项和检验方法都与论文有别。[文件指纹](../artifacts/studies/cash-fingerprints.json)可以核对内部记录，记录没有第三方时间戳。

只用 2016 至 2024 年 12 月 31 日结账的当年报告，次年结果最晚到 2025 财年。排除 CN1 盲审公司。2026 至 2030 财年仍然留作后续检验。下表前七行也包括只参与筛选或训练的年份。

|逐步筛选，单位为公司年度记录|沪深 A 股|美股|
|---|---:|---:|
|原候选|29,546|1,674|
|报表日期符合要求|29,494|1,556|
|利润、资产和经营现金流可用|29,481|1,181|
|另有完整三项调整|29,136|318|
|同行业至少五家公司|29,084|292|
|有次年经营现金流，次年末资产为正|28,649|280|
|同行业至少五家有可比结果|28,570|280|
|仅保留能检验的年份|22,127|113|

- 沪深 A 股沿用[现金流与盈利研究](decade.zh-CN.md)的公司名单和行业。原名单已要求收入为正、其他控制变量可用，且有 6 月的入场价格。年结后至次年 5 月 31 日，两种公告日期都得合格，每种合并报表只能有一份符合条件。当年三张表的实际披露日期要一致，有 52 条记录不一致。另有 13 条记录的直接法和间接法经营现金流按分核对后仍有差异。数据库快照取自后来的日期，这些检查无法证明最早发布的数值。次年只要求经营现金流和资产的实际披露日期一致，不要求有次年利润、再次入选或披露三项调整。
- 美股沿用[已核对的 186 家公司](us-vintages.zh-CN.md)和原研究的两位行业代码（SIC）。这份名单受 2020 年覆盖范围和后来分类的影响。五家申报历史没核清的公司已排除。三家公司与样本内其他公司共用过申报编号，全部剔除后，各年的配对数和误差都没变。这次只检查了样本内共用编号的情形。我们后来才拿到 SEC 文件，无法由此证明当时已能取得数据。
- 日股和港股的[公司年报](cash.html#zh)可用来核对范围和时间。几家公司还不足以组成可比的历史样本。

## 怎样核对正负号？

沪深 A 股用现金流量表补充资料里的正负号。字段 `decr_oper_payable` 虽然名字容易误导，实际对应经营性应收项目的减少。另两项是 `decr_inventories` 和 `incr_oper_payable`。我们对照了[天健集团六年原报](cash-accounts.zh-CN.md)。[锦和商管 2023 年年报第 166 页](https://static.cninfo.com.cn/finalpage/2024-03-30/1219465099.PDF#page=166)的应收调整为 −84,336,646.703 元，存货一栏为空，故这一年不能用于模型。原报的小数点后三位全部保留。中间文件的金额以当地货币千分之一为整数单位。

[SEC Companyfacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) 中的 `IncreaseDecreaseInInventories` 和 `IncreaseDecreaseInAccountsReceivable` 取反号，`IncreaseDecreaseInAccountsPayable` 保留原号。[Dover 的 2024 年 10-K](https://www.sec.gov/Archives/edgar/data/29905/000002990525000006/dov-20241231.htm)按千美元列示，三项依次为 +4,418、−43,894 和 +9,076，合计 −30,400。只取美元、美国会计准则下完整自然年度的数据。逐项核对申报日、编号、财年、全年标记 FY 和表格 10-K。申报日和按纽约时间计算的受理日都必须落在年结后五个月内。同值重复可用，冲突、缺项和范围较宽的项目均留空。

[美股 2024 年](cash-forecast.html?market=US&year=2024#zh)有 166 家按时披露，其中 44 家有这三个精确标签。两家缺所需的利润项目，一家缺所需的经营现金流项目，剩 41 家。再去掉没有次年结果的三家，还能比较 38 家。缺标签的公司也可能在报表里交代了这笔钱。例如[德州仪器](cash.html?company=txn&year=2024#zh)把应付和应计费用列在一起，这一行不能直接代入。

## 排名与训练

当年输入齐全后，每个行业至少要有五家公司。预测变量在入选的全部公司中排名，并列取平均名次，再减去行业平均值。后来缺失次年结果，不能影响当初的排名。次年结果另算，只在仍有至少五家结果可比的行业中按市场和年份排名，减去这批公司的行业平均值。

有至少 30 条配对记录的年份才能训练或计分。预测时只用当年往前推两年及更早的合格年份，至少要有两个这样的年份。三个模型用同一批记录，不设截距。岭回归在残差平方和上加惩罚项，系数为 `0.001 × 训练记录数`。美股 2016、2017 和 2019 年分别只有 19、19 和 28 条记录，所以[预测 2022 财年](cash-forecast.html?market=US&year=2022#zh)时只能用 2018 和 2020 年训练。网页列出了每次实际能用的年份。

## 离线复算

[网页数据](cash-results.mjs)只含经营结果汇总。复算需要获准使用的同一批[输入文件](../artifacts/studies/cash-fingerprints.json)。`CONTRACT` 指向沪深 A 股清单，`DECADE` 指向逐年原始名单目录，`SEC` 指向已核验的索引、面板和比对记录目录，`FACTS` 指向留有接收记录的 Companyfacts 目录。`RUN` 用项目数据根目录下一个尚未建立的独立目录，放在 Git 之外。需要 Java 21、Maven、Python 3.11 或以上版本、时区数据和 DuckDB。SEC 复核用了 EdgarTools 6.7.0，独立计算用了 pandas 2.3.3 和 NumPy 2.4.6，可以分环境运行。

~~~sh
mvn -B -ntp -f src/java/pom.xml clean verify
jar=src/java/target/filing-audit.jar
python -B -m unittest tests.test_cash_inputs tests.test_cash_forecast tests.test_us_study
node --test tests/cash-forecast.test.mjs

umask 077
mkdir "$RUN"
export EDGAR_NETWORK_MODE=offline EDGAR_LOCAL_DATA_DIR="$RUN/edgar"
mkdir "$EDGAR_LOCAL_DATA_DIR"
java -jar "$jar" us-sec "$SEC/index.csv" "$FACTS" > "$RUN/base.csv"
cmp "$RUN/base.csv" "$SEC/panel.csv"
java -jar "$jar" us-sec "$SEC/index.csv" "$FACTS" --cash > "$RUN/tags.csv"
python -B -m src.quant_alternative_data cash-forecast sec-check \
  "$SEC/index.csv" "$FACTS" "$RUN/tags.csv" > "$RUN/receipt.json"
python -B -m src.quant_alternative_data cash-forecast prepare \
  "$CONTRACT" "$DECADE" "$SEC" "$RUN/tags.csv" "$RUN/receipt.json" "$RUN/private"
INPUT="$RUN/private/accounts.csv"
python -B -m tests.check_cash_sources "$CONTRACT" "$DECADE" "$INPUT" artifacts/studies/cash-fingerprints.json
java -jar "$jar" cash-forecast "$INPUT" > "$RUN/audit.csv"
python -B tests/check_cash_forecast.py "$INPUT" > "$RUN/reference.csv"
python -B -m src.quant_alternative_data cash-forecast compare \
  "$INPUT" "$RUN/audit.csv" "$RUN/reference.csv" --private "$RUN/stress" > "$RUN/cash-results.mjs"
cmp "$RUN/cash-results.mjs" docs/cash-results.mjs
python -B tests/check_cash_forecast.py "$INPUT" --stress "$RUN/stress/price-check.json" | cmp - "$RUN/reference.csv"
~~~

[Java](../src/java/src/main/java/filings/cash/CashForecast.java) 用 QR 分解，[Python](../src/quant_alternative_data/evaluation/cash_forecast.py) 解正规方程。[独立复算](../tests/check_cash_forecast.py)用奇异值分解。计数和缺失位置要完全相同，误差率之差不超过 `1e-10`。[独立的沪深报表核对](../tests/check_cash_sources.py)覆盖 29,546 条候选记录的 14 个字段。EdgarTools 在剔除公司前核对 191 家公司十一年共 6,303 格数据，其中 3,374 格有值。

可选的私有文件仅检查从起点改为分项法时，预测变化与价格的关系。按当时预测的变化分组，取两端各五分之一，假设往返共收四次费用、每次 25 个基点，另测缺失退出价的影响。这里没有模拟实际成交和组合收益。[后续本地核对](cash-prices.zh-CN.md)另查合计法，并检查控制当期公司特征后有何不同。
