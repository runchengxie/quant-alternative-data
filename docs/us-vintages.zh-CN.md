# 哪些美股年报能拿来做跨年比较？

[English](us-vintages.md) · [拖动选年](vintages.html#zh) · [港美股对照](international.zh-CN.md) · [用 Java 练习](java-audit.zh-CN.md)

旧报表在数据库里可能已经更新。以 2020 财年为例，固定同样的 185 家公司，使用 2026 年 7 月的 SimFin 最新快照，160 家能配齐当年现金指标和次年盈利。只看首次发布日期，剩 159 家。再要求每张报表的修订日期不晚于各自次年 5 月 31 日，就一家也不剩了。按原始 10-K 申报编号回查 SEC 的数据，可以配到 114 家。修订日晚，无法证明金额一定变过。

## 样本在哪一步减少了？

看[范围更大的 SimFin 样本](international.zh-CN.md)。2020 财年有 2,640 家营收为正，首次发布日期合格的有 2,620 家。加上修订日限制，剩 89 家。其中 86 家有行业和净利润，29 家有正的年末总资产，这 29 家都有经营现金流。但按同样规则核对次年的利润表，29 家都无法配对。这批符合条件的利润表只到 2024 财年，图中的横杠表示没有 2025 财年的结果可供对照。

我们在看报表金额前选定了 191 家美国公司。5 家的历史目录有疑点，暂时排除。剩下的 186 家里，1 家在 SimFin 对应多个编号。两种来源对比时，固定其余 185 家和相同的两位 SIC 行业代码。单看 SEC 时，保留 186 家。2020 财年其中 126 家有完整现金指标，115 家能配到次年盈利且通过行业分组，比两边对照时多一家。

## 如何确定公司和版本？

- 核对本地 1,574 个申报目录的回执和指纹。要求公司有且只有一份合格的 2020 年 12 月 31 日结账的 XBRL 10-K，申报不晚于 2021 年 5 月 31 日。排除 SIC 前两位为 60 到 69 的公司和代码异常的公司。选样本最多的五组（28、73、49、38、35），把 `sec-v1-fy2020-` 和十位 CIK 企业编号拼接，按 SHA-256 排序，每组最多取 40 家。
- 2015 至 2025 财年逐年检查。原版 10-K 在窗口内须唯一，申报日和按纽约时间换算的接收日均须在年末之后、次年 5 月 31 日或之前。另计修订版。主要样本有 2,046 个公司年度，匹配 1,873 份原始申报，171 项缺原版，2 项超期。窗口内另有 83 份修订。
- [SEC Companyfacts 接口](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)提供已提取的数字。我们没有逐份核读年报全文。公司、申报编号、申报日、财年和期间必须一致，限美国会计准则和美元。流量取 1 月 1 日至 12 月 31 日全年，资产取年末时点。只用[列明的科目](../src/java/src/main/java/filings/us/Statements.java)。相同金额合并，金额有冲突则留空，涉及 142 项营收。公司自定义科目和非自然年报表可能缺失。
- 5 家的历史页未通过目录日期检查。独立保存的复核副本总行数相符，但 15 条记录比目录末日多出一天，均非年报。主结果继续排除这 5 家。共同申报可能涉及多家主体，匹配时保留企业编号，另做一次剔除所有 3 家相关主体的检验。

## 指标说明

逐个财年比较。每个行业至少 5 家，年度至少 30 家。分别对指标、结果和当期对照变量排名，并列取平均。用当期对照变量排名和行业分组解释指标与结果的排名，再计算两边剩余部分的相关性。对各年结果做等权平均。

| 指标 | 次年结果与调整项 | 主要样本 | 加回 5 家待复核公司 | 剔除共同申报主体 |
|---|---|---|---:|---:|
| （经营现金流 − 净利润）/ 年末资产 | 次年净利润占年末资产比例，控制当期盈利能力和行业 | 十年 1,006 对，+0.246 | +0.242 | +0.246 |
| 三年研发费用由近及远按 1、0.8、0.64 加权求和，再除以当年营收 | 次年营收增速，控制当期研发费用率和行业 | 八年 602 对，−0.101 | −0.094 | −0.101 |

现金指标未经调整时，十年有九年为负。调整后十年都为正。当期利润同时出现在指标和调整项里，比较条件会影响结果方向。研发指标需要连续三年的费用记录，从 2017 财年才够用，调整后八年均为负。

按 2020 财年选公司、使用事后取得的行业分类，会把后来的信息带进较早年份。缺失次年数据的公司也可能系统性地不同。回执能证明本次获取文件的时间，无法证明历史投资者何时能拿到每个数字。这里探索的是经营表现，尚未检验股价收益或独立样本。

## 如何离线复算？

准备 Git 仓库外独立的空目录 `RUN`、JDK 21、Maven、zstd 和装有 EdgarTools 6.7.0 的 Python 环境。独立复算使用 statsmodels 0.15.0、SciPy 1.18.0、NumPy 2.2.6。把获准使用的 2026 年 7 月 7 日 SimFin 美国压缩包和外部清单指纹分别设为 `USA_ARCHIVE`、`USA_SHA256`。`SUBMISSIONS` 指向本项目的申报目录。`REVIEW` 里存放单独保存的历史页和 .meta 回执。没有副本时省略对应参数，跳过加回待核公司的比较。

`FACTS` 存放保留的 [SEC](https://www.sec.gov/about/developer-resources) 文件，命名为 `CIK##########.json`。对应的 `.json.meta` 回执保留来源网址 `url`、字节数 `bytes`、小写指纹 `sha256` 和 UTC 获取时间 `received_at`。下面的命令读取本地数据。首次构建可能下载依赖。中途失败请换新输出路径。

~~~sh
set -eu
umask 077
set -C
mvn -B -ntp -f src/java/pom.xml clean verify
jar=src/java/target/filing-audit.jar
vintage() { python -B -m src.quant_alternative_data us-vintages "$@"; }
vintage stage "$USA_ARCHIVE" "$RUN/simfin" --sha256 "$USA_SHA256"
java -jar "$jar" us-snapshot "$RUN/simfin" > "$RUN/steps.csv"
vintage index "$SUBMISSIONS" --review "$REVIEW" > "$RUN/index.csv"
java -Xmx448m -jar "$jar" us-sec "$RUN/index.csv" "$FACTS" > "$RUN/panel.csv"
export EDGAR_NETWORK_MODE=offline
export EDGAR_LOCAL_DATA_DIR="$RUN/edgar-local"
vintage check "$RUN/index.csv" "$FACTS" "$RUN/panel.csv" > "$RUN/agreement.json"
vintage compare "$RUN/panel.csv" "$RUN/agreement.json" "$RUN/simfin" "$RUN/steps.csv" > "$RUN/summary.json"
python -B tests/check_us.py "$RUN/panel.csv" "$RUN/summary.json"
vintage chart "$RUN/summary.json" > "$RUN/vintage-data.mjs"
cmp docs/vintage-data.mjs "$RUN/vintage-data.mjs"
~~~

2026 年 12 月 26 日，Java 与 Python 对 30 组 SimFin 年度和日期筛选组合的计数一致。[EdgarTools](https://github.com/dgunning/edgartools) 独立解析了同一批 SEC 文件。2,101 个公司年度共核对 10,505 个字段，结果全部相符，其中 7,720 个字段有值。这只说明两套程序对同一来源的提取结果一致。SciPy 和 statsmodels 复算 54 组原始及调整后相关性，误差不超过 1e−10。网页只使用经过核对的数字汇总。
