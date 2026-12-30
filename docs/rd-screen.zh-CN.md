# 读研发项目，会漏掉哪些公司？

[English](rd-screen.md) · [切换四种读法](rd-screen.html#zh) · [最初的 100 份](pilot.zh-CN.md) · [年报覆盖](research-panel.zh-CN.md)

用深市常见的表头筛选年报，2021 至 2025 财年能找到 5,249 份，深市占 5,240 份。要是只用这些报告做研究，还没给项目打分，沪市就几乎被筛完了。找不到表时先保留缺失。要研究研发投入和销售增长，可以另看[费用率的十年检验](decade.html?study=rd#zh)。

用同一套分数选股，加表头要求后，[2024 财年](rd-selection.html?year=2024#zh)的 221 个名额换掉了 110 个。[查看名单怎么选](rd-selection.zh-CN.md)。

## 同一个问题，写法相差多远？

证监会[2021 年的年报准则](https://www.csrc.gov.cn/csrc/c101864/c6df1268b5b294448bdec7e010d880a01/content.shtml)要求企业交代主要研发项目的目的、进展和目标。[2025 年修订版](https://www.csrc.gov.cn/csrc/c101954/c7547588/content.shtml)也涉及这些内容。准则无法告诉我们，提取文字后哪些词会挨着出现。凭表头还无法判断企业为什么这样排版，或是披露是否合规。

| 2021 至 2025 财年，剔除最初 20 家公司 | 可读 | 提到研发费用 | 完整表头 | 原有读法 | 兼看两种表头 |
|---|---:|---:|---:|---:|---:|
| 深市主板 · 00 | 4,329 | 4,221 | 2,674 | 3,670 | 3,670 |
| 创业板 · 30 | 1,644 | 1,644 | 1,135 | 1,570 | 1,570 |
| 沪市主板 · 60 | 3,159 | 2,929 | 3 | 9 | 9 |
| 科创板 · 68 | 531 | 531 | 0 | 0 | 70 |

531 份科创板年报都提到了研发费用。多认一种表头，能多找到 70 份报告。有些表格下面可能没有项目，有些公司可能把项目写在正文里。样本也会变。沪市 2024 财年有 938 份可读年报，2025 财年只有 87 份，逐年比较要同时看分母。

* 同行同年。 每个行业每年在沪深两边各有至少 5 份可读年报才纳入。127 组等权，深市 1,512 份，沪市 1,216 份。原有读法在深市平均能找到 87.6%，沪市为零。多看一种表头，沪市升到 3.6%。按股票代码和交易所匹配财年末唯一有效的申万 2021 三级行业，生效日计入，结束日不计。事后整理的历史记录覆盖 333 个行业。全样本有 98 份没配到行业，只在这一步剔除。
* 连续两年的同一批公司。 深市 806 个代码在 2020 和 2021 财年都有可读年报，原有读法从零份升到 682 份。沪市 658 个代码从零份升到 1 份。再要求统一社会信用代码相同，深市只剩 61 家，从零份升到 42 份。沪市剩 17 家，两年都没找到。[程序核对前 25 页](../src/quant_alternative_data/evaluation/revenue_rows.py)，要求出现股票代码，排除代码冲突、登记号无效或不唯一的情况。12,628 份可读报告里只有 3,714 份通过登记号检查。股票代码相同，经营主体仍可能有变化。
* 连续五年。 在深市另有 702 个代码能读齐 2021 至 2025 财年年报，其中 567 个每年都能找到。再核对登记号，剩下 59 家，其中 39 家每年都能找到。沪市能读齐五年的 87 个代码中，没有一个能连续五年找到，且只有一个能配齐登记号。最初 100 份年报里能找到 95 份，那是按份数统计的。跟踪同一家公司的研发项目，还得看每年能不能接得上。

## 两套程序查了什么？

2026 年 12 月 29 日（UTC）在读这批文本前记下[原方案、补充规则和文件指纹](../artifacts/studies/rd-coverage.json)。此前已看过最初的试验和其他档案研究。这次只研究已有档案里的筛选偏差。[原盲审协议](cn1.zh-CN.md)和预留的 10 家公司单独管理，打开报告前先排除。

12,642 份文件的哈希都不同。其中 3 个公司年度各有两个版本，6 份全部另存记录。其余 12,636 份逐一保留文件指纹、公告编号、代码、财年和来源批次。先分出最初的 100 份，再分出同一批公司其他年份的 62 份，还剩 12,474 份。6 份只有空白，2 份超时。有一份去空白后不足 1,000 字符，保留。6 份空白报告共 1,259 页，每页都有长宽至少 500 像素的图片，换 PDFium 也没读到文字。把单次时限放宽到 180 秒，另读出了原先超时的两份，均未定位到表。主分析和抽查名单仍按第一次结果计算。

[Java](../src/java/src/main/java/filings/cn/RdHeadings.java) 和 [Python](../src/quant_alternative_data/evaluation/rd_text.py) 对 12,634 份排版文本的判断相同，含 6 份空白。两边都用 Poppler 读出的文字，核对范围是查找条件和物理页码。若提取时就漏了字，两套程序可能一起漏掉。

1. 去掉空白，单列含「研发费用」的报告，金额留空也算。另找完整表头「主要研发项目名称项目目的项目进展」，这条旧规则允许跨页。
2. 原有读法还接受同页的另一种写法。在「项目目的」或「研发目的」前后各 40 个字符的范围内，同时出现「主要研发」和「拟达到」。最初 100 份中，完整表头找到 73 份，同页规则找到 93 份，合并去重后 95 份。
3. 参考[科创板年报第 47 页](https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2024-04-27/688271_20240427_OSWY.pdf#page=47)再补一种写法。「项目名称」之后同页 120 个字符内，要求出现「技术水平」「具体应用前景」，还要有「进展」或「阶段性成果」。每份报告只计一次。合并所有财年，原有读法在另外 12,466 份可读报告中找到 5,249 份，多看一种表头后为 5,329 份。去掉参考公司的报告，分别是 12,463 份里的 5,249 和 5,327 份。共有 11,723 份提到研发费用，其中 6,398 份两种表头都没找到。

## 怎么抽查？

按交易所、期间（2015 至 2020 财年、2021 至 2025 财年）和原有读法是否找到候选表分组。每组最多取 12 份。把 ASCII 字符串 `filing-atlas-rd-v1`、一个换行符 LF 和原文件的小写哈希拼起来，计算 SHA-256，从小到大取样，不重复。四个未命中组各取 12 份。早期没有命中，后期深市取 12 份，沪市 9 份全取。审阅表另排顺序，隐藏程序判断。共 69 份、15,210 页。这批材料用来复查开发样本，原盲审照旧。

审阅者逐页查看。表里至少有一行点名具体研发项目，并交代目标或进展，就填 `table`，在 `witness` 写明依据。看完一页确认没有才填 `absent`。难辨认、有分歧的页面先留待复核，所有页都要有结论。一份报告任一页符合条件就算有表。精确率看程序选中的报告里多少真的有表，召回率看真有表的报告里多少被程序选中。即便找对报告，仍要另查页码。逐页判断和文件路径只放在私有目录。

每组以总份数除以抽到的份数作为权重。先把有表且被选中、有表却没被选中的份数分别加权求和，再算两个比例。[计分程序](../src/quant_alternative_data/evaluation/rd_review.py)用整数计算有限总体不放回抽样的超几何分布，反推每组有表的份数区间。每侧尾部概率取 0.025 除以未全取的组数。合计各组上下限，计算召回率时，分子和漏掉的份数取相反一端。假设组内随机抽样、人工标注准确，按 [Bonferroni 方法](https://www.itl.nist.gov/div898/handbook/prc/section4/prc473.htm)得到至少 95% 的同时覆盖率。分母为零时不报点估计。区间不涵盖标注错误和档案取样偏差。目前还没有人工复核结果。

## 沿着表格线，能读到项目吗？

原有读法选中的 21 份年报里，[另一套程序](../src/quant_alternative_data/evaluation/rd_grid.py)读出了 11 份的项目行，每份至少有一页和原来的定位相同。未选中的 48 份里，又读出了 8 份。两边意见不同的 18 份尤其需要翻原文。两边意见相同，也可能一起读错。

| 交易所 | 财年 | 原有读法 | 抽查份数 | 读到项目行 | 没读到 |
| --- | --- | --- | ---: | ---: | ---: |
| 深市 | 2021 至 2025 | 选中 | 12 | 7 | 5 |
| 沪市 | 2021 至 2025 | 选中 | 9 | 4 | 5 |
| 深市 | 2021 至 2025 | 未选中 | 12 | 1 | 11 |
| 沪市 | 2021 至 2025 | 未选中 | 12 | 4 | 8 |
| 深市 | 2015 至 2020 | 未选中 | 12 | 2 | 10 |
| 沪市 | 2015 至 2020 | 未选中 | 12 | 1 | 11 |

看过总体覆盖情况后，我们在第二次读取前[固定复查方案和输入](../artifacts/studies/rd-pages.json)。程序只收到 PDF 和总页数，看不到原有读法的结果和审阅表。PDFium 读过 15,210 页，其中 24 页没读出文字，14,896 页不满足项目关键词条件。余下 290 页交给 pdfplumber 按默认设置找表格线。5 页没找到表格，259 页没读到符合条件的行，26 页找到了，分布在 19 份报告里。程序全部正常结束。末组没找到项目行的报告中，2 份至少有一页没读出文字。

同一页需提到研发或在研，表头至少有三个独立单元格，下方同一行要有项目名称或内容，还要写明目标或进展。跳过合计行和常见的募资、投资表头。表格线断开、表格跨页或改用正文描述，都可能漏掉项目。如果同一页还写了别的项目，也可能误选。沪市后五年多找到的 4 份里，新增的表头读法只在 1 份里指向同一页。保留原有读法的抽样分组。

各组抽取比例不同。按原来的权重估计，原有读法选中的报告里，沿表格线能读到项目行的占 58.3%（95% 同时区间为 20.9% 至 89.5%）。反过来，在沿表格线读到项目行的报告里，原有读法能选中 64.4%（19.5% 至 94.9%）。分母都按程序实际输出统计，部分页面没读全的也保留。区间只反映上述抽样假设下的不确定性。要知道有多少真实的项目表被漏掉，仍需人工复核。

## 六份扫描件有什么线索？

2026 年 12 月 30 日（UTC）完成图片识别。1,259 页全部读出文字，没有超时或引擎报错。去掉空白后，8 页不足 40 字。六份报告里，5 份读到「研发费用」，3 份读到固定表头，按原有联合规则能找到 4 份，新增表头没有找到。即使一页读出了很多字，也可能有错字或串列。六份仍留在首轮空白记录里，不放进图表、69 份抽样或人工计分表。

## 离线复算

使用[年报档案](research-panel.zh-CN.md)、[讨论章节的排版文本](discussion.zh-CN.md)、[收入对照](revenue-pairs.zh-CN.md)和[行业快照](gross-profit.zh-CN.md)。以下目录都用绝对路径。`ARCHIVE` 是归档根目录，`BATCH` 是合并清单与核验表所在目录，`SAVED` 是旧排版批次目录，`LINKED` 是收入对照目录，`MISSING` 是另读的 1,186 份报告所在批次。沿用行业研究的 `REFERENCE` 和 `SNAPSHOTS` 清单。在 Git 外新建空目录 `OUT`。核验环境为 Python 3.14.10、DuckDB 1.4.3、python-stdnum 2.2、Poppler 26.12.0 和 Java 21。

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
python -B -m src.quant_alternative_data holdout draw
python -B -m src.quant_alternative_data rd-coverage subset \
  "$ARCHIVE" "$BATCH" "$SAVED" "$LINKED" "$OUT/requests"
python -B -m src.quant_alternative_data rd-coverage manifests \
  "$ARCHIVE" "$BATCH" "$SAVED" "$LINKED" "$MISSING" "$OUT/input"
mkdir "$OUT/java"
for part in saved linked missing
do
  case "$part" in
    saved) dir="$SAVED/layout" ;;
    linked) dir="$LINKED/fresh/layout" ;;
    missing) dir="$MISSING/layout" ;;
  esac
  java -Xmx768m -jar src/java/target/filing-audit.jar cn-statements \
    "$OUT/input/$part.csv" "$dir" --rd-headings > "$OUT/java/$part-read.csv" || exit 1
done
python -B -m src.quant_alternative_data rd-coverage verify \
  "$ARCHIVE" "$BATCH" "$SAVED" "$LINKED" "$MISSING" "$OUT/java" "$OUT/checked"
python -B -m src.quant_alternative_data rd-coverage report \
  "$ARCHIVE" "$BATCH" "$SAVED" "$LINKED" "$MISSING" "$OUT/checked" \
  "$REFERENCE" "$SNAPSHOTS" "$OUT/report"
python -B -m src.quant_alternative_data rd-coverage counts "$OUT/report/counts.json" \
  > "$OUT/chart.mjs"
cmp docs/rd-screen-data.mjs "$OUT/chart.mjs"
```

三批分别有 11,449、1、1,186 份，最后一批含两份此前超时的报告。原回执含执行时间。若重新对补读清单运行 [layout-batch](../src/quant_alternative_data/evaluation/layout_batch.py)，要另存清单，逐一核对哈希、页数和失败记录。验证期间在输出目录放入 `STOP` 即可在文件之间暂停。保留未完成的输出，重新验证时用新目录。全部页面核对完再运行 `python -B -m src.quant_alternative_data rd-coverage score "$OUT/report/sample.json" "$ADJUDICATED"`。空白表无法计分。

### 在同一批原件上复读

在 Linux 下，前两条命令核验 `CHECK` 中已有的回执。若要从 PDF 重读，先在 Git 外准备好私有目录 `NEW`，运行后两条命令。[复算程序](../src/quant_alternative_data/evaluation/rd_pages.py)重新核对抽样、预留名单、抽中文件的内容、每页回执和汇总指纹。版本对不上就停止核验，保留结果查找差异。

隔离进程需要 bubblewrap 和可信的专用 Python 环境 `READER`，其中安装 pypdfium2 5.16.0、pdfplumber 0.11.11、pdfminer.six 20260107 和 Pillow 13.0.0。[图片识别程序](../src/quant_alternative_data/evaluation/rd_ocr.py)使用已核对指纹的 Tesseract 5.5.6 可执行文件，`LANGUAGE_FILE` 指向本地保存的 [chi_sim.traineddata](https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/87416418657359cb625c412a48b6e1d6d41c29bd/chi_sim.traineddata)。工作进程只从标准输入接收单份 PDF，无法访问档案或网络。用灰度图，最高 200 dpi，长边约 3,200 像素封顶。引擎参数为 1，页面分割模式为 3，单线程，每页最多等 55 秒。空白或失败页面两边的词不拼接。

```sh
python -B -m src.quant_alternative_data rd-pages grids "$ARCHIVE" "$OUT/report" "$CHECK/grids"
python -B -m src.quant_alternative_data rd-pages ocr "$ARCHIVE" "$OUT/report" "$CHECK/ocr"

python -B -m src.quant_alternative_data rd-pages grids "$ARCHIVE" "$OUT/report" "$NEW/grids" \
  --runtime "$READER"
python -B -m src.quant_alternative_data rd-pages ocr "$ARCHIVE" "$OUT/report" "$NEW/ocr" \
  --runtime "$READER" --chinese "$LANGUAGE_FILE"
```

在回执目录或上一级放入 `STOP`，程序会在下一份报告或下一批图片前暂停，每批至多三页。移走后在原生成命令上加 `--resume` 继续。首次运行的内嵌脚本与整理后的程序各有固定指纹，两批回执分开存放。除脚本指纹外，其余字段的汇总哈希必须一致。[统计程序](../src/quant_alternative_data/evaluation/rd_grid_counts.py)不填写人工审阅表。
