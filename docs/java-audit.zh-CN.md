# 用 Java 核对年报原件

[English](java-audit.md) · [运行示例](getting-started.zh-CN.md) · [本地归档](local-archive.zh-CN.md)

这个离线工具能核对巨潮 PDF 指纹，也能按原始申报编号提取美股年报数字。第一次练习直接跑测试就行，不用下载年报。

想练习给公司排名和处理缺失结果，可以运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=WindowAuditTest test`。[练习题](../src/java/src/test/java/filings/rd/WindowAuditTest.java)使用合成数据。[两地研发研究](rd-markets.zh-CN.md)用 `rd-window` 独立核对分组、中位数和相关系数。

## 配对只查到一家怎么办？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=ProfitSpreadsTest test`。[练习](../src/java/src/test/java/filings/model/ProfitSpreadsTest.java)检查四舍五入前的亏损和正好达到门槛的情况。[ProfitSpreads](../src/java/src/main/java/filings/model/ProfitSpreads.java) 复用原来的盈利配对。先用九格计数复算[美股上下限](profit-spreads.zh-CN.md)，再看如何用私有底稿核对。

## 为什么补回两条结果，可能只够多判断一对？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=PairGapsTest,SubmissionLinksTest test`。从 `oneNewMemberDoesNotNecessarilyGiveANewPair` 跟到 [PairGaps](../src/java/src/main/java/filings/us/PairGaps.java)。先查两家各自的日期和金额，再统计[美股配对](us-pair-gaps.zh-CN.md)。原来的现金流研究仍查到 5 月底。

## 哪两家公司应该配在一起？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=ProfitPairsTest test`。四家公司的分数是 0、3、4、7，允许相差三分。先配 3 和 4 就会少一对。单步看[程序怎样保留后面两种最优结果](../src/java/src/main/java/filings/model/ProfitPairs.java)，再只改现金流，对比[配对和胜负指纹](profit-pairs.zh-CN.md)。只有后者可能变化。

## 联合申报何时影响预测？

