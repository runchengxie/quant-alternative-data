# 美股换一批公司，能看出明细比合计准吗？

[English](sec-cash.md) · [切换模型](cash-forecast.html?market=US&sample=additional&test=extra#zh) · [逐年误差和计算方法](cash-forecast.zh-CN.md)

另选的美股公司里，720 家能核对次年结果。加入存货、应收和应付三项明细，预测误差比只看利润和经营现金流低 0.0948 个百分点。光用三项合计就能得到几乎全部改善。两种做法平均相差 0.0005 个百分点，每年谁更准也会变。先按次年经营现金流占总资产的比例排名，再扣除行业平均排名。这里检验预测排名的误差，没用股价回报评分。

这 720 家公司在六年里合计出现 2,577 次。193 家六年都能核对，130 家只出现过一次。上一批美股样本只能核对 113 条公司年度记录。两批公司分开训练，分开评分。

## 怎样选公司

2026 年 12 月 29 日 UTC，先写[复算方案并记录文件指纹](../artifacts/studies/sec-cash-fingerprints.json)，再计算这批误差。记录没有独立时间戳。我们看过前一批公司的结果，也看过 [SEC 批量数据](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)里资产项目的覆盖情况。两份档案都标注为 12 月 26 日，12 月 28 日 UTC 收到。行业代码和申报档案都是事后取得的，选公司时可能用到后来才知道的信息。两次研究的年份也有重叠。

从 21,115 份公司结构化数据出发，1 家缺申报目录，42 家的历史目录待查。这 42 家里包含原样本的 6 家，再排除原样本其余 185 家。接下来，12,532 家找不到以 12 月 31 日结账的原始 10-K，185 家行业代码不可用，2,739 家的行业代码前两位为 60 至 69。这些公司也都排除。

复查这 42 家公司的历史目录，筛选范围内有 50 个分页与目录对不上。44 页只有申报日超出目录标明的范围，1 页只有记录条数不符，另 5 页两种情况都有。日期超出范围的记录中有 4 份 10-K 和 1 份修订。仅凭分页与目录不一致，不能推断公司申报有误。

剩下 5,431 家候选公司。其中 130 家与其他候选公司共用过原始申报编号。扩大到本次扫描能核对的全部申报目录，又找到 14 家。每年都剔除这 144 家，留下 5,287 家。只查申报编号还不能认清所有关联关系。[把这 144 家放回去](cash-forecast.html?market=US&sample=additional&exclude=0&test=extra#zh)，重新排名并训练，能评分的有 734 家，合计 2,613 条记录。

[查完整目录](sec-joint.zh-CN.md)又找到四家共用过编号的候选公司。剔除这四家，评分结果没变。[按首次联合申报日期筛选](cash-forecast.html?market=US&sample=additional&joint=dated&test=extra#zh)后，训练样本变了，评分也多了两条记录。

## 5,287 家怎样变成了 422 家？

中间一列统计九个基准财年的公司年度记录，包含训练用的年份。右边一列从 [2024 年报](cash-forecast.html?market=US&sample=additional&year=2024#zh)跟到 2025 财年的经营结果。

|筛选条件|2016 至 2024 财年|2024 财年|
|---|---:|---:|
|候选公司与财年的所有组合|47,583|5,287|
|按时提交唯一且有结构化数据的原始 10-K|25,461|2,645|
|有利润和经营现金流，总资产为正|20,858|2,422|
|还具备三项指定明细|4,543|529|
|同行业至少五家|3,947|467|
|能查到次年现金流和资产|3,510|429|
|次年仍有至少五家同行可比|3,455|422|
|最终用于检验预测|2,577|422|

单看 2024 年，2,645 家里有 563 家分别披露了这三个标签。其中 34 家至少缺少一项起点所需的数据。几项合在一起披露的金额没有拿来填空。缺标签的公司，也可能在别处写了这笔钱。

回到包含共用编号的 5,431 家公司。算上用来核对结果的 2025 年，共有 54,310 个公司与财年的组合。其中 29,211 个有按时提交的唯一原始申报，且带有结构化数据（XBRL）。另外 23,659 个缺申报，927 个超出日期范围，461 个缺 XBRL，52 个有多份合格原报。另有 3,244 份按时提交的修订，只计数，不取金额。缺 XBRL 的唯一申报保留编号和日期，金额留空。

申报日和按纽约时间计算的受理日都要在结账日后、次年 5 月 31 日或以前。美元金额逐项核对原始申报编号、申报日、财年和年度标记。流量取整个自然年，资产取 12 月 31 日。一个项目只接受一个不同的金额。正负号、排名和训练沿用[上一次的规则](cash-forecast.zh-CN.md)。首次检验用 2019 年，训练数据来自 2016 年的 179 条记录和 2017 年的 310 条记录。2018 年的次年结果要看 2019 年的报表，所以不拿来训练。其余年份也都隔开一年。

## 离线复算

Java 直接读取压缩包。EdgarTools 6.7.0 用同一份申报目录独立核对六个字段。325,860 个位置全部一致，其中 123,644 个有金额。两套算法共用申报目录，不能据此排除源档案漏收。Java、Python 以及单独用 pandas 和 NumPy 写的复算程序核对了样本数和训练年份。排名误差的绝对差容许值为 `1e-10`。

使用 Java 21、Maven、带时区数据的 Python 3.11 以上版本、EdgarTools 6.7.0、pandas 3.1.2 和 NumPy 2.4.6。两项 Python 检查可分别使用独立环境。`BULK` 指向保存两份压缩包和原回执的目录，`PILOT` 指向已核准的 191 行公司编号文件，`RUN` 为项目数据根目录下、Git 以外的新目录。重新下载的文件不能还原当时的快照。核对另一批档案时去掉 `--pages`，在私有目录检查 JSON。网页只放[核对过的年度汇总](cash-replay.mjs)。

~~~sh
set -eu
umask 077
mvn -B -ntp -f src/java/pom.xml clean verify
jar=src/java/target/filing-audit.jar
python -B -m unittest tests.test_sec_cash tests.test_cash_forecast tests.test_cash_inputs
mkdir "$RUN"
mkdir "$RUN/edgar"
export EDGAR_NETWORK_MODE=offline EDGAR_LOCAL_DATA_DIR="$RUN/edgar"
python -B -m src.quant_alternative_data sec-cash index "$BULK" "$PILOT" "$RUN/screen"
java -jar "$jar" us-sec "$RUN/screen/index.csv" "$BULK" --bulk-cash > "$RUN/panel.csv"
python -B -m src.quant_alternative_data sec-cash prepare "$RUN/screen" "$RUN/panel.csv" "$RUN/model"
python -B -m src.quant_alternative_data sec-cash verify "$BULK" "$RUN/screen" "$RUN/panel.csv" > "$RUN/agreement.json"
input="$RUN/model/accounts.csv"
java -jar "$jar" cash-forecast "$input" --us-only > "$RUN/java.csv"
python -B tests/check_cash_forecast.py "$input" > "$RUN/check.csv"
python -B tests/check_cash_forecast.py "$input" --issuers
python -B -m src.quant_alternative_data sec-cash compare "$RUN/model" "$RUN/java.csv" "$RUN/check.csv" "$RUN/agreement.json" --pages > "$RUN/cash-replay.mjs"
cmp "$RUN/cash-replay.mjs" docs/cash-replay.mjs
node --test tests/cash-forecast.test.mjs
~~~

## 检查交互页面

将页面宽度设为 320 像素，打开[美股比较](cash-forecast.html?market=US&sample=additional&test=extra#zh)。用 Tab 键选中另一种比较方式，按回车切换，再用空格键切回。在两处样本选择区也试一次。页面重画后，焦点应留在刚选中的按钮上。均值相差 +0.0005 个百分点。把滑块拖到 2024 年，应显示 −0.1515 个百分点，共 422 家。在下拉菜单里选「全部保留」再刷新，年份和选项应保留，解读应显示共 2,613 条检验记录。
