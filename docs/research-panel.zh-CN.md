# 年报覆盖与原文查询

[English](research-panel.md) · [覆盖图](coverage.html#zh) · [待办](todo.zh-CN.md)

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

[美股清单](../artifacts/us1/announcements.csv)共 20 条，6 条同时有发布时间、接收时间和指纹，分别来自 AMD、INTC、MCHP，各两条。4 条只有发布时间，4 条只有接收时间和指纹，6 条两者都缺。[其他四个市场](markets.zh-CN.md)按财年结束日、单位和支出口径分开处理。[产业图谱](industry.html#zh)可按任一方名称或证券代码搜索 6 条待独立复核的记录，词频不用于推断关系。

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