用 Java 21 运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=SubmissionLinksTest,JointReportsTest test`。[五家公司的例子](../src/java/src/test/java/filings/cash/JointReportsTest.java)里，一家公司恰好在核对结果的截止日联合申报。五个预测都保留，能查结果的只剩四家，整个行业都无法评分。再对照[真实申报](sec-joint.zh-CN.md)。

## 复核能找到多少份更正？

用 Java 21 运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=JapanReviewsTest test`。在[测试](../src/java/src/test/java/filings/jp/JapanReviewsTest.java)里试着把更正日从 6 月 30 日改到次日。再看两个概率相等的分数怎么分最后一个名额，对照 [2023 年的例子](jp-reviews.html?year=2023#zh)。[复算全部样本](jp-reviews.zh-CN.md)还需要本地年报目录。

## 最后一个名额给谁？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=VenueSelectionTest,SelectionAuditTest test`，不需要年报。先看[同分时怎么分](../src/java/src/test/java/filings/model/VenueSelectionTest.java)，再看[各行业的沪深名额](../src/java/src/main/java/filings/model/VenueSelection.java)。[完整复算](rd-selection.zh-CN.md)要用两份私有快照。先核对名单和计算结果，再发布年度汇总。

## 换页时哪些词还能连在一起？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=RdHeadingsTest,StatementAuditTest test`。打开 [RdHeadings](../src/java/src/main/java/filings/cn/RdHeadings.java)，先看完整表头怎样跨页匹配，再看同页的 40 字符边界。部分汉字占两个 Java `char`，但计算距离时只算一次。[档案核验](rd-screen.zh-CN.md)逐份与 Python 对照。

## 年报能赶上收盘吗？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=JapanWindowTest,JapanStatementsTest test`，看[日本研究](jp-ledger.zh-CN.md)。[JapanWindow](../src/java/src/main/java/filings/jp/JapanWindow.java) 用 Jackson 逐条读目录，按原申报编号匹配更正，再比较日期算法。[JapanStatements](../src/java/src/main/java/filings/jp/JapanStatements.java) 用 Java XML 接口读取已核验的试读压缩包。可以试试重复申报、改结账日，以及同一项出现两个不同的金额。

## 两份名单都没选中的公司，也能改变结论吗？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=ProfitRanksTest test`。从[并列入选和次年结果缺失的例子](../src/java/src/test/java/filings/model/ProfitRanksTest.java)开始。在 [ProfitRanks](../src/java/src/main/java/filings/model/ProfitRanks.java) 里跟着分数权重往下读，看看 `extreme` 每一步有哪些选择。对同一批排名，比较动态规划和[逐对计算](profit-ranks.zh-CN.md)的结果。

## 哪一行能确认这是年报金额？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=KoreaAnnualTest test`。先看[第四季度压缩包](../src/java/src/main/java/filings/kr/DartArchive.java)，再看[科目读取](../src/java/src/main/java/filings/kr/DartRows.java)和[同年同公司核对](../src/java/src/main/java/filings/kr/DartYear.java)。[例子](../src/java/src/test/java/filings/kr/KoreaAnnualTest.java)里有一次重复值相同，有一次不同。先筛类型再合并金额。现金流缺失时，仍可用合格的利润和资产核对上一年预测。见[档案复算](kr-annual.zh-CN.md)。

## 公司第二年改了名，第一年的预测会变吗？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=KoreaCashTest test`。从[模拟年报](../src/java/src/test/java/filings/kr/KoreaCashTest.java)入手，跟着 [KoreaCash](../src/java/src/main/java/filings/kr/KoreaCash.java) 筛选同行、计算并列名次，再逐年训练。有一道题把次年的公司名改了。第一年的名单没变，要求同名能给 39 家评分，只要求同代码能给 40 家评分。另一道题让往年的利润全都一样。即使最后一年的排名相关系数是 1，模型从以前的数据里也学不到这层关系。有本地档案可按[离线步骤](kr-cash.zh-CN.md)复算。

## 哪一行成本可以拿来算毛利？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=BusinessNoteTest,StatementAuditTest test`。[测试年报](../src/java/src/test/java/filings/cn/BusinessNoteTest.java)里同时有营业总成本和营业成本。跟着 [BusinessNote](../src/java/src/main/java/filings/cn/BusinessNote.java)，从合并报表的章节标题读到每一行的四个金额。在本地测试样例里试着改动上期成本的一位数字，看看程序在哪一步停下来。[毛利研究](gross-profit.zh-CN.md)展示了怎么运行 `cn-statements … --business-note`，再用 PDFBox 读同一份原件。

## 从 SEC 压缩包到六次年度检验

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=BulkFactsTest,CashForecastTest test`。先看 [BulkFacts](../src/java/src/main/java/filings/us/BulkFacts.java) 怎样核对整份压缩包，再看 [SecPanel](../src/java/src/main/java/filings/us/SecPanel.java) 在缺年报时怎样保留一行。一个虚构的发行人为什么能得到十行结果，却没有一次预测评分？在[复算说明](sec-cash.zh-CN.md)里对照 `us-sec … --bulk-cash` 和 `cash-forecast … --us-only` 各自做了哪一步。

## 一次会计变更，为什么会影响两次比较？

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=InventoryAuditTest test`。在 [InventoryAudit](../src/java/src/main/java/filings/inventory/InventoryAudit.java) 里沿着政策变更前后各查一份年报。改用平均库存时，为什么还要多查一年？用 Python [独立复算 40 份报告](inventory.zh-CN.md)。

## 先定公司，再看退出价

读 [CashPricesTest](../src/java/src/test/java/filings/cash/CashPricesTest.java)。有个例子里所有退出价都缺，两组仍然各有六家公司。这时有报价公司的平均值该显示什么？运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=CashPricesTest,CashForecastTest test`，再试试[另一套合成检查](cash-prices.zh-CN.md)。

## 从报表读到预测误差

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=CashForecastTest,SecPanelTest test`。先看 [CashEntry](../src/java/src/main/java/filings/cash/CashEntry.java) 如何处理金额，再看 [CashForecast](../src/java/src/main/java/filings/cash/CashForecast.java) 何时能用哪些记录，最后看 [RankRidge](../src/java/src/main/java/filings/model/RankRidge.java) 怎么计算。试试 29 条和 30 条配对记录的差别。少一个次年结果，当年的输入排名必须保持不变。[独立复算方法](cash-forecast.zh-CN.md)。

## 跟着两张报表看一笔钱

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=CashAccountsTest test`。[测试](../src/java/src/test/java/filings/cash/CashAccountsTest.java)覆盖负调整、相邻年度之差和超出安全范围的中间值。顺着 [CashAccounts](../src/java/src/main/java/filings/cash/CashAccounts.java) 看一笔人民币如何从小数元变成整数分。把 `java -jar src/java/target/filing-audit.jar cash-accounts artifacts/studies/cash-accounts.csv` 的输出和[网页数据](cash-accounts.mjs)相比。[查六年的原页](cash-accounts.zh-CN.md)。

## 练习给预测划定时间范围

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=SalesAuditTest test`。从[测试](../src/java/src/test/java/filings/rd/SalesAuditTest.java)读到[训练年份的选择](../src/java/src/main/java/filings/rd/LagForecast.java)。用 2024 年的资料做预测时，最后一批训练样本的基准年是 2022 年。可以在合成数据里改动一条 2023 年的结果，检查 2024 年的预测会不会变。历史样本见[复算说明](sales-control.zh-CN.md)。

## 复算研发占比，核对本地年报目录

[八家公司案例](annual-accounts.zh-CN.md)可用真实公开报表练习。[AnnualAudit](../src/java/src/main/java/filings/rd/AnnualAudit.java)用两个比值的精确中点判断哪一项解释了超过一半的涨幅。刚好各占一半时不作判断。[单元测试](../src/java/src/test/java/filings/rd/AnnualAuditTest.java)还放入了乘积会超出 Java `long` 范围的例子。运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=AnnualAuditTest,ReportWindowTest test` 即可。

另一个命令 `hk-report-window` 读取已有的 UTF-8 公告目录，全程不打开公告。每行是一个 JSON 数组，内含五个字符串。下面这条是合成例子。

```json
["00123","2024-03-31","2024-06-28","示例(00123) - [年報] 二零二三╱二零二四年報","https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0628/2024062800123_c.pdf"]
```

```sh
java -jar src/java/target/filing-audit.jar hk-report-window "$ANNOUNCEMENTS"
```

依次给出五位代码、候选结账日、公告日期、带括号内代码的标题和中文 PDF 标识。先给每条公告找出唯一的候选月末，保留同一代码和期间的全部竞争记录，提前去掉完全重复的索引行。查找窗口截至结账后第五个自然月的月底。[离线程序](../src/java/src/main/java/filings/hk/ReportWindow.java)核对路径里的两处日期、标题年份、风险字样和同一期间的记录数。历史 HTTP 地址只按字符串处理。输出含行号、期间、判定原因，以及同一代码在 t−2、t−1、t、t+1 四个年度的相同结账月是否都有候选。上面这条例子会标为候选，四年窗口不完整。

[合成测试](../src/java/src/test/java/filings/hk/ReportWindowTest.java)覆盖跨年写法、中文数字、分册、更正和日期歧义。通过初筛无法证明主体、正文、版本、合并范围或交易资格。使用受限的目录时，输入和结果都留在本地。

## 用两年报表学 Java

先读 [Filing.java](../src/java/src/main/java/filings/us/Filing.java) 里的 record 和时区转换。把测试里的接收时间从 03:59:59 UTC 往后推一秒，观察纽约日期怎样改变入选结果。再读 [CompanyFacts.java](../src/java/src/main/java/filings/us/CompanyFacts.java) 如何用 Jackson 流式读取 JSON，[Statements.java](../src/java/src/main/java/filings/us/Statements.java) 如何用 BigDecimal 区分金额相同与冲突。最后看 [SnapshotTest.java](../src/java/src/test/java/filings/us/SnapshotTest.java) 里次年利润为零的案例。试着把修订日提前一天，先猜有几家公司能配齐两年。

```sh
mvn -B -ntp -f src/java/pom.xml -Dtest=FilingTest,SecPanelTest,SnapshotTest test
```

打包后可用 `us-snapshot` 统计逐步筛选的样本量，用 `us-sec` 提取原始 10-K 的年度数字。见[美股取数与复算](us-vintages.zh-CN.md)。下文介绍巨潮 PDF 核对。

## 在仓库根目录运行

准备 JDK 21 和 Maven 3.9。第一次构建会下载依赖。打包后核对文件指纹只需要 Java 21。可选的年报页码检查还需要 Poppler。

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar --help
```

核对[开发集的 100 份年报](../artifacts/studies/filings.csv)时，把 `PDF_ROOT` 设为存放 `1212667588.pdf` 等原件的目录，把 `RESULTS` 设为 Git 仓库外单独的空目录。

```sh
java -jar src/java/target/filing-audit.jar artifacts/studies/filings.csv "$PDF_ROOT" > "$RESULTS/audit.csv"
```

只在 Linux 区分大小写的可信目录运行，核对期间不要改动文件或替换目录。工具拒绝根目录下的符号链接，只读清单列出的文件，不会下载、修复或删除文件。盲审集继续单独存放。

## 怎么看结果

每行列出股票代码、财年、公告编号、核对状态和能读到的实际指纹。退出码 0 表示全部相符。退出码 1 表示有文件缺失、内容不符（`mismatch`）、路径不安全或无法读取。退出码 2 表示输入有误或运行失败，此时不要使用部分输出。

终端会对核对通过的文件分别统计不同指纹数和公司年度数。同一家公司同一年的两个版本，可能有两个指纹。指纹相符不能证明每一页都能读，也无法说明历史披露时间或样本代表性。

## 中断后怎样只查一段？

存储设备恢复稳定，并且已经知道上次核对到哪份文件时，可以用 [panel-range](../src/java/src/main/java/filings/PanelRange.java)。先确认挂载的是原来的盘，核对期间暂停下载和其他写入，留意系统有无新增错误。这个命令只核对文件内容，无法诊断硬盘，也察觉不到系统重试后成功的传输错误。

`REGISTRY` 是可信且未改动的 CSV 清单，`PDF_ROOT` 是原件目录，`STOP` 是停止标记的路径，父目录须已存在。三个路径都用实际绝对路径。小写的 `REGISTRY_SHA256` 取自中断前留存的核对记录。这一版研究清单的指纹在[核对记录](../artifacts/studies/rd-coverage.json)的 `registry` 字段里。其他批次用各自的指纹。刚给清单现算的指纹无法证明清单没有变过。

```sh
java -jar src/java/target/filing-audit.jar panel-range \
  "$REGISTRY" "$REGISTRY_SHA256" "$PDF_ROOT" 21 30 "$STOP"
```

例子只检查第 21 至第 30 份，包括两端。表头后的第一条记录编号为 1，带换行的字段不会额外占号。程序先核对整份清单的指纹和格式，清单最多 20,000,000 字节。原件只打开指定的这一段。在指定位置放停止标记，或在清单目录或原件目录中放名为 `STOP` 的文件，程序会在两份文件之间停下。命令不写结果文件，不会常驻或自动重试。

- 只接受退出码为 0 的完整单行汇总。核对清单指纹、全表记录数、起止编号、通过份数和字节数。这只能确认指定范围。原核对表保持原样。
- 遇到第一份缺失、路径不安全、无法读取或指纹不符的文件，程序以 1 退出。中断、输入有误、输出失败等情况以 2 退出。若发生中断或系统新增设备报错，本段先不算通过，查清原因再继续。
- 只有清单指纹、归档和文件都没变时，才汇总首尾相接且不重叠的区间。拿总字节数和总份数对照原记录。研究任务需要的逐份 CSV 仍用原有的完整核对流程生成。

运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=AuditTest,PanelRangeTest test` 检查[模拟样本](../src/java/src/test/java/filings/PanelRangeTest.java)。旧的全量命令遇到单份异常仍会继续，CSV 格式保持不变。

## 换一批文件试试

准备带表头的 UTF-8 CSV。保留六位股票代码 `code`、四位财年 `year`、巨潮静态站点 finalpage 下以数字公告编号和 .PDF 或 .pdf 结尾的 `url`，以及小写的 `sha256`。其他列中只有 `path` 会被读取。没有这一列时，用公告编号加 .pdf 找文件。有这一列时，每行都要填相对路径，用 / 分隔。每段只能用英文字母、数字、下划线、连字符和点，首尾不能是点。公告编号和文件路径各自不能重复。

先看 [Registry.java](../src/java/src/main/java/filings/Registry.java) 怎么用 record 表示一条记录，怎么检查 CSV。再看 [Audit.java](../src/java/src/main/java/filings/Audit.java) 怎么分块计算指纹、用集合去重。最后试着修改 [AuditTest.java](../src/java/src/test/java/filings/AuditTest.java) 重复文件测试中的第二份文件，先猜哪些计数会变，再跑测试。

## 跟着一份缺价记录读 Java

在 [ExitWindow.java](../src/java/src/main/java/filings/exits/ExitWindow.java) 查看同一报价在买回和卖出方向的不同风险。用 `mvn -B -ntp -f src/java/pom.xml -Dtest=ExitWindowTest,ExitAuditTest test` 运行临时样例。试着让退市日期和首次新报价恰好在同一天。原有记录必须保留为空。打包后用 `cn-exits` 运行[离线复算](exit-evidence.zh-CN.md)。

[NoticeAudit.java](../src/java/src/main/java/filings/exits/NoticeAudit.java)按代码和到期日对原始分组去重。运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=NoticeAuditTest test`，在临时样例里把第二个退市日期移到到期日之后。出现这种分歧时，Java 应在输出计数前停止。再与 [Python 结果](exit-evidence.zh-CN.md)对照。

## 用 Java 读合并利润表

同页的本年数和上年数分别通过检查时，`cn-statements MANIFEST LAYOUTS --revenue-columns` 同时输出两列金额、印刷精度和依据。见[两年年报核对](revenue-pairs.zh-CN.md)。换成 `--revenue-continuations` 可以[核对相邻两页的表格](revenue-continuations.zh-CN.md)，也会多写出表头和年份所在的页码。不加选项时仍按原来七项科目输出，每个科目占一行。

对[指定的补读样本](revenue-periods.zh-CN.md)运行 `cn-statements MANIFEST LAYOUTS --revenue-periods`。[RevenuePeriods](../src/java/src/main/java/filings/cn/RevenuePeriods.java) 区分明写年份、跨页重复年份，以及完整年度标题下的「本期、上期」。原来的命令保持原输出。

从 [StatementAudit.java](../src/java/src/main/java/filings/cn/StatementAudit.java) 的版面指纹检查读到 [Heading.java](../src/java/src/main/java/filings/cn/Heading.java) 和 [Layout.java](../src/java/src/main/java/filings/cn/Layout.java)。在 [LayoutTest.java](../src/java/src/test/java/filings/cn/LayoutTest.java) 中互换集团和母公司表头，或把本年金额留空，先判断为什么该拒绝取数，再运行测试。私有输入见[复算指南](statement-recovery.zh-CN.md)。默认每份年报输出七行。加上 `--revenue-parts` 后，每份另出一行分项核对结果。参照 [RevenuePartsTest.java](../src/java/src/test/java/filings/cn/RevenuePartsTest.java)，试着把本年营业收入挪到上年列，检查 [RevenueParts.java](../src/java/src/main/java/filings/cn/RevenueParts.java) 为什么会拒绝它。两种模式退出码非零时都不要使用部分结果。

加上 `--page-readings`，由 [PageReadings.java](../src/java/src/main/java/filings/cn/PageReadings.java) 检查待查字段的补读记录。试着修改 [PageReadingsTest.java](../src/java/src/test/java/filings/cn/PageReadingsTest.java) 中标明金额单位的页码。报告只有两页时，为什么写在对页可以通过，写到第三页就会报错？命令非零退出时丢弃部分输出。

```sh
mvn -B -ntp -f src/java/pom.xml -Dtest=LayoutTest,StatementAuditTest,RevenuePartsTest,PageReadingsTest test
java -jar src/java/target/filing-audit.jar cn-statements --help
```

## 比较两年管理层讨论

按 [A7 示例](discussion.zh-CN.md)追踪章节标题、原页和相邻财年。先运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=DiscussionTest,DiscussionAuditTest test`。试着只改样例中的一个年份，比较两种文字变化值。

## 对照原页检查供货关系

先运行 `mvn -B -ntp -f src/java/pom.xml -Dtest=LinkAuditTest test`。读 [LinkAudit.java](../src/java/src/main/java/filings/LinkAudit.java) 如何匹配两份清单，再看 [LinkAuditTest.java](../src/java/src/test/java/filings/LinkAuditTest.java) 怎样模拟读取一页。试着把全角字母换成另一个字母。程序会统一全半角和空格，但找不到名称时仍会报错。

复算[行业表格](x1.zh-CN.md)需要在原件所在机器准备 Node.js 和 Poppler 的 `pdftotext`。将 `VERIFIED` 指向[已核对的开发样本清单](research-panel.zh-CN.md)所在目录，将 `ROOT` 指向该清单对应的 PDF 根目录，`NEW` 指向新建的私有输出目录。打包后执行，不下载原件。

```sh
node tests/network-citations.mjs > "$NEW/links.csv"
java -jar src/java/target/filing-audit.jar cn-links "$VERIFIED/registry.csv" "$ROOT" "$NEW/links.csv"
```

[出处清单](../tests/network-citations.mjs)每份年报一行。程序核对代码、财年、原始网址、SHA-256 和实际文件后，读取指定 PDF 页，页码从 1 开始。代码和财年的组合、文件指纹都不能重复。只打开被引用的文件。本次结果为 `files=78 links=458 context=6 missing=0`，其中六个背景词来自三页。字符串匹配不能确认语义、供货方向或签约主体。退出码 1 表示有名称未命中，按序号列出。退出码 2 表示输入、提取或输出出错。不要使用不完整结果。原页文本留在本地。
