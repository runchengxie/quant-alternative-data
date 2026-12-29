# 接上跨页的表格，结论变了多少？

[English](revenue-continuations.md) · [自己切换两种条件](reading.html?compare=000789&pages=joined#zh) · [最初的样本](revenue-pairs.zh-CN.md)

[核对年度表头](revenue-periods.zh-CN.md)又补齐了 22 对，多发现 1 对差异。下文保留跨页核对当时的结果。

接上跨页的表格，我们多读出 84 对年报。其中 5 对的 2024 年营业收入，和次年报里回列的上年数不同。把这批加进去，有差异的比例从 31 / 779（3.98%）升到 36 / 863（4.17%）。我们在 2026 年 12 月 29 日（UTC）核对了这批存档。

## 哪两项选择会影响结果？

网页上，第一项决定要不要加上两套程序读数一致的跨页表格。第二项决定核对原报时，是否排除披露日更晚的本年数。原件里的数字一直保留。

| 计入跨页结果 | 后来出现不同金额时剔除原报 | 两份都读全 | 逐步核对到披露日 | 再要求两份下载回执 |
|---|---|---:|---:|---:|
| 否 | 是 | 31 / 779 | 12 / 263 | 11 / 251 |
| 否 | 否 | 31 / 779 | 14 / 265 | 13 / 253 |
| 是 | 是 | 36 / 863 | 14 / 286 | 13 / 273 |
| 是 | 否 | 36 / 863 | 16 / 288 | 15 / 275 |

斜线前是有差异的对数，后面是通过检查的总对数。核对披露日之前，先按[原规则](revenue-pairs.zh-CN.md)检查币种、发行人、名称和上市状态。样本偏向近年仍在披露的公司。下载回执只能证明这份文件何时入库，不能证明交易系统当时就能看到它。

有 5 对在外部记录里查到了不同的 2024 年本年数，原样本占 4 对，新增样本占 1 对。按原报披露日查，5 笔都和原报一致。把同一证券后来披露的合并口径记录，按年报印刷精度和次年报里的上年数比，5 笔又都和上年数一致。4 笔日期和次年报相同，1 笔更早。只有 2 对已经通过其他检查。如果因为后来有了另一个金额就删掉原报，这两处能核实的差异也会跟着消失。

勾选日期选项后，核对每份年报的本年数时，只排除该证券披露日更晚的 1 类记录。原报当天仍须有对应记录。更早或无日期的金额冲突、同日出现不同金额、证券标识不一致，仍然拦下。次年报里的上年数要另找次年披露日的 4 类记录。光看这几笔金额无法判断变动原因。

## 为什么 102 份跨页报告只补出了 84 对？

- [一家有多个版本的公司](business-mix.zh-CN.md)单独研究。它的 3 份文件均未计入其余 949 对。
- 最初有 170 对没读全，94 对至少一份跨页，其中 8 对两份都跨页，共 102 份。[Java](../src/java/src/main/java/filings/cn/RevenueColumns.java) 先读出 83 份。补认明确的全年日期、人民币单位和页码后读出 93 份。6 份重复印了两组年份，另 3 份中间夹有未能确认的文字。即便跨页那份读出来了，另一份也可能读不全。
- 我们用 [PDFBox](https://pdfbox.apache.org/download.html) 重读了 1,662 份同页候选和这 102 份跨页原件。前者全部、后者 93 份，两套程序读出的两列金额、印刷精度、数量级和币种依据都一致。另 3 份只有第二种办法读出，6 份两套都没读出。最终这轮程序全部正常退出。
- 定规则前我们已看过 5 对，后来全部读全，其中 1 对有差异。其余 89 对中补出 79 对，其中 4 对有差异。开发过程中参考过这批表格的版式，不能拿这些数量估算遇到新年报时的准确率。最后还缺 86 对，其中 10 对涉及跨页。
- 对同一批 1,898 份版面文本，Java 原来七项科目的结果、同页两列的结果都与之前逐字节相同。第一遍的 779 对和调整栏统计保持原样。没有一对需要靠四舍五入才对得上。

跨页只接相邻两页。必须有合并报表标题、唯一一组顺序正确的本年和上年标签、金额单位及单列的营业收入。中间最多允许 12 行能识别的非空内容。Java 读存好的 Poppler 版面，[Python](../src/quant_alternative_data/evaluation/revenue_rows.py) 在相同页码范围内，从 PDFBox 提取的文本另找行列。这能核对指定页里的读数。页码本身有没有选错、合并范围有无变化，还需要独立人工复核。

## 如何离线复算？

先跑[初次核对](revenue-pairs.zh-CN.md)，沿用其中的 `JOB`、`SAVED`、`COLUMNS` 和 `JAR`。把那次已完成的 `NEW` 目录填到 `PREVIOUS`，原件根目录填到 `ARCHIVE`。给 `EXTRA`、`BOX`、`OUT` 分别指定 Git 之外尚未使用的私有目录，使用不含软链接的绝对路径。[输入指纹](../artifacts/studies/revenue-continuations.json)覆盖原来的 Java 扫描、初次核对和抽样、新的 Java 输出，以及全部复读结果的清单。

使用 Linux、Python 3.11 以上、Java 21、能以普通用户隔离进程的 Bubblewrap，以及按[官方 SHA-512](https://downloads.apache.org/pdfbox/3.0.8/pdfbox-app-3.0.8.jar.sha512) 核过的 PDFBox 3.0.8 独立版。把 JAR 路径填到 `PDFBOX`。把含 `java.desktop,java.logging,java.management,jdk.charsets,jdk.unsupported` 的独立 Java 21 运行目录填到 `RUNTIME`。本轮使用 Poppler 26.12.0 和独立的 Java 21 运行环境，读表时全程离线。

```sh
set -eC
umask 077
mkdir "$EXTRA"
java -Xmx620m -jar "$JAR" cn-statements "$JOB/saved.csv" "$SAVED" \
  --revenue-continuations > "$EXTRA/extra-saved.csv"
java -Xmx620m -jar "$JAR" cn-statements "$JOB/fresh.csv" "$JOB/fresh/layout" \
  --revenue-continuations > "$EXTRA/extra-fresh.csv"
python -B -m src.quant_alternative_data revenue-pages "$ARCHIVE" "$JOB" "$COLUMNS" \
  "$BOX" "$RUNTIME" "$PDFBOX"
python -B -m src.quant_alternative_data revenue-continuations "$JOB" "$COLUMNS" \
  "$PREVIOUS" "$EXTRA" "$BOX" "$OUT" > "$EXTRA/counts.mjs"
cmp "$EXTRA/counts.mjs" docs/revenue-continuations.mjs
```

[原件复读程序](../src/quant_alternative_data/evaluation/revenue_pages.py)先核对文件大小和指纹，每次只把一份原件交给隔离进程。初次尝试时，一份临时副本超出 8 MiB 限额，程序停下。我们把单份限额调到至少能放下核过大小的原件，从头完成了这一轮。需要暂停时，在 `BOX` 下新建 `STOP` 文件。程序会在下一份前停下。查清原因、移开标记后，保持输入和运行环境不变，给复读命令加上 `--resume`。完成后不能续跑。[比较程序](../src/quant_alternative_data/evaluation/revenue_continuations.py)拒收残缺或变动的清单。逐份结果留在私有目录，网页只用[汇总数](revenue-continuations.mjs)。

没有原始档案时，运行 `python -B -m unittest tests.test_revenue_pages tests.test_revenue_pairs tests.test_revenue_continuations`、`mvn -B -ntp -f src/java/pom.xml -Dtest=RevenueColumnsTest,StatementAuditTest test` 和 `node tests/revenue-sensitivity.test.mjs`。
