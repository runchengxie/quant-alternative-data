# 原来缺营业收入的 243 份年报，查到了多少？

[English](statement-recovery.md) · [查原报案例](reading.html#zh) · [首次对照](parser-benchmark.zh-CN.md) · [Java 指南](java-audit.zh-CN.md)

243 份中，196 份的合并营业收入和实际公告日都与参考记录一致。Java 首次读出 179 份，查看原页又找到 13 份，再查分项核实了 4 份。还有 43 份只对上营业总收入，4 份的合并口径或公告日期仍有疑问。

## 同一张表该读哪个数字？

- [东方电气 2024 年报第 94 页](https://static.cninfo.com.cn/finalpage/2025-04-30/1223414665.PDF#page=94)列出营业总收入 69,695,135,723.47 元、营业收入 68,592,735,741.35 元。利息收入 1,102,098,612.61 元，加上手续费及佣金收入 301,369.51 元，正好等于两者之差。跨年换行取数会影响增速。
- [西部证券 2024 年报第 141 页](https://static.cninfo.com.cn/finalpage/2025-04-24/1223244113.PDF#page=141)把合并和母公司的金额并排放在一起。研究集团应取合并列的 6,712,047,091.34 元。右边一列是母公司的 3,668,634,390.60 元。没有核查合并抵销情况，不能把差额算成子公司的收入。
- [中国东航 2024 年报第 123 页](https://static.cninfo.com.cn/finalpage/2025-03-29/1222948804.PDF#page=123)采用百万元人民币，研发费用一行写作（343）。先保留扣减符号，再和参考数据中的正数核对。研发费用无法代表全部研发投入。

[网页案例](reading-model.mjs)按分记录选取的公开原报数字，展示时还原披露精度。[汇总文件](statement-counts.mjs)不含私有参考金额。

## 2026 年 12 月 28 日 UTC 又核实了哪四份？

我们用相同的 251 份版面文件重跑 Java，原来每份七行的输出逐字节一致。[新加的 Java 读法](../src/java/src/main/java/filings/cn/RevenueParts.java)用合并营业总收入的两列金额定位本年和上年。总额下面依次检查营业收入、利息收入、已赚保费、手续费及佣金收入，再确认下一行是营业总成本。必须读到本年营业收入，所有印出的分项也要加得出总额。缺数时不倒推。[Python 复核程序](../src/quant_alternative_data/evaluation/revenue_parts.py)按指纹重读版面，检查行列位置和带符号金额。两项收入必须同时对上实际公告日相同的同一条类型 1 合并记录。

251 份中有 64 份通过两道检查。只有 4 份来自之前仅对上总额的 47 份，分别是 [002010 的 2023 年报第 80 页](https://static.cninfo.com.cn/finalpage/2024-04-23/1219739992.PDF#page=80)、[002489 的 2024 年报第 65 页](https://static.cninfo.com.cn/finalpage/2025-04-22/1223185024.PDF#page=65)、[600855 的 2024 年报第 86 页](https://static.cninfo.com.cn/finalpage/2025-04-29/1223364118.PDF#page=86)和[建元信托的 2024 年报第 72 页](https://static.cninfo.com.cn/finalpage/2025-02-28/1222663037.PDF#page=72)。金额前可能有附注编号。建元信托这一行的营业收入为 4,684,684.68 元，营业总收入为 310,333,741.81 元。

剩余 43 份中，39 份采用其他版式，2 份靠看原页才查到总额。[000987 第 106 页](https://static.cninfo.com.cn/finalpage/2025-04-03/1222992196.PDF#page=106)列的是主营业务收入。[建元信托的 2023 年报第 77 页](https://static.cninfo.com.cn/finalpage/2024-04-25/1219800752.PDF#page=77)把营业收入留空。前者不能代替营业收入，后者保留空值，也不计算以它为基数的增速。可以[切换财年查看两份原报](reading.html?code=600816&year=2023#zh)。

表头没有写明合并口径的三份也有新线索。[600452 第 120 页](https://static.cninfo.com.cn/finalpage/2025-04-18/1223129529.PDF#page=120)的子公司项目选了不适用，[601860 第 32 页](https://static.cninfo.com.cn/finalpage/2025-04-25/1223278035.PDF#page=32)说明没有控股子公司，[000001 第 30 页](https://static.cninfo.com.cn/finalpage/2016-03-10/1202033390.PDF#page=30)只谈到主要子公司。三份仍按原规则保留为待查。此次没有使用盲审样本或复核者的标签。

## 2026 年 12 月 26 日 UTC 核查范围

原先的 1,900 份开发样本排除 6 份多版本文件，剩 1,894 份。盲审公司始终排除在开发样本外。摘要工具提取到 879 份候选，另两套工具有 772 条一致的新增线索。已知至少有一份年报，两套工具都误取了母公司数。这次核对不修订前次结果，两次计数也不直接相加。

三表工具另有 70 份读取失败，其中 62 份也在 243 份营收缺口里，去重后共 251 份。[程序](../src/quant_alternative_data/evaluation/statement_recovery.py)先处理这 62 份，再处理仅缺营收的 181 份和仅三表失败的 8 份，组内按原件指纹排序。前批结果不齐时停止。提取阶段不读取参考金额。

Java 在 62 份和 181 份中分别核对上 40 份和 139 份营业收入，另有 45 份只对上营业总收入。对 17 份没有可用文字或文字乱码的报表，我们看原页核对了 28 条记录。13 条营业收入、2 条营业总收入和 10 条研发费用相符。另有 3 条研发费用符号相反。OCR 只用于定位页码，不采用识别金额。提取规则根据这些版式调过，程序结果、目视结果和合计数都只作探索参考。

剩下 3 份未能确认合并表头的年报是 [600452 第 56 页](https://static.cninfo.com.cn/finalpage/2025-04-18/1223129529.PDF#page=56)、[601860 第 82 页](https://static.cninfo.com.cn/finalpage/2025-04-25/1223278035.PDF#page=82) 和 [000001 第 96 页](https://static.cninfo.com.cn/finalpage/2016-03-10/1202033390.PDF#page=96)。[000009 第 81 页](https://static.cninfo.com.cn/finalpage/2016-04-29/1202265513.PDF#page=81)的金额相符，当期合并记录的实际公告日有差异。调整前版本不符合本次核对条件。

### 另五个字段都保留原先的 70 份失败

| 项目 | Java 相符 | 查原页相符 | 符号相反 | 参考数据缺当期值 | 其他待查 |
|---|---:|---:|---:|---:|---:|
| 合并净利润 | 44 | 0 | 0 | 0 | 26 |
| 研发费用 | 13 | 10 | 8 | 34 | 5 |
| 总资产 | 44 | 0 | 0 | 0 | 26 |
| 总负债 | 46 | 0 | 0 | 0 | 24 |
| 经营现金流净额 | 42 | 0 | 0 | 0 | 28 |

每行合计 70 份。8 份研发费用符号相反，其中 5 份由程序读取。参考数据中有 36 条可比的研发费用，缺值仍留空。第一轮目视核对只检查了利润表里的指定行。

## 再翻 28 份年报，确认了哪些数字？

上表五行共有 109 项有参考数、原报仍待读。其中 98 项没定位到表头，7 项没找到对应行，4 项没有可用文字。2026 年 12 月 28 日 UTC，我们先看原页记录金额和页码，再调出参考金额逐条比对。75 项的金额和公告日都吻合。营业收入统计不变。

| 项目 | 原待查 | 新增相符 | 合并口径未明 | 表头冲突 | 仍待查 |
|---|---:|---:|---:|---:|---:|
| 合并净利润 | 26 | 19 | 7 | 0 | 7 |
| 研发费用 | 5 | 0 | 5 | 0 | 5 |
| 总资产 | 26 | 19 | 7 | 0 | 7 |
| 总负债 | 24 | 17 | 7 | 0 | 7 |
| 经营现金流净额 | 28 | 20 | 7 | 1 | 8 |

[北京银行年报第 176 至 177 页](https://static.cninfo.com.cn/finalpage/2025-04-15/1223096760.PDF#page=176)把金额和计量单位分开排在两页，因此要分开记录页码。还有 7 份年报的 33 项没写明合并口径。[天健集团 2024 年报第 91 页](https://static.cninfo.com.cn/finalpage/2025-04-22/1223189112.PDF#page=91)所列的经营现金流入减去流出，正好等于[第 177 页](https://static.cninfo.com.cn/finalpage/2025-04-22/1223189112.PDF#page=177)的净额。第 91 页的表头却写着利润表。我们[展示计算过程](reading.html?code=000090#zh)，保留待查。两个程序核对的是同一批读数，原页仍需第二位读者独立复核。

## 匹配条件和局限

Java 21 的[表头检查](../src/java/src/main/java/filings/cn/Heading.java)限定年度合并表。[读取程序](../src/java/src/main/java/filings/cn/Layout.java)核对集团列的位置、人民币单位、符号和附注编号。银行营业收入单独成段时，只有该段同时出现利息净收入、手续费及佣金净收入，且小计后紧接营业支出，才取小计。金额或精度有冲突就保留疑问。遇到新表头要重新确认单位。缺值有原因。每个候选都记录 PDF 物理页码、所在行的起始行号、表头页码、列数、单位指数、人民币元金额和显示精度。

离线核对复用[前次实验](parser-benchmark.zh-CN.md)里的 2026 年 11 月 21 日财报快照。严格匹配要求同一证券和 12 月末财年，类型 1 合并表按分比较无金额冲突，且同一条记录的 `f_ann_date` 等于巨潮原件网址日期。类型 4 比较数和类型 5 调整前版本不能替代。日期不同、单位舍入、版本冲突和费用反号都单独保留。相符不能证明独立准确率，也不能证明披露时已经可以交易。

### 在 Linux 私有归档上复算

沿用首次对照的 `Q`、`R`、`S` 和 `H`。在归档盘上为 `W` 选一个尚未使用、位于 Git 之外的目录，父目录须已存在。使用静态原件树，路径相对归档根目录，不能含符号链接。本次环境为 Poppler 26.12.0、bubblewrap、Temurin 21.0.13.1 和 Python 3.14.10。见[工具复用记录](reuse.zh-CN.md)。Poppler 进程断网运行。准备期间可在输出目录创建 `STOP` 文件，在相邻原件之间停止。遇到错误时不要采用部分输出。

```sh
set -euC
umask 077
mvn -B -ntp -f src/java/pom.xml clean verify
python -B -m src.quant_alternative_data statement-recovery prepare "$Q" "$R" "$S" "$W" "$H"
python -B -m src.quant_alternative_data statement-recovery prepare "$Q" "$R" "$S" "$W" "$H" --verify
java -jar src/java/target/filing-audit.jar cn-statements "$W/layouts.csv" "$W/layout" > "$W/candidates.csv"
python -B -m src.quant_alternative_data statement-recovery compare "$Q" "$R" "$S" "$W" "$W/candidates.csv" > "$W/java-only.json"
```

目视核对为可选步骤。私有 UTF-8 CSV 表头为 `sha256,year,field,page,basis,currency,scale,amount,step`。依次记录原件指纹、财年、支持的字段、从 1 起算的物理页码、`consolidated,CNY`、单位指数（0、3、4 或 6）、带符号的人民币元金额和以元计的显示精度。只接受原来有缺口且程序返回 `empty_text` 或 `no_heading` 的字段。每份原件同一字段只能核对一次。先看原文再填表，程序只检查回执的一致性，不能判断人工读数是否正确。

```sh
java -jar src/java/target/filing-audit.jar cn-statements "$W/layouts.csv" "$W/layout" --revenue-parts > "$W/parts.csv"
```

补查前另外固定私有文件 `readings.csv`，表头为 `sha256,year,field,prior,status,heading_page,value_page,unit_page,currency,scale,displayed`。每份年报每个待查字段一行，原样记录上次 Java 读取状态。`scope` 只填到表头页。遇到 `consolidated` 和 `caption`，填写表头、金额和单位的物理页码，再写 CNY、单位指数与原表所列单位下的有符号数值。保留小数点和末尾零，去掉千分位。金额最远可在表头后两页，单位可出现在表头页至金额页的下一页之间。[Java](../src/java/src/main/java/filings/cn/PageReadings.java) 对口径不明和表头冲突两类都不输出金额。[Python](../src/quant_alternative_data/evaluation/statement_pages.py) 重新确定全部待查字段，核验金额和精度后才与参考数比较。补查版本的网页只接受核验过指纹的输入。

```sh
java -jar src/java/target/filing-audit.jar cn-statements "$W/layouts.csv" "$W/layout" --page-readings "$W/readings.csv" > "$W/page-check.csv"
python -B -m src.quant_alternative_data statement-recovery compare "$Q" "$R" "$S" "$W" "$W/candidates.csv" --visual "$W/visual-v1.csv" --parts "$W/parts.csv" --check-pages "$W/readings.csv" "$W/page-check.csv" --details > "$W/review.json"
python -B -m src.quant_alternative_data statement-recovery compare "$Q" "$R" "$S" "$W" "$W/candidates.csv" --visual "$W/visual-v1.csv" --parts "$W/parts.csv" --check-pages "$W/readings.csv" "$W/page-check.csv" --page > "$W/statement-counts.mjs"
cmp "$W/statement-counts.mjs" docs/statement-counts.mjs
```

本次有 251 份回执、1,757 条字段结果。复提取清单的 SHA-256 前缀为 `923d89be39f6`，Java 输出为 `c1a1fb86ec56`，目视回执为 `a3b3c7e19c9e`，分项回执为 `769761ef592c`，补查记录为 `6a648c18eb47`，Java 核验为 `31ec9d0ef8f6`，公开模块为 `2ec456bc17e2`。省去 `--check-pages` 及其参数可复现 `c4623b376f15`，再省去 `--parts` 及其参数可复现 `aeaf1438f3fb`。原件、版面文件、参考数据、目视回执和待查清单放在私有目录。公开内容只含核对后的汇总和链接到原页的例子。
