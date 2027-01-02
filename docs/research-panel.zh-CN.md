# 年报覆盖与原文查询

[English](research-panel.md) · [覆盖图](coverage.html#zh) · [工程待办](engineering-todo.zh-CN.md)

[哪些股票能通过研发表头筛选？](rd-screen.html#zh)单列 3 个公司年度的全部版本和最初 20 家公司后，还剩 12,474 份报告。[覆盖核验](rd-screen.zh-CN.md)另记下 8 份读取失败的报告。

## 哪些股票能查齐 2016 至 2025 年的年报？

截至 2026 年 12 月 29 日（UTC），[299 个证券代码](coverage.html?span=10#zh)有了这十年的年报。12 月 27 日还没有一个代码能配齐。我们从 2021 至 2025 年年报齐全的股票往回找，核实了已存档的 1,184 份早期年报。这批文件占 6.55 GiB，证券代码总数没变。

| 财年 | 2016 | 2017 | 2018 | 2019 |
|---|---:|---:|---:|---:|
| 12 月 27 日已有的代码数 | 3 | 3 | 3 | 44 |
| 新增 | 298 | 296 | 298 | 292 |
| 12 月 29 日的代码数 | 301 | 299 | 301 | 336 |

目前有 12,642 份去重 PDF，共 58,675,035,198 字节，涉及 2,987 个代码、12,639 个代码与财年组合。其中 3 个组合各有两份文件，每个组合只算一次。截至 2025 财年，连续两年的仍有 950 个代码，连续五年的仍有 812 个。另有 2 个代码配齐了 2015 至 2024 年。两段十年可能包含相同代码，不能把两行相加。

最近两年的 950 个代码里，[第一遍](revenue-pairs.zh-CN.md)读全了 779 对，其中 31 对收入不同。[接上跨页表格并核对年度标题](revenue-periods.zh-CN.md)后，读全了 885 对，其中 37 对不同。[对照四种读表范围](reading.html?compare=000789&pages=annual#zh)。

从最近五年往回找，样本偏向 2025 年仍在披露的公司。表中统计整批档案，和下文筛选早期上市公司的范围不同，不能用来估计全市场覆盖率。核对文件还解决不了发行人变更、版本更正和首次披露时间的问题。做预测前需要逐项查证。营收初筛仍只覆盖首批一万份。

### 复算 12 月 29 日的档案

把 `PREVIOUS` 指向 12 月 27 日的私有清单。把 `HISTORY` 指向存有扩展清单和配套 [Java 原件核验结果](java-audit.zh-CN.md)的目录。程序核对[三份文件的哈希](../artifacts/studies/annual-backfill.json)，检查旧记录顺序和内容，排除留出代码。新增行只能填补近五年齐全的股票在 2016 至 2019 年的空缺。DuckDB 与 Python 逐年核对，公开文件只保留年度计数和字节数。

```sh
set -eC
umask 077
uv run --offline --no-project --with duckdb==1.4.3 python -B -m src.quant_alternative_data \
  archive-growth backfill "$HISTORY" "$PREVIOUS" > "$HISTORY/years.js"
cmp "$HISTORY/years.js" docs/coverage-history.js
```

## 补录 1,458 份年报后，能多看几年？

2026 年 12 月 27 日（UTC），我们把[当日档案](coverage.html?asof=2026-12-27&span=5#zh)和首批一万份原件做了对照。新增部分包括 1,457 份补采的 2025 财年年报（含[单独找回的银之杰](filing-review.zh-CN.md)），以及[产业关系研究](x1.zh-CN.md)已有的江丰电子年报。所有原件的哈希都和清单一致。这一步只确认文件身份。有 3 个代码在同一财年各有两份不同文件。公司换码可能导致记录中断。

| 项目 | 首批 | 补录后 | 增加 |
|---|---:|---:|---:|
| 去重 PDF | 10,000 | 11,458 | 1,458 |
| 文件大小（GiB） | 43.89 | 48.10 | 4.21 |
| 证券代码 | 2,226 | 2,987 | 761 |
| 代码与财年组合 | 9,997 | 11,455 | 1,458 |
| 2025 财年代码 | 287 | 1,745 | 1,458 |
| 2024 至 2025 财年连续两年 | 287 | 950 | 663 |
| 2021 至 2025 财年连续五年 | 263 | 812 | 549 |
| 2016 至 2025 财年连续十年 | 0 | 0 | 0 |

补录的代码中，761 个首次出现在这批档案，34 个有早年原件却缺 2024 年，114 个能连续追踪两至四年，549 个能连续追踪至少五年。营收初筛仍以首批一万份为准。[2025 财年采集](universe.zh-CN.md)仍暂停。文件大小只统计 PDF 的字节数，不含任务结果和文件系统开销。

### 12 月 27 日的档案缺哪些年份？

固定最近五年原件齐全的 812 个代码，对照 2026 年 12 月 2 日的 [证券主表](https://tushare.pro/document/2?doc_id=25)本地快照，每个代码都只有一条匹配记录。其中 153 个在 2016 年后上市。另 659 个在 2016 年 12 月 31 日前（含当日）已上市，截至 2025 年底无退市记录。这 659 个代码的早期档案合计还缺 2,787 个年度，其中 18 个缺三年，472 个缺四年，169 个五年都缺。[逐年看缺口](coverage.html?span=10#zh)。

| 财年 | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---:|---:|---:|---:|---:|
| 已有 | 1 | 3 | 3 | 12 | 489 |
| 缺少 | 658 | 656 | 656 | 647 | 170 |

从近五年倒推会漏掉早年已退市的公司。表中缺少只表示清单里没找到，还要核对证券身份、披露义务、修订版本和使用许可。查不到代码、匹配多条、日期不可用或 2025 年底前已退市的情况均单列为未知。[十年研究](decade.zh-CN.md)采用结构化财务数据，不要求十年 PDF 全部齐备。

### 离线复算

使用当前版本、Java 21 和已构建的[核验程序](java-audit.zh-CN.md)。为 NEW 选取 Git 外全新的私有目录，父目录须已存在。ROOT 是归档根目录的规范路径。BASE 和 SUPPLEMENT 必须是已获准且预先筛选过的两份清单。前者用相对路径，后者用公告编号命名的原件绝对路径。MASTER 为本地上市日期 Parquet 文件的规范路径。事先从已核准的记录取得三份输入的 SHA-256 指纹。命令本身不筛选企业，不要用全盘扫描替代这两份清单。

```sh
umask 077
set -eC
python -B -m src.quant_alternative_data archive-growth prepare "$ROOT" "$BASE" "$SUPPLEMENT" "$NEW" \
  --base-sha256 "$BASE_SUM" --supplement-sha256 "$SUPPLEMENT_SUM"
java -Xmx240m -jar "$JAR" --panel "$NEW/registry.csv" "$ROOT" > "$NEW/audit.csv"
uv --offline run --no-project --with duckdb==1.4.3 python -B -m src.quant_alternative_data archive-growth \
  compare "$NEW" --instruments "$MASTER" --instrument-sha256 "$MASTER_SUM" > "$NEW/counts.js"
cmp "$NEW/counts.js" docs/coverage-data.js
```

第一步只生成统一格式的清单和输入回执。Java 核验每份原件，随后核对完整回执，按代码和财年合并多版本，用 DuckDB 和 Python 集合分别计算连续年数。档案起始年份太晚的区间显示横杠，能覆盖整个区间但未找到完整记录的显示 0。网页只发布汇总，不发布首次可用时间、行情或逐代码明细。见[工具选择](reuse.zh-CN.md)。

## 首批一万份（2026 年 12 月 26 日 UTC）

首批统计只含最初的 10,000 份去重原件。按证券代码、财年去重得到 2,226 个代码、9,997 个证券年度。逐代码检查结束年份及此前连续四年均存在的记录，2024 年结束的有 1,263 个，2025 年结束的有 263 个。各年样本不同，不能据此判断退市率。

按 `6da5090` 的 `revenue-scan` 与 `revenue-query --summary` 复算，4,677 份候选中有 2,434 对相邻年报，7 对上年值不一致。5,317 份待复核，6 份多版本文件单列。五家图谱披露方的两年数字另按原件逐页核对，沪硅产业按万元换算至元。后文的 1,300 份是早期试验。

2026 年 12 月 25 日的固定快照有 1,300 份不同指纹的年报，通过核验，覆盖 764 个证券代码、1,297 个证券年度。3 个证券年度各有多份文件。相邻年度能配成 528 对，连续覆盖 2021 至 2025 财年的只有 20 个代码。这里未合并换码记录，也没有估算全市场覆盖率。

## 优先补哪一年？

[年报复核](annual-review.zh-CN.md)应优先补查 2025 财年的披露窗口。按冻结的 13,598 个候选顺序，在最初 1,000 份之外取前 9,000 个，假设全部成功，能集齐 2020 至 2024 年的有 1,263 个代码，能集齐 2021 至 2025 年的只有 24 个。前 300 个新增文件与该顺序的前 300 个候选一致。失败、重复文件和后续索引变化都会影响结果，两个窗口的样本也不同。

在 1,300 份快照中，有 529 个代码已覆盖 2020 至 2024 年中的部分年份，索引里还能找到补齐所需的 1,768 个候选。18 个代码各缺 1 份，294 个各缺 3 份，217 个各缺 4 份。候选和现有队列重叠，无需重复下载。

## 本地复现

使用 Java 21、Maven、Python 3.11 以上版本和 DuckDB（本次用 1.4.3）。提取文字另需 pdftotext。WORK 指向仓库外的独立任务目录，ROOT 指向原件归档根目录。固定清单后再运行，输出目录须为新目录。

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
JAR=src/java/target/filing-audit.jar
java -jar "$JAR" --panel "$WORK/registry.csv" "$ROOT" > "$WORK/audit.csv"
python -m src.quant_alternative_data research-panel diff "$WORK/previous.csv" "$WORK/registry.csv"
python -m src.quant_alternative_data research-panel build "$WORK/registry.csv" "$WORK/audit.csv" "$WORK/pool.json" "$WORK/run" --root "$ROOT" --finance "$WORK/finance.csv"
python -m src.quant_alternative_data research-panel lookup "$WORK/run/panel.duckdb" 002249 2024
```

清单字段为 code、year、url、sha256 和相对路径 path。候选池是 JSON 数组，每项含字符串 code、year 和 announcement_id。生成前按研究规则排除样本，只留单版本候选。Java 返回非零状态时先查明原因，解决缺件和指纹不符后再提取财务数据。新模式增加 expected_sha256 和 bytes，旧程序仍可读取默认格式。

增量比较按公告编号核对代码、年份、指纹和网址。原记录变化、消失或同一证券年度出现新编号时需手工复核。从 1,000 份到 1,300 份只新增了 300 份。同一清单重复比较时差异为零。命令不会启动定时任务或更新进度。

输出包括 panel.duckdb、只含 filings 表的 filings.parquet、summary.json 和 priority.json。只做盘点可同时省略两个可选参数。开发实验另需财报解析试验已有的 CSV，[开发集](../artifacts/studies/filings.csv)每份一行，字段为 id、code、year、result、unit、version、versions、page、revenue、previous_revenue、profit、adjusted。只用解析成功、以元计的单一候选版本，页码从 1 开始。命令读取已有结果，不调用模型。

## 小样本结果

开发集 100 份原件都通过文本检查，得到 80 对相邻年度措辞变化和 82 份可用财务记录。可在本地查看 wording、changes、metrics 和 evidence。查询唯一匹配时返回金额、原文链接、页码和指纹，证据不足时返回 insufficient_evidence。抽查[002249 的 2024 年报第 12 页](https://static.cninfo.com.cn/finalpage/2025-04-26/1223322208.PDF#page=12)，四项金额均匹配。其余页面仍需复核。

38 条记录满足次年上期营收与当年营收相等，且两次计算增速的分母都为正。基准用当年增速加上训练样本的平均增速变化来估计次年增速。每次再加入一项每万汉字提及次数的年度变化，做一元线性拟合。训练结果所属财年须早于测试财年。只有 2024 财年能测试，训练用 2022 财年 11 条，测试用 16 条。平均绝对误差以百分点计，基准 15.3663，研发 18.6171，存货 16.3495，供应商集中度 15.2708。数据是事后补录的，同一公司可能跨年出现，还同时试了多个指标，不能证明当时可得或有交易价值。

[美股清单](../artifacts/us1/announcements.csv)共 20 条，6 条同时有发布时间、接收时间和指纹，分别来自 AMD、INTC、MCHP，各两条。4 条只有发布时间，4 条只有接收时间和指纹，6 条两者都缺。[其他四个市场](markets.zh-CN.md)按财年结束日、单位和支出口径分开处理。[产业图谱](industry.html#zh)可按任一方名称或证券代码搜索 9 条待独立复核的记录，词频不用于推断关系。

## 2026 年 12 月 25 日追加核查

INDEX 指向巨潮索引目录，INITIAL 指向最初核验的 1,000 份清单。按回执完成时间和代码排序，逐页核对指纹和主体。以下模拟固定候选池前 9,000 项，锁定前 2,000 项。只计算覆盖，不写入下载任务。

```sh
python -m src.quant_alternative_data annual-windows "$INDEX" "$INITIAL" "$WORK/pool.json" --limit 320 --locked 2000
python -m src.quant_alternative_data research-panel ask "$WORK/run/panel.duckdb" '002249 2021至2025年营收是多少？'
python -m src.quant_alternative_data research-panel exclude-self "$WORK/run/panel.duckdb"
python -m src.quant_alternative_data announcements --as-of 2026-12-25T00:00:00Z --delays
```

前 320 份回执中，2025 财年有 313 个单版本候选，5 个需复核，2 个未匹配。309 个新增代码年度在原方案中均缺前四年。同期回执里另有 978 个早年候选。优先补缺口少的完整组合，从队尾移走不影响完整窗口且不会让任何代码消失的候选。模拟替换 864 项后，证券代码由 1,989 个增至 2,161 个，2020 至 2024 年完整组合仍为 1,263 个，2021 至 2025 年由 24 个增至 198 个。假设候选均可取且指纹不重复，未核查覆盖面之外的行业偏差。

逐条查标题后，5 项分别涉及更新、修订、更正、上传版及两个相同标题。2 个未匹配项均有带“合并报告”后缀的线索。不能据此认定缺报，也不能确认原件可用。七项均未自动纳入。

中文查询限六位代码、明确的一至五个连续财年及营收、营收增速、净利润、扣非净利润或财务数据。示例五年均有页码，缺年单列。只支持开发集事后查询，不回答历史时点或预测问题。图谱按年报财年或事件年份筛选原件，解读仍使用全部资料。

逐条移除训练集中与预测对象同代码的记录后，16 条测试记录的平均绝对误差分别为基准 15.568、研发 19.348、存货 16.532、供应商集中度 15.694 个百分点。每次训练 10 至 11 条。原先供应商指标的优势消失。训练与测试仍来自同一个开发集，不能替代独立验证。

美股 6 条同时有时间和指纹的记录，从发布到本地接收最短 3,356.35 小时，中位数 4,616.52 小时，最长 5,876.69 小时。这些是事后补档间隔，无法推算线上采集速度。尚缺处理完成时间。

## 扩样与队列切换（2026 年 12 月 25 日）

实际采用的方案使用前 450 份完成回执，锁定最初 1,000 份之外的前 2,000 个候选，替换 1,189 项。旧项移到备用队尾。假设前 9,000 个候选都能取得且指纹唯一，预计覆盖 2,226 个代码，2020 至 2024 年连续覆盖 1,263 个，2021 至 2025 年连续覆盖 263 个。更早的 320 份回执模拟仅供比较。

导出命令只写标准输出。下载器只接受严格匹配的原始路径，跳过多代码回执。执行端另核对排除清单、输入指纹、已下载前缀和单进程锁。在 1,992 份处正常停止并重新核验，恢复至 2,000 份时逐行比对，原有记录完全一致。上限和限速保持不变。不要在运行中覆盖队列。

SNAPSHOT 指向固定的 1,900 份清单，WORK 使用新目录。先安装 pdftotext。原始 PDF 和输出留在私有归档中。

```sh
python -m src.quant_alternative_data annual-windows "$INDEX" "$INITIAL" "$WORK/pool.json" --limit 450 --locked 2000 --proposal > "$WORK/proposal.json"
python -m src.quant_alternative_data revenue-scan "$SNAPSHOT" "$ROOT" > "$WORK/scan.tmp" && mv "$WORK/scan.tmp" "$WORK/scan.jsonl"
python -m src.quant_alternative_data revenue-query "$WORK/scan.jsonl" --summary --finance "$WORK/finance.csv"
python -m src.quant_alternative_data revenue-query "$WORK/scan.jsonl" '002249 2021至2025年营收如何变化？'
python -m src.quant_alternative_data revenue-query "$WORK/scan.jsonl" '300503 2021至2022年营收是多少？'
```

只扫描每份 PDF 前 20 页的主要会计数据表，要求本期和上期年份相邻、金额有两位小数、单位明确、上期为正且能复算同比。表头也可注明百分号。未识别不代表没有披露。程序只支持中文营收问题，限一个代码和一至五个连续财年，不能用于历史时点回放。

首轮 790 份全部保留，扩展后 879 份候选涉及 681 个代码，1,015 份待复核，6 份因同年多文件跳过。与旧解析结果中以元计的 83 份重合记录比较，两期金额和页码均一致。这只检验两套提取结果是否一致。179 对相邻财年有 178 对衔接。300503 的[2021 年报第 10 页](https://static.cninfo.com.cn/finalpage/2022-04-22/1213019939.PDF#page=10)和[2022 年报第 9 页](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=9)对 2021 年营收的披露相差 306,058.75 元。[2022 年报第 178 页](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=178)把差额列在前期会计差错更正表中，原披露金额加上该差额正好等于调整后的金额。查询保留两份来源，停止计算跨年变化。

[新增图谱记录](../artifacts/x1/map-unreviewed.json)单列沪硅产业与台积电、江丰电子与中芯国际、思特威与三星电子的关系和买卖方向。包含境内公司间关系，独立复核前不参与评分。
