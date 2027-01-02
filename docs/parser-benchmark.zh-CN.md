# 哪些财报解析工具值得复用？

[English](parser-benchmark.md) · [研究记录](research-panel.zh-CN.md) · [工程待办](engineering-todo.zh-CN.md)

[重查 251 份年报](statement-recovery.zh-CN.md) · [对照原报](reading.html#zh)。243 份营业收入缺口中，196 份金额和日期相符，含再查分项的 4 份。还有 43 份只对上营业总收入，4 份待查。下文保留原对照结果。

## 三表复核完成（2026 年 12 月 26 日 UTC）

固定 1,894 份样本在 `6da5090` 完成。净利润、研发费用、总资产、总负债和经营现金流净额分别有 1,660、1,563、1,721、1,721、1,720 份金额和实际公告日吻合。每项分母均含 70 份定位失败。来源一致不等于经过独立审计。首批一万份另有 4,677 份营收候选，4,616 份金额和实际公告日吻合。

## 七对上年营收差异

从万份快照中找到两年的原件并核对哈希。下表按人民币元列示，差额为后一年报中的上年数减去当年原报数。金额可点击查看原页。两份以万元保留两位小数的比较表只精确到百元。保留两个版本，后报数字不回填到此前时间点。

| 代码 | 财年 | 原报 | 后报上年数 | 差额 | 复查结果 |
|---|---|---:|---:|---:|---|
| 002196 | 2020 | [1,142,570,026.69](https://static.cninfo.com.cn/finalpage/2021-04-30/1209869410.PDF#page=6) | [1,142,656,149.74](https://static.cninfo.com.cn/finalpage/2022-04-15/1212924995.PDF#page=7) | +86,123.05 | [同一控制下合并，差额与被合并方比较期收入相同](https://static.cninfo.com.cn/finalpage/2022-04-15/1212924995.PDF#page=221) |
| 300503 | 2021 | [1,139,981,967.55](https://static.cninfo.com.cn/finalpage/2022-04-22/1213019939.PDF#page=10) | [1,140,288,026.30](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=9) | +306,058.75 | [前期差错更正表列明金额](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=96) |
| 300442 | 2021 | [691,645,162.55](https://static.cninfo.com.cn/finalpage/2022-04-27/1213138841.PDF#page=11) | [2,047,187,400.62](https://static.cninfo.com.cn/finalpage/2023-04-22/1216525921.PDF#page=8) | +1,355,542,238.07 | [反向购买，合并报表口径变更，不宜直接比较](https://static.cninfo.com.cn/finalpage/2023-04-22/1216525921.PDF#page=165) |
| 000785 | 2020 | [8,992,909,458.68](https://static.cninfo.com.cn/finalpage/2021-04-29/1209855196.PDF#page=7) | [9,021,862,071.20](https://static.cninfo.com.cn/finalpage/2022-04-22/1213028572.PDF#page=9) | +28,952,612.52 | [涉及同一控制下合并，仍需核对抵销明细](https://static.cninfo.com.cn/finalpage/2022-04-22/1213028572.PDF#page=211) |
| 002567 | 2020 | [18,513,676,056.52](https://static.cninfo.com.cn/finalpage/2021-04-02/1209626148.PDF#page=9) | [18,526,853,339.68](https://static.cninfo.com.cn/finalpage/2022-04-29/1213212330.PDF#page=7) | +13,177,283.16 | 原报的营业总收入与后报上年营业收入相等 |
| 688180 | 2020 | [1,594,896,563.71](https://static.cninfo.com.cn/finalpage/2021-03-31/1209496730.PDF#page=8) | [1,594,896,600.00](https://static.cninfo.com.cn/finalpage/2022-04-01/1212767061.PDF#page=8) | +36.29 | 符合百元舍入 |
| 300750 | 2020 | [50,319,487,697.20](https://static.cninfo.com.cn/finalpage/2021-04-28/1209834834.PDF#page=6) | [50,319,487,700.00](https://static.cninfo.com.cn/finalpage/2022-04-22/1213027750.PDF#page=8) | +2.80 | 符合百元舍入 |

002567 的[原报第 122 页](https://static.cninfo.com.cn/finalpage/2021-04-02/1209626148.PDF#page=122)分列营业总收入和营业收入。两者相差 13,177,283.16 元。[次年合并利润表第 143 页](https://static.cninfo.com.cn/finalpage/2022-04-29/1213212330.PDF#page=143)的上年两行均为原报总额。[原报第 216 页](https://static.cninfo.com.cn/finalpage/2021-04-02/1209626148.PDF#page=216)和[次年第 243 页](https://static.cninfo.com.cn/finalpage/2022-04-29/1213212330.PDF#page=243)显示差额全部落在主营业务，其他业务相同。差额正好等于原报单列的已赚保费。两份附注的营业成本也相差 11,294,540.32 元，全部落在主营业务。2020 年利润表的营业成本已经是 16,046,487,758.78 元，同一份原报附注写的是 16,035,193,218.46 元。次年的比较期附注与原报利润表一致。现有证据无法把成本差额归因于保险业务。

[再看 2021 年前三季度](reading.html?compare=002567-9m#zh)。[当年三季报第 14 页](https://static.cninfo.com.cn/finalpage/2021-10-28/1211401758.PDF#page=14)披露营业收入 16,255,337,388.56 元、已赚保费 9,043,989.22 元。[次年三季报第 6 页](https://static.cninfo.com.cn/finalpage/2022-10-31/1214963678.PDF#page=6)的上年同期营业收入和营业总收入都为 16,264,381,377.78 元，保费一格留空。[年报对照](reading.html?compare=002567#zh)也有同样的变化，暂未找到公司对原因的解释。

[对照居然之家 2020 年营业收入](reading.html?compare=000785#zh)。从[原报附注第 168 页](https://static.cninfo.com.cn/finalpage/2021-04-29/1209855196.PDF#page=168)到[次年附注第 197 至 199 页](https://static.cninfo.com.cn/finalpage/2022-04-22/1213028572.PDF#page=197)，租赁及管理多了 20,920,282.45 元，其他业务分项多了 8,032,330.07 元。两行成本分别增加 3,052,549.97 元和 7,426,820.99 元，合计 10,479,370.96 元，也和成本总额的变化一致。

000785 第 211 页两笔有金额的比较期收入合计 38,815,199.57 元，比合并报表上年数增量多 9,862,587.05 元。另有一行收入为空。[收购公告第 10 至 12 页](https://static.cninfo.com.cn/finalpage/2021-10-23/1211363365.PDF#page=10)列出的两笔收入以万元为单位，保留两位小数，和年报按百元取整的结果一致。两家公司披露关联交易时都明确排除了居然之家，无法据此确定合并抵销金额。

固定样本按原件哈希交叉核对。70 份三表读取失败中，62 份也在 243 份未解营收内，另 8 份已有本地营收候选。先复查 62 份重叠案例，再查仅营收未解的 181 份和仅三表读取失败的 8 份，共 251 份。

2026 年 12 月 25 日。保留本地摘要检查。对于剩余文件，用两套合并报表解析器交叉核对，再查看原文。保留公告原件、版本和观察时间。外部结果不自动覆盖已披露金额。

## 逐页核对的 40 份

核对当年营收，统一换算为人民币元，按年报显示的精度比较。看过工具输出后才核对，属于探索性测试。先从 1,900 份中排除同一证券年度有多个文件的 6 份。固定 002249、300503 在 2021 和 2022 财年的 4 份，再将剩余的本地候选和待复核记录按 SHA-256 排序，各取前 18 份。难例占比刻意提高，不能推算全市场正确率。

| 解析方式 | 返回金额 | 金额相符 | 有页码 | 单份耗时中位数（秒） | 峰值内存（MiB） |
|---|---:|---:|---:|---:|---:|
| 本地摘要 | 22 | 22 | 22 | 0.060 | 42 |
| Docling Parse 加本地规则 | 22 | 22 | 22 | 1.176 | 464 |
| A-Share Financials | 40 | 39 | 0 | 0.600 | 185 |
| Moqian Fin Lens | 33 | 31 | 33 | 2.839 | 329 |

Moqian 返回的 33 个页码都能定位到营收行，均与摘要页不同。另有 3 份定位报表失败，4 份没返回金额。找到行还可能读错单位。A-Share Financials 的接口没返回页码，不能把 40 个金额直接入库。

只补本地未识别项。两套外部工具返回的正数必须完全一致，Moqian 必须有页码且字段为营业收入，不接受营业总收入替代。40 份中补出 11 份，对照原文均相符，还剩 7 份。规则用这批样本制定，后续批次单列。工具间一致不能证明读数正确。

下一批 50 份中，本地命中 30 份，新增 16 条线索。这 16 条均已对照当年金额和单位，另 4 份未解。复核者看过解析结果，未做独立盲审。

## 发现的错读

- [西部证券 2024 年报第 20 页](https://static.cninfo.com.cn/finalpage/2025-04-24/1223244113.PDF#page=20)同时列出合并和母公司数据。A-Share Financials 取到了母公司金额。
- [昊志机电 2022 年报第 138 页](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=138)单位为元，本次 Moqian 接口返回值放大了 10,000 倍。[青农商行 2024 年报第 129 页](https://static.cninfo.com.cn/finalpage/2025-04-25/1223278983.PDF#page=129)单位为千元，返回值仅为正确金额的千分之一。
- [和辉光电 2024 年报第 7 页](https://static.cninfo.com.cn/finalpage/2025-03-29/1222950423.PDF#page=7)单位为万元，保留两位小数。应按百元精度比较，避免把舍入差异当作更正。
- [AKShare](https://github.com/akfamily/akshare) 1.20.95 单独限速核对东方财富年度利润表，仅用于研究，取两家公开案例各五个财年。002249 五年均相符。300503 的后续口径与最初年报不同，[2023 年报第 9 至 10 页](https://static.cninfo.com.cn/finalpage/2024-04-29/1219872804.PDF#page=9)可查到更新后的比较数。需要保留取得时间，扩大使用前核查来源条款。

## 条件与复现

[对照程序](../src/quant_alternative_data/evaluation/benchmarks)在 Linux、Python 3.14.10 和 Poppler 26.12.0 上运行。[A-Share Financials](https://github.com/alicexl/a-share-financials/tree/d4b8e083957d1d4c0ee27ed0fdae650f9bb60784) 的 README 写明 MIT，集成前再核查包括 PyMuPDF 2.3 在内的依赖条款。[Moqian](https://github.com/zhaoxuejie/moqian-fin-lens/tree/fb65c0ca2934401c9ba45205c18f21da43646d2b) 采用 MIT，本次用 pypdfium2 5.16.0 与 pdfplumber 0.11.11。[Docling Parse](https://github.com/docling-project/docling-parse) 7.29.1 先按相差不超过两个坐标单位的基线拼行，再用本地规则。直接输入原始片段只命中 1 份。未测试完整神经网络表格模型或 OCR。

各工具做的工作量不同。本地和 Docling 读前 20 页，A-Share Financials 解析全文，Moqian 构建完整看板数据。取前四份，每次新建进程，按表格顺序，三次合计耗时分别为 0.26/0.23/0.25、10.14/7.44/7.12、5.46/3.49/3.56、19.99/17.57/18.31 秒。包含首次导入，不计归档读取和准备时间。内存取工作进程与子进程两者中较大的驻留峰值。四个低优先级任务和采集程序共用四核，不能直接外推。

在归档盘新建私有实验目录 R，H 指向原件归档，Q 指向含 registry.csv 和 extended.jsonl 的固定快照，PYTHONPATH 指向项目根目录。导出四个变量，将对照脚本复制到 R。两套固定版本源码按仓库名放入 R，依赖装入系统 Python 创建的 env 虚拟环境，local_rules.py 只保留本地 revenue 函数、常量和标准库导入。沙箱依赖 bubblewrap 和本次 Linux 的 /usr 布局。仅挂载运行环境、对照程序与候选源码，断网后逐份传入核验指纹的原件。无需启动第三方服务。在 R 内分别运行 bash batch.sh，参数依次为 local、ashare、moqian、docling。R 内的 STOP 文件会在批次间暂停处理。

在 R/checked.txt 按样本顺序逐行记录复核值。用空格分隔代码、财年、PDF 页码、人民币元金额及可选精度（默认为 0.01 元）。在项目根目录执行：

```sh
python -m src.quant_alternative_data parser-benchmark "$Q" "$R"
```

只统计已完成批次，交集按指纹顺序逐行核对。其余 1,854 份没有全量人工参照，按分和本地结果比较时可能包含舍入差异。finish.sh 可在限时内更新私有状态文件，不自动发布。

## 用 Tushare 核对当期营收

先由 quant-market-data-platform 的 `verify_observation` 校验私有快照（本次为 2026-11-21，平台版本 e952518）。从所有非空 income 分片按样本六位代码和财年末 1231 筛选，保留全部版本和交易所后缀。将 [利润表](https://tushare.pro/document/2?doc_id=33) 的 ts_code、ann_date、f_ann_date、end_date、report_type、update_flag、revenue、total_revenue 原样导出到私有 CSV。保留来源快照和导出时间，勿提交数据。

```sh
python -m src.quant_alternative_data income-check "$Q" "$R" "$R/income.csv" --precision "$R/precision.csv"
```

首次省略可选参数。对照原文后可用 sha256,page,step 记录摘要页精度。千元和万元各显示两位小数时分别填 10 和 100 元。只对本地摘要计算舍入标记。1,900 份中的 6 份多版本文件继续隔离。candidates 统计固定快照，common_tools 和 leads 只统计四套工具都完成的批次。

按分比较人民币金额。type1 和 type5 分别表示只命中合并表或只命中调整前合并表，both 表示两者都命中。comparative_only 仅命中后期比较数。flags 可重叠，分别检查同一命中行的公告日或实际公告日与 PDF 网址日期、更新标记，以及同年合并表金额冲突。日期不代表可交易时刻。不同交易所出现相同代码时暂停判断。rounded 和 total_only 仍计入 different。

本地 879 份中，863 份金额及实际公告日吻合，另 15 份按摘要精度吻合。[丽珠集团第 13 页](https://static.cninfo.com.cn/finalpage/2022-03-29/1212709566.PDF#page=13)按千元列报。余下 1 份[爱施德第 8 页](https://static.cninfo.com.cn/finalpage/2025-04-22/1223187822.PDF#page=8)明确采用[第 84 页营业总收入](https://static.cninfo.com.cn/finalpage/2025-04-22/1223187822.PDF#page=84)。保留摘要口径，禁止自动替换。这些数字只说明来源间的一致程度。

前 290 份中，两套工具一致的 117 条新增线索有 116 条与快照金额及实际公告日吻合。另一条来自[国联股份第 94 页](https://static.cninfo.com.cn/finalpage/2024-04-29/1219891507.PDF#page=94)，合并金额跨行。两套工具都返回了[第 96 页母公司金额](https://static.cninfo.com.cn/finalpage/2024-04-29/1219891507.PDF#page=96)，可用[第 11 页摘要](https://static.cninfo.com.cn/finalpage/2024-04-29/1219891507.PDF#page=11)复核。review_leads 列出实际公告日或金额不符、合并表冲突、命中调整前版本的线索。页码来自解析器，仍需核对。输出仅供私下复核，未列出的线索也不自动入库。

## 全部 1,894 份和三张报表的核对

2026 年 12 月 25 日，用 `5c26d74` 的核对程序复查所有批次，两份校验清单均通过。879 份本地候选之外，新增 772 条线索，另 243 份仍待解析或复核。772 条中，770 条金额和实际公告日同时吻合。国联股份金额有误。[创世纪 2021 年报](https://static.cninfo.com.cn/finalpage/2022-03-07/1212522867.PDF#page=110)金额相符，但网址日期 2022-03-07 与原披露记录的 2022-02-19 不同。需核查公告版本链，不能据此推断首次可用时间。匹配记录中也可能有多个版本。

复用同一组原件和 Moqian 环境，在新私有目录 S 内运行 `bash batch.sh statements`。保持 Q、H、PYTHONPATH 不变。按上文导出三份 CSV，均保留前六列标识及版本字段。income.csv 加 n_income（含少数股东损益）、rd_exp（研发费用），balancesheet.csv 加 total_assets、total_liab，cashflow.csv 加 n_cashflow_act。缺值和零分开，研发费用不能替代研发投入总额。

```sh
python -m src.quant_alternative_data statement-check "$Q" "$S"
```

首批 40 份中，净利润、研发费用、资产、负债、经营现金流净额分别有 31、31、34、34、35 份金额和实际公告日吻合。200 个字段中有 8 个金额差异、12 个缺值，3 份报表定位失败影响 15 个字段。review 还包括无页码、合并表冲突和调整前命中项。仅计入完整批次，结果和清单留在私有目录。
