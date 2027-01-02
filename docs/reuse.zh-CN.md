# 研究工具复用记录

[English](reuse.md) · [十年研究](decade.zh-CN.md)

立项、进入新研究阶段、重大方法变更和刷新基准时，复查本地负责人和上游工具，记录依据再决定是否切换。没有新增定时联网任务。数据与模型权利另行核对。

## 2027 年 1 月 2 日 · Buffett in China

沿用本站目录、原生表单和[事件研究](event-study.zh-CN.md)的时间区分。复查 [AKShare](https://github.com/akfamily/akshare)（MIT，有[发布记录](https://github.com/akfamily/akshare/releases)）。行情接口不能核实合并重列与部分要约条款，27 例逐项对公告，保留两项简单算式，无新增依赖。扩到全市场前重查版本、维护与数据许可。

## 2027 年 1 月 1 日 · 猪周期

沿用[事件研究](event-study.zh-CN.md)的离线入口，分开公告日期与实际收到时间。Desk 导出要求精确时间，只有日期的预告不能冒充这类输入。用 Python 3.11+ 标准库（PSF）的 `bisect` 和 `statistics.linear_regression` 比较两种日期假设并拟合单因子模型。核查了 [statsmodels](https://github.com/statsmodels/statsmodels)（BSD-3-Clause，2027 年 1 月仍活跃）和 [QSTrader](https://github.com/mhallsmoore/qstrader)（MIT，核查时最后推送为 2024 年 6 月）。两者都不能补齐公告时刻或成交记录。本次不新增依赖，不声称能成交，不转载行情。

## 2026 年 12 月 30 日

### 另类数据工具选择

下表按 2026 年 12 月 30 日 UTC 核对。月日为 2026 年仓库最近推送，标明完整日期的除外。已试用的解析器列测试版本。† 表示尚未确认许可范围，暂只参考公开说明。代码许可不涵盖数据和模型使用权。

| 项目 | 许可与复查依据 | 取舍和下一项检查 |
|---|---|---|
| [Research Desk](https://github.com/runchengxie/research-desk) | eaedb4f | 沿用事件历史和审阅流程，先用更正与交付撤回各一例验证。 |
| [Trafilatura](https://github.com/adbar/trafilatura) · [Whisper](https://github.com/openai/whisper) | Apache-2.0 12-29 · MIT 08-31 | 只在缺正文或字幕时由上游评测，按原文核日期、否定词、数量和时间码。 |
| [OCDS](https://github.com/open-contracting/standard) | 12-09 † | 参考招标、中标、合同与执行的区分。实际交付另找证据。 |
| [EdgarTools](https://github.com/dgunning/edgartools) · [edinet-tools](https://github.com/matthelmer/edinet-tools) | MIT 6.7.0 · MIT 0.9.1 | 继续用来独立复核。美股已对齐 325,860 个字段位置，日本试读 99 套。换工具前再测联合申报和更正。 |
| [edgar-pit](https://github.com/broiisapro/edgar-pit) · [AsOf](https://github.com/RaghhavMalani/AsOf) | MIT 12-28 · MIT 08-23 | 前者小样本试用，后者参考设计。更正前后分别取数，核对主体，区分受理和实际收取时间。 |
| [OpenDartReader](https://github.com/FinanceData/OpenDartReader) · [hkex-tools](https://github.com/leofisG/hkex-tools) | MIT 12-29 · 03-03 † | 韩国先对照原件核申报类型。香港工具暂只研究检索思路。 |
| [a-share-financials](https://github.com/alicexl/a-share-financials) · [FinGLM](https://github.com/MetaGLM/FinGLM) | 09-21 † · 2024-05-08 † | 只参考功能设计。用已核原页检查跨页表格、取错列和更正稿。 |
| [FinRobot](https://github.com/AI4Finance-Foundation/FinRobot) · [FinanceToolkit](https://github.com/JerBouma/FinanceToolkit) | Apache-2.0 12-24 · MIT 12-30 | 借鉴引证和比率计算。审阅仍归 Desk，先核对平均库存与期末库存的区别。 |
| [Qlib](https://github.com/microsoft/qlib) · [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) | MIT 12-09 · Apache-2.0 12-28 | 优先试用现成回测和因子分析工具。同一批样本比较交易时点、剔除项与换手。 |
| [Open Source Asset Pricing](https://github.com/OpenSourceAP/CrossSection) · [JKP](https://github.com/bkelly-lab/jkp-data) | GPL-2.0 10-27 · MIT 12-27 | 参考分组建仓和跨市场复验方法，另核股票池、时点和数据使用条件。 |

除已注明的复核外，本轮只核对文档与维护记录，未安装替代工具。按[路线图](roadmap.zh-CN.md)先查上游覆盖。暂不扩写通用下载器、第二套采编台或回测框架。保留原始证据、可用时间和样本选择的独立检查。

### 原件核对中断

原有 Java 全量核对会继续读取，方便一次找出所有异常。[手动查一段](java-audit.zh-CN.md#中断后怎样只查一段)复用清单校验、SHA-256 读取程序和 [Apache Commons CSV 1.14.1](https://commons.apache.org/proper/commons-csv/changes.html)（[Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0)，2025 年 7 月 27 日发布），保留引号、换行和路径检查，不增加运行依赖。用 12,642 条模拟记录核对相邻两段，与一次读取同样 32 份文件的结果一致。改掉一份文件后，程序在该处停下，没有输出成功记录。

[restic 0.20.0](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency)（[BSD 两条款](https://github.com/restic/restic)）支持分段核对备份包。这项工作继续由备份程序负责。研究核对沿用原 CSV 中的文件顺序，不改备份，不额外复制归档，也不增加后台任务。

### 盈利差距和转亏率

沿用[盈利配对](profit-pairs.zh-CN.md)、Java 和 Python 的整数核对程序，以及网页的播放和表格组件。[新研究](profit-spreads.zh-CN.md)使用 Java 21 的 `Math.clamp` 和 Python 标准库。[NumPy clip](https://numpy.org/doc/stable/reference/generated/numpy.clip.html)（[BSD 三条款](https://github.com/numpy/numpy/blob/main/LICENSE.txt)，[11 月 15 日发布 2.5.5，12 月 28 日发布 2.6.0](https://github.com/numpy/numpy/releases)）仅用于复核。[测试](../tests/profit_spread_reference.py)用本机已有的 2.5.5 对照 300 组合成数据和两组共 36 行公开年度亏损差距与范围，结果一致。整份底稿的可选复算仍待核对。

[SciPy 1.18 winsorize](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mstats.winsorize.html)（[BSD 三条款](https://github.com/scipy/scipy/blob/main/LICENSE.txt)，[发布记录](https://github.com/scipy/scipy/releases)）按分位数截取。这里固定每百元资产的差距上限。保留现有运行依赖和核对过的输入。若要估计同一家公司跨年重复时的抽样误差，再复查统计工具。

### 美股配对缺结果

为[核对 5 月和 8 月的差别](us-pair-gaps.zh-CN.md)，复查了[美国证监会的归档格式](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)、[EdgarTools](https://github.com/dgunning/edgartools) 和 [Arelle](https://github.com/Arelle/Arelle)。沿用下文评估。保留本地 Java 归档读取程序，另用 MIT 许可的 EdgarTools 6.7.0 独立读取同一批 Companyfacts。两轮都核对了 3,236 条公司年度记录，六年明细指纹一致。申报日和受理日须分别核实。两套程序都无法根据通知数量判断公司继承关系和涉及的具体证券。Arelle（Apache-2.0，12 月 17 日发布 2.49.0）留给原始报表上下文复核。本次没新增下载或依赖。

### 盈利相近的同行

[同行配对](profit-pairs.zh-CN.md)沿用行业排名的私有输入、筛选条件和 CSV 读取程序，复用已有的复核、播放和表格组件。[NetworkX 3.7](https://networkx.org/documentation/stable/release/release_3.7.html)（[BSD 三条款](https://github.com/networkx/networkx/blob/main/LICENSE.txt)）提供[先最大化配对数、再最小化总距离的算法](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.matching.min_weight_matching.html)，用作[独立对照](../tests/profit_pair_reference.py)。1,200 组合成整数输入的配对数量和距离总和都一致。并列时的顺序另用小样本穷举检查。

[JGraphT](https://github.com/jgrapht/jgrapht)（EPL-2.0 或 LGPL-2.1，2026 年 4 月发布过版本）也能[处理通用带权图](https://jgrapht.org/javadoc/org.jgrapht.core/org/jgrapht/alg/matching/blossom/v5/KolmogorovWeightedMatching.html)。这里只按一项排序，并列时有固定顺序，可以省掉构造全部边和新增运行依赖的开销。以后要按多项配对或任意禁止某些组合，先重查通用算法。这里的反超率不涉及价格，因子收益工具无法核对。

### 韩国年报标注

[英文批量档案](https://engopendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do)可能因更正而变化。[官方接口说明](https://engopendart.fss.or.kr/guide/detail.do?apiGrpCd=DE003&apiId=AE00034)用 11011 区分年报和季报，不能从文件名补出这个字段。沿用 12 月 29 日的客户端比较。[opendart-reader](https://github.com/aaron-jang/opendart-reader)（MIT，32 次提交）用于请求接口。[DartLab](https://github.com/eddmpython/dartlab)（Apache-2.0，复查时 7,795 次提交）能对齐不同年份、市场的科目和主题，以后扩展跨市场比较时再看。

[这次核对](kr-annual.zh-CN.md)要在对齐科目前保留重复行、原始报表类型和缺失金额。用 Python 读压缩包目录，用 Java 21 独立顺序读压缩包。复用 Jackson、韩国预测模型和共用的名单校验程序。同一批 40 个文件在两边核对一致，无需新增下载和依赖。

### 美股年报共用编号

[Barth、Cram 和 Nelson（2001）](https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows)研究的应计项目更多。[这次比较](sec-joint.zh-CN.md)保留原来的三项营运资金，只变动训练和评分的公司名单。[SEC 2026 年 11 月指南第 130 页](https://www.sec.gov/files/edgar/filer-information/specifications/xbrl-guide-2026-11-20.pdf#page=130)解释了怎样标明金额所属的实体。[财报数据集](https://www.sec.gov/data/financial-statements/aqfs.pdf#page=6)里的其他申报人名单可能被截短。沿用本地完整申报目录，保留申报日和受理时间，原研究的编号都能查到，无需补下载。

保留 [EdgarTools](https://github.com/dgunning/edgartools) 6.7.0 核对过的 325,860 个字段位置（MIT，复查时 4,933 次提交）。[Arelle](https://github.com/Arelle/Arelle)（Apache-2.0，11,108 次提交）适合日后查原报里金额对应的实体。汇总时丢掉的维度，换解析器也补不回来。用 Python 标准库 zipfile 和已有的 Java ZIP、Jackson 读完整目录。两套现金流模型继续在同一份输入上核对名单和误差，不加依赖。

### 日本年报复核顺序

[Bryant-Kutcher、Peng 和 Weber（2013）](https://doi.org/10.1016/j.jaccpubpol.2013.08.003)研究的是美国缩短申报期限及报表重述。[日本这次](jp-reviews.zh-CN.md)看同一公司今年比去年晚交多久，后续更正可能只涉及文字。继续使用 EDINET 目录、Java 窗口核对和 [edinet-tools](https://github.com/matthelmer/edinet-tools) 0.9.1 试读（MIT，查阅时有 289 次提交）。只看目录，换解析工具也无法确定两处冲突的报告期起点。两份都没进入样本。

我们用本机已有的 [scikit-learn](https://github.com/scikit-learn/scikit-learn) 1.9.1（BSD-3-Clause）独立核对了 50 个[概率误差](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.brier_score_loss.html)。查阅时在线文档已到 1.10.0。日常复算沿用 Python 和 Java，按日期筛选，同分时平分剩余名额，另算各种抽签结果的概率。运行时不加依赖。

### 老读者重访

我们让新版首页读取上一版专题目录，复现了目录空白的问题。[Vite](https://github.com/vitejs/vite)（MIT，查阅时已超过一万次提交）能在[构建时给资源加指纹](https://vite.dev/guide/assets.html)。现在 Pages 直接发布仓库里的网页，先在[受影响的页面](layout.zh-CN.md)上用[浏览器原生导入映射](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/script/type/importmap)，用 Node 自带工具计算版本号。如果将来需要打包，或全站的模块都要频繁更新，再评估 Vite。

### 研发表头与选股

我们在 12 月 29 日（UTC）把两套记录配起来之前查了相关研究。[Sparkline](https://www.sparklinecapital.com/post/international-intangible-value)（2024 年 4 月 16 日）把行业构成和行业内部差异分开看。[Bryzgalova、Lerner、Lettau 和 Pelger](https://doi.org/10.1093/rfs/hhae036)（2025 年 3 月刊）研究财务数据缺失与样本选择。这里把问题换成上市地点。样本、权重和结果来自本项目。保留读不出和无法核对的记录，不填估计值。

[Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) 采用 Apache-2.0，复核时有 639 次提交。它能[按组分档并限制样本损失](https://github.com/stefan-jansen/alphalens-reloaded/blob/main/src/alphalens/utils.py)，适合把信号和收益对齐。这里要在行业内精确匹配沪深名额，同分时平分名额，还要考虑缺经营结果的公司怎样影响其余公司的排名。保留[收入模型](sales-control.zh-CN.md)、[缺失排名算法](profit-ranks.zh-CN.md)和[表头记录](rd-screen.zh-CN.md)，只增加[名额比较](rd-selection.zh-CN.md)和 Java 独立复算。没引入新依赖、数据源或收益归因工具。

## 2026 年 12 月 29 日

### 表格行与扫描页

[本轮复读](rd-screen.zh-CN.md)在隔离进程中用下文核对过的 PDFium 和 pdfplumber 版本检查列和行。原有的 Poppler 关键词检索无法核对单元格位置。六份扫描件用 [Tesseract 简体中文快速模型](https://github.com/tesseract-ocr/tessdata_fast/tree/87416418657359cb625c412a48b6e1d6d41c29bd)（Apache-2.0，复查时 45 次提交）和 [LSTM 引擎](https://tesseract-ocr.github.io/tessdoc/Data-Files.html)。小模型适合这批 CPU 任务，文字仍可能认错。[OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF)（MPL-2.0，复查时 4,820 次提交）适合制作可检索的 PDF。这次需要逐页保留空结果和超时记录，直接把原页渲染结果送给 Tesseract。沿用项目里写入回执、固定抽样和有限总体计分的程序。模型权重、年报和提取的文字都不随网页发布。

### 研发项目表头和分层抽查

[这次筛选](rd-screen.zh-CN.md)必须保留原始排版、没找到表的报告和换页位置。继续用已有的 Poppler 文本、[冻结的读法](../src/quant_alternative_data/research/cn_rd/review_headers.py)和 Java 回执检查。[Financial report RAG](https://github.com/silasxlx/financial-report-rag)（MIT，核对时有 9 次提交）能为提问定位原页和单元格，无法确定有多少报告没被找到。[pdfplumber](https://github.com/jsvine/pdfplumber)（MIT，820 次提交，[0.11.11](https://pypi.org/project/pdfplumber/0.11.11/)）能另外检查表格线和位置。在相同的 6 份空白报告上，用 [pypdfium2](https://github.com/pypdfium2-team/pypdfium2)（BSD-3-Clause 或 Apache-2.0，依赖另计，3,227 次提交，[5.16.0](https://pypi.org/project/pypdfium2/5.16.0/)）检查每页有没有大图、能否读出文字。没有分发模型或原始数据。

[SciPy](https://github.com/scipy/scipy)（BSD-3-Clause，39,056 次提交）支持[超几何分布尾部概率](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.hypergeom.html)。这次每组最多抽 12 份，标准库 `math.comb` 最多加 13 项整数就够，省去新的编译依赖。用 12 份抽 5 份的所有可能结果测试区间覆盖率，逐个检查总体有表的每一种份数。扩大抽样时再评估。

### 日本 · 每日目录和离线 XBRL

采用 [edinet-tools](https://github.com/matthelmer/edinet-tools)（MIT，复查时可见 289 次提交，2026 年 10 月 13 日发布 [0.9.1](https://pypi.org/project/edinet-tools/0.9.1/)）。固定安装包指纹并断开网络，逐份读取 99 套存档里的独立 XBRL 文件和网页内嵌数据。[试读](jp-ledger.zh-CN.md)保留这套工具。日期比较和独立读数沿用现成的 Jackson 和 Java XML 接口，291 个可比金额全部一致。没有引入默认依赖、新接口或下载队列。扩大报表格式覆盖时，可继续比较下文记录的日本工具。原件不上传网站。

### 年度标题和两列营业收入

[这轮补读](revenue-periods.zh-CN.md)沿用下文核过的原件回执、Poppler 和 [PDFBox](https://pdfbox.apache.org/download.html)。查看了能追溯页码的 [moqian-fin-lens](https://github.com/zhaoxuejie/moqian-fin-lens)（MIT，页面可见 65 次提交）和拆分产品数据的 [china-a-share-report-extractor](https://github.com/kibovrwa/china-a-share-report-extractor)（MIT，页面可见 2 次提交）。两者的说明都没有覆盖按印刷精度比较原报和次年报两列数字、固定版本并核对币种的整个过程。没有增加运行依赖。保留原有 863 对判断，对 66 份候选和对照文件逐份核对。下一步优先独立复核，暂停为个别版式增加例外。

### 两份名单有重叠时怎么比

12 月 29 日为[盈利排名](profit-ranks.zh-CN.md)复查 [Open Source Asset Pricing](https://github.com/OpenSourceAP/CrossSection)。仓库显示 1,362 次提交，许可为 GPL-2.0。它用 Python 和 R 复现股票信号和组合，需要相应的数据权限。留到价格研究再比较。当前问题要在三份冻结的报表样本里处理配对的入选权重和不完整的经营结果。

同日复查 [wmwm 1.0.0](https://cran.r-project.org/web/packages/wmwm/wmwm.pdf)，发布于 2024 年 7 月 27 日，MIT 许可并附许可文件。它按 [Zeng、Adams 和 Bodenham 的研究](https://arxiv.org/abs/2403.15327)做两样本缺失排名检验。这里同一家公司可能同时入选两份名单，次年结果只有一个，并列时还要平分名额。我们要算平均排名之差能达到的上下限。复用本地的样本读取、百分位、Java QR 求解、时间轴和图表样式，只补两套配对选择和边界算法，没有新增运行依赖或假设检验。

### 韩国年报里的现金流和盈利

12 月 29 日复查了[英文 DART 批量档案](https://engopendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do)、[OpenDartReader](https://github.com/FinanceData/OpenDartReader)、[dart-fss](https://github.com/josw123/dart-fss) 和 [JVM 版 opendart-reader](https://github.com/aaron-jang/opendart-reader)。三个客户端均标注 MIT 许可证，检查时分别有 99、431、32 次提交。提交数只反映已有记录。文件和获取凭据已经在本地，再接 API 客户端要多处理联网和凭据，也无法保证取到同一版。沿用 Python 标准库读取 ZIP，复用[已有年度样本规则](../src/quant_alternative_data/evaluation/decade.py)、Commons CSV 和 Java 的排名及 QR 求解程序。相同档案里的 17,785 组三项金额与旧表逐项相同。[韩国结果](kr-cash.zh-CN.md)单独列示。取得带首次披露时间的版本后，再评估是否需要接客户端。代码许可不包含财报的再分发权。

### 跨公司比较两种毛利预测

2026 年 8 月 21 日的[中国年报可行性记录](https://github.com/carrotly-ai/disclosures/blob/main/CN-PDF-FEASIBILITY.md)测试了合并报表取数。[项目](https://github.com/carrotly-ai/disclosures)采用 Apache-2.0 许可，复查时有 103 次提交。那次测试没有回答一个问题。能否把主营业务、其他业务和合计的四列金额一一对应，再与合并利润表核对？我们沿用[现有 Java 读表程序](../src/java/src/main/java/filings/cn/BusinessNote.java)和 Apache PDFBox。[这次比较](gross-profit.zh-CN.md)复用了检验组 900 份、开发组 306 份利润表的复读记录，再用 DuckDB 独立复算。没有为此接入新数据源、增加依赖或下载新年报。

[Sparkline 2025 年 7 月的文章](https://www.sparklinecapital.com/post/buffetts-intangible-moats)启发我们研究盈利能持续多久。[Novy-Marx 2010 年的论文](https://www.nber.org/papers/w15940)提供了用毛利除以资产的思路。这里的预测方法和业务分类由我们另行核对，只检验次年财报数字。

### 同一批原件，换一套 PDF 工具再读

[跨页核对](revenue-continuations.zh-CN.md)用 [Apache PDFBox 3.0.8](https://pdfbox.apache.org/download.html)（Apache-2.0，2026 年 7 月 11 日）在隔离环境重读原页。Java 继续读 Poppler 26.12.0 的版面。1,662 份同页报告的两列数字完全一致，102 份跨页报告中有 93 份两套结果一致。两边共用选定的页码，仍需独立复核。暂不增加其他表格库。运行前核对[官方指纹](https://downloads.apache.org/pdfbox/3.0.8/pdfbox-app-3.0.8.jar.sha512)，仓库不含 Java 运行环境和 JAR。

### 主营和其他业务的毛利

沿用站内[年份播放](playback.mjs)和[报表对照](comparatives.mjs)的日期约束。按 [Novy-Marx 的论文](https://www.nber.org/papers/w15940)提出问题，在[单一公司案例](business-mix.zh-CN.md)中固定年末总资产，更换毛利口径。单项核验沿用 Poppler 26.12.0，又用 [Apache PDFBox 3.0.8](https://pdfbox.apache.org/download.html)（Apache-2.0，2026 年 7 月 11 日发布）从相同文件复读指定页。两种工具能对照数字，不能判断两张表的业务分类是否相同。本页不分发解析器或原件。

### 同一年的两版营业收入

复查了 12 月 28 日比较的 [PDFBox](https://pdfbox.apache.org/3.0/faq.html)（Apache-2.0）和 [Tabula](https://github.com/tabulapdf/tabula-java)（MIT），维护记录见下文。更换抽取引擎会改变输入，也不能确认合并范围。[这次核对](revenue-pairs.zh-CN.md)沿用 Poppler 26.12.0 的版面文本，并用同一程序的 `-bbox` 选项抽查文字坐标。保留项目中已有的金额精度规则和按公告日核对程序。两套读取代码仍可能遇到相同的 PDF 问题。

隔离安装了 [python-stdnum 2.2](https://pypi.org/project/python-stdnum/2.2/)（LGPL-2.1-or-later，2026 年 1 月 4 日发布），用现有函数验证统一社会信用代码。校验通过只说明格式和校验位相符。另查前缀、两版印刷全称和上市记录。没有复制第三方源码或发布原始数据。

### 补齐 A 股早期年报

[1,184 份旧年报](research-panel.zh-CN.md)已经存档。[cninf_reports](https://github.com/xfeng2020/cninf_reports)（MIT，查看时有 4 次提交）会连同年报摘要一起下载，无法核对已有文件。沿用 Java 核对 PDF，按锁定的 [DuckDB 1.4.3](https://github.com/duckdb/duckdb/releases/tag/v1.4.3)（MIT）和 Python 集合分别复算相同的 12,642 条记录。四种连续年数的结果逐年相符。文件哈希和连续的证券代码都无法证明报表口径一致。

### 美股现金流预测换一批公司复算

已有的 [SEC 批量档案](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)覆盖了[另选的公司](sec-cash.zh-CN.md)。沿用 12 月 28 日核对过的 [EdgarTools 6.7.0](https://pypi.org/project/edgartools/6.7.0/)（MIT，今天用已安装版本离线复算）和它的 Companyfacts 解析器。没有逐家请求或另写下载器。用同一份申报目录和压缩包核对 325,860 个字段位置，含缺项，全部与 Java 一致。两边都依赖同一份目录和事后行业代码。沿用 Java 检查压缩包、选择原始申报和拟合模型，EdgarTools 独立核对取数。问题参考 [Barth、Cram 和 Nelson（2001）](https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows)，检验目标和样本另定。未收入第三方原始数据或代码。

### 核对留存的台湾公告

继续用[每日采集程序](../src/quant_alternative_data/collection/tw_daily.py)核对完整事件标识，用 [SQLite 只读模式](https://www.sqlite.org/uri.html)检查索引。随 Python 维护的 [HTMLParser](https://docs.python.org/3/library/html.parser.html)（[PSF 许可证](https://docs.python.org/3/license.html)）可解码上市公司表单中的可见单元格。[Beautiful Soup 4.15.0](https://pypi.org/project/beautifulsoup4/4.15.0/)（MIT，2026 年 6 月 7 日）提供文档树查询。两个工具都无法推断最初的收取时间。固定格式用标准库并检查表格结构即可。源端改版后再验证。工具许可不授予数据访问或再发布权。

## 2026 年 12 月 28 日

### 从小样本扩到多个市场

[核对覆盖范围](market-queue.zh-CN.md)时，大范围扫描先用 [SEC 两份批量包](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)，按公司下载只补零星缺口。用 [EdgarTools 6.7.0](https://pypi.org/project/edgartools/6.7.0/)（MIT，[本地存储](https://github.com/dgunning/edgartools/blob/main/docs/guides/local-storage.md)）复核 102 份已存输入，与 Java 对照的 5,610 个字段位置一致，包括空值，其中 4,485 个有值。这个结论仅限试验样本。保留申报编号与回执检查，不增加运行依赖。

普通文件传输用 [curl 8.24.0](https://curl.se/changes.html)（[许可](https://curl.se/docs/copyright.html)），已用日本英文目录实测。[重试](https://curl.se/docs/manpage.html)设为零，避免遇到 429 又自动请求。[edinet-tools](https://github.com/matthelmer/edinet-tools)（MIT，查阅 0.9.0 迁移说明）的申报流程需要密钥，取得访问权限前用公开目录和公司官网。[cninf_reports](https://github.com/xfeng2020/cninf_reports)（MIT，查阅 README，未确认发行版）保留摘要。原版筛选和盲审排除继续由本项目负责。未再分发第三方数据。

### 年报证据

[年报摘要](annual-evidence.zh-CN.md)沿用 `cd6e558` 的带日期原报登记和存货核对程序。[xBRL-JSON 规范](https://specifications.xbrl.org/release-history-open-information-model-xbrl-json.html)（2023 年 4 月 19 日）显式区分报告期间和单位。[Arelle 2.49.0](https://github.com/Arelle/Arelle/releases/tag/2.49.0)（2026 年 12 月 17 日发布，[软件包标注 Apache-2.0](https://github.com/Arelle/Arelle/blob/2.49.0/pyproject.toml)）可处理结构化披露。这批数字依赖特定 PDF 版本和页码，且有停止列报的情况。使用 XBRL 解析器还需另备结构化文件，也无法补足收取时间。保留现有页码和 Research Desk 接口，未引入依赖或复制原文。软件许可不包含报告再分发权。

### 存货附注

[分项研究](inventory-mix.zh-CN.md)沿用 `c629eb4` 中带日期的原报。检查了 [edinet-tools](https://github.com/matthelmer/edinet-tools)（代码采用 MIT 许可，0.9.0 迁移说明列出金额与币种变化）。只取标准字段无法解释公司为何停止列报订单，也不能核对香港披露。保留原页索引，未引入外部代码或数据集。

### 存货和需求

[库存研究](inventory.zh-CN.md)沿用 `2fc3d92` 的当年报告登记表和主体校验。参考 [FinanceToolkit 的库存天数公式](https://github.com/JerBouma/FinanceToolkit/blob/main/financetoolkit/ratios/efficiency_model.py)（MIT，[2.4.5 发布记录](https://github.com/JerBouma/FinanceToolkit/releases/tag/v2.4.5)），在相同输入上用期初期末平均库存除以当年销售成本再乘 365，33 个可算的年度值全部相符。仅核对公式，未安装软件。通用比率无法识别收入确认变更。[JKP](https://github.com/bkelly-lab/jkp-data)（代码 MIT，[数据更新至 2025 年 12 月](https://github.com/bkelly-lab/jkp-data/discussions/89)）可供以后扩大样本时参考，核查这些公司仍需要当年原报与附注。没有引入外部代码或数据集。

### 从经营预测到价格差异

[私有价格比较](cash-prices.zh-CN.md)复查了 [JKP](https://github.com/bkelly-lab/jkp-data)（代码 MIT，[数据更新至 2025 年 12 月](https://github.com/bkelly-lab/jkp-data/discussions/89)）和 [Open Source Asset Pricing](https://www.openassetpricing.com/code/)（预测代码 GPL-2.0，[2026 年 10 月版](https://www.openassetpricing.com/data/)）。这些项目提供按特征分组比较的做法，样本、时点和价格与本站的同公司比较不同。未引入其代码或数据。数据条款另计。

复用 `44aef97` 的 Java 排名和预测程序、原沪深价格及四次计费假设。在同一批入组公司上用 [NumPy 最小二乘](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html)（BSD-3-Clause，[2.4.6 版](https://pypi.org/project/numpy/2.4.6/)）核对无惩罚的回归。所有年度和原分项结果都通过检查，经营预测原输出逐字节相同。主程序没有新增依赖。

### 预测次年经营现金流

[同样本预测](cash-forecast.zh-CN.md)沿用 `e351265` 的 SEC 筛选、沪深报表读取、排名和岭回归算法。Java 的 QR 分解现在与研发研究共用，原有两条研发命令复算结果逐字节一致。[EdgarTools 6.7.0](https://pypi.org/project/edgartools/6.7.0/)（[MIT](https://github.com/dgunning/edgartools)）独立读取同一批离线数据，能核对取值，科目范围仍需另查。

查看了 [Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html)（BSD-3-Clause，[1.10.0 版](https://github.com/scikit-learn/scikit-learn/releases/tag/1.10.0)）。即使替换现有求解器，仍需对齐样本、截距和惩罚项。保留原算法，另用 [NumPy 奇异值分解](https://numpy.org/doc/stable/reference/generated/numpy.linalg.svd.html)（BSD-3-Clause，[2.4.6 版](https://pypi.org/project/numpy/2.4.6/)）复核。三种算法在同一输入上的差异都在 1e-10 以内。复核库无需装在主程序中，软件许可也不包含数据权限。

### 从利润算到经营现金流

[四家公司](cash-accounts.zh-CN.md)要保留原报的符号和附注页码。查看了 [JKP](https://github.com/bkelly-lab/jkp-data)（代码 MIT，[2026 年 4 月 16 日宣布数据已更新至 2025 年 12 月](https://github.com/bkelly-lab/jkp-data/discussions/89)，底层数据另需权限）和 [Open Source Asset Pricing](https://www.openassetpricing.com/code/)（指标代码 GPL-2.0，[2026 年 10 月版](https://www.openassetpricing.com/data/)）。两者适合对照因子定义，各公司的科目范围仍需逐页查。未引入其代码或数据。沿用 `aac9769` 的 Commons CSV 1.14.1、Jackson Core 2.21.2（均为 Apache-2.0）和[播放控件](playback.mjs)。用 Decimal 对同一组 24 行复算。与已有年报目录比对时发现任天堂 2022 年的提交日抄早了一天，已按原件更正。

### 核对程序没读到的原页

[这轮补查](statement-recovery.zh-CN.md)沿用 `bd6d9a0` 的版面文件和隔离运行的 Poppler 26.12.0。[pdfplumber](https://github.com/jsvine/pdfplumber)（MIT，[2026 年 11 月 21 日发布 0.11.11](https://pypi.org/project/pdfplumber/0.11.11/)）可以检查电子版 PDF 的字符位置，无法判定缺失的合并口径，也读不出没有文字层的扫描件。我们继续使用 [Commons CSV 1.14.1](https://commons.apache.org/proper/commons-csv/changes.html)（Apache-2.0，2025 年 7 月 27 日），用同一批回执比较 Java 和 Python 的十进制换算。提取程序没有改动。[两份年报的讨论章节](discussion.zh-CN.md)也只延长了单独复查的时间。

### 从研发指标里分出收入变化

[这次对照](sales-control.zh-CN.md)沿用 `71b80eb` 的样本和排名回归。[Open Source Asset Pricing](https://www.openassetpricing.com/) 在 2026 年 10 月 28 日更新数据。它的[研发能力指标](https://github.com/OpenSourceAP/CrossSection/blob/master/Signals/pyCode/Predictors/RDAbility.py)采用 GPL-2.0 许可，估算过去的研发与收入之间的另一种关系。[Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded)（Apache-2.0，[2026 年 10 月 26 日发布 0.5.1](https://pypi.org/project/alphalens-reloaded/0.5.1/)）可用于分组和检验未来收益。本次观察收入增速排名，分组时保留缺次年收入的公司。

没有引入上述项目的代码或数据。[Java](../src/java/src/main/java/filings/rd/SalesAudit.java) 独立核对原有 Python 计算。另用 pandas 2.3.3 和 NumPy 2.4.6（均为 BSD-3-Clause）对同一份文件[复算](../tests/check_rd_sales.py)，相关系数、分组重合数和预测误差都一致。

### 日股与港股的当年报告

[案例对照](annual-accounts.zh-CN.md)保留 `e612623` 的原表，逐项核实数字来自哪一年。[EDINET Tools](https://github.com/matthelmer/edinet-tools)（MIT，仓库推送于 2026 年 10 月 13 日）和 [edinet2dataset](https://github.com/SakanaAI/edinet2dataset)（Apache-2.0，2026 年 3 月 6 日）适合定位申报信息和结构化字段。研发投入是否含内容开发、报表附注是否仅含管理费用，还要回到报告正文核对。

[hkex-tools](https://github.com/leofisG/hkex-tools)（2026 年 3 月 3 日推送）和 [HKEx Annual Report Downloader](https://github.com/fatal-cling/HKEx-Annual-Report-Downloader)（2025 年 3 月 25 日）展示了如何按标题和日期查公告。仓库核对时均未确认可复用的许可。未复制代码，未运行下载。[Java 练习](java-audit.zh-CN.md)只给已有本地目录核对候选结账日，另用独立程序在相同输入上复核判断。代码许可不包含私有数据的公开使用权。

### 同一版面的年报章节复核

保留 `2f26042` 的 Java 实现和隔离的 Poppler 26.12.0 版面。[Python 复核程序](../src/quant_alternative_data/evaluation/discussion_text.py)按字符位置取正文，使用 [Unicode 15.0 文字范围](https://www.unicode.org/Public/15.0.0/ucd/Scripts.txt)和字符串集合。[pdfplumber](https://github.com/jsvine/pdfplumber)（MIT，最近推送日期为 2026 年 11 月 21 日）、[PyMuPDF](https://github.com/pymupdf/PyMuPDF)（AGPL-3.0，2026 年 12 月 27 日）可留作版面位置核对。替换解码器会改变[此次比较](discussion.zh-CN.md)的输入。本轮没加新阅读器，也没有引入上游代码。复查 12 月 27 日记录的三个管理层讨论项目，推送日期和许可情况未变。

### 跨市场研发研究

[Sparkline 的国际研究](https://www.sparklinecapital.com/post/international-intangible-value)发表于 2024 年 4 月 16 日。我们据此提出一个[只看研发费用的问题](rd-markets.zh-CN.md)，没有引入外部组合、代码和权重。沿用本项目 `1b9a51f` 的沪深样本和 SEC 原始申报，保留缺失结果。海外市场项目的价格记录无法还原更早的财报版本。[Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded)（Apache-2.0，12 月 23 日）可做分组诊断，但要先核对未来收益清洗是否会改变入选名单和缺价处理。本轮保留已有配对检验和 Java 独立计算。[EdgarTools](https://github.com/dgunning/edgartools)（MIT，12 月 27 日）可用于下一轮同一申报的复核，本轮不更新样本。

日本可在同一批申报上对照 [edinet2dataset](https://github.com/SakanaAI/edinet2dataset)（Apache-2.0，3 月 6 日）和 [dataset-edinet](https://github.com/queria-io/dataset-edinet)（MIT，12 月 27 日）。接入前需查明是否计入制造费用、比较年度和提交日。香港的 [hkex-tools](https://github.com/leofisG/hkex-tools)（3 月 3 日）未查到许可证，不复制。括号内是 12 月 28 日查到的 2026 年仓库推送日期。代码许可不代表数据使用权。八个案例均回查发行人原件。

### 营收分项

复查了 [tabula-java](https://github.com/tabulapdf/tabula-java)（MIT，仓库推送日期为 2025 年 3 月 19 日）、[PDFBox](https://github.com/apache/pdfbox)（Apache-2.0，2026 年 12 月 27 日）和 [FinGLM](https://github.com/MetaGLM/FinGLM)（2024 年 5 月 8 日，查阅的仓库元数据未标出统一许可证）。推送日期无法说明具体表格的解析质量或训练数据授权。

Tabula 和 PDFBox 可以另行提取表格单元和位置。FinGLM 提供了处理中文财报的例子。三者都无法替我们判定参考记录对应的原报版本、列和公告日。[分项核对](statement-recovery.zh-CN.md)需要沿用相同的 Poppler 版面，因此保留原有 Java 读法，另出分项结果，用相同 251 份输入复算。未引入新依赖、模型或数据，未比较工具间的准确率。

## 2026 年 12 月 27 日

### 核对披露日

[AKShare](https://github.com/akfamily/akshare)（MIT，最近推送于 2026 年 12 月 26 日 UTC）有[披露时间表](https://github.com/akfamily/akshare/actions/runs/29806805624)。预约日无法证明收到时间或文件版本。保留项目自己的索引回执和 `cn_versions` 分类方法。[离线复核](filing-review.zh-CN.md)在原来 5,459 次查询上重放 `fy25-gaps`。[DuckDB](https://github.com/duckdb/duckdb)（MIT，最近推送于 2026 年 12 月 24 日 UTC）已能关联本地报表和上市信息。本轮没有增加接口或依赖。

### 逐年比较管理层讨论

[Lazy Prices](https://www.nber.org/papers/w25084)（2018 年 9 月）和[一项 A 股披露研究](https://onlinelibrary.wiley.com/doi/10.1111/acfi.13076)（2023 年 3 月 13 日）提供了[比较年报文字](discussion.zh-CN.md)的思路。章节、字符组合和样本均有差异，不沿用论文的估计值。[lazy-prices](https://github.com/iqueipopg/lazy-prices)（MIT，最近推送于 2026 年 9 月 19 日 UTC）面向美股。两个 A 股提取项目 [Xingyixxxx](https://github.com/Xingyixxxx/Annual-report-to-MDA-txt) 和 [ayananerv](https://github.com/ayananerv/Annual-report-to-MDA-txt) 最近分别于 2026 年 1 月 29 日、3 月 25 日（UTC）推送，都未查到许可证。未引入代码或模型。沿用本项目隔离运行的 Poppler 和 Java 报表版面校验方法，便于在同一批原件上对照。有歧义的页面留在本地核读。

[补档复核](archive-review.zh-CN.md)沿用本项目 Registry 和 [Commons CSV 1.14.1](https://commons.apache.org/proper/commons-csv/changes.html)（Apache-2.0，2025 年 7 月 27 日发布）。与 Python 集合逐条核对，不替换解析器。[Alphalens](https://github.com/quantopian/alphalens/releases)（Apache-2.0，可查 v0.4.0 发布记录）提供[因子排名相关性](https://github.com/quantopian/alphalens/blob/master/alphalens/performance.py)参考。其常规排名相关性与本项目控制行业和多项财务变量后的残差相关性口径不同，保留已有 decade 计算并复核原始年度结果。未引入新依赖或数据许可。

## 2026 年 12 月 26 日

### 核对产业图谱

2026 年 12 月 26 日复查 [NetworkX](https://github.com/networkx/networkx)，项目仍在维护，最近推送于 12 月 22 日 UTC，[许可证文件](https://github.com/networkx/networkx/blob/main/LICENSE.txt)写明 BSD-3-Clause。保留 3.7 版 [MultiDiGraph](https://networkx.org/documentation/stable/reference/classes/multidigraph.html)，从同一批 75 份用于画线的年报记录另行建图。458 条年度记录和 115 对关系与 JavaScript 计算一致。[Java 核验程序](java-audit.zh-CN.md)复用 CSV 清单和本机 Poppler 26.12.0，核对 78 个所引原页上的名称，其中三页只作背景。

[ChainKnowledgeGraph](https://github.com/liuhuanyong/ChainKnowledgeGraph)（最近推送于 2025 年 12 月 22 日 UTC，未检出许可证）整理了公司、产品和行业分类。单凭产品分类无法确认真实客户。[edgar-supply-chain](https://github.com/GerritPro/edgar-supply-chain)（MIT，最近推送于 2026 年 12 月 8 日 UTC）可供美股 10-K 提取对照，无法核对 A 股年报的具体措辞。两者均仅作参考。单元格里的条形图借鉴 [Datawrapper 表格](https://www.datawrapper.de/tables)，用原生 HTML 链接、数字和本地 CSS 实现。未接入托管图表、导入外部图谱或复制报告全文。数据授权另行核对。

### 计算连续年报

核对了 [DuckDB](https://github.com/duckdb/duckdb)（MIT，最近推送于 2026 年 12 月 24 日 UTC）和 [Apache Commons CSV](https://github.com/apache/commons-csv)（Apache-2.0，最近推送于 12 月 25 日 UTC）。用已有的 Java 21 核验程序和 Commons CSV 读取核准清单。按代码和财年合并版本后用 [DuckDB 窗口函数](https://duckdb.org/docs/stable/sql/functions/window_functions)分组，连续区间内财年减行号得到相同的值。再用同一批记录和 Python 集合复算四种年限。

仅对[五年样本](research-panel.zh-CN.md)读取平台已固定的本地[上市日期](https://tushare.pro/document/2?doc_id=25)。当前证券清单无法还原所有历史代码，也无法确定每家公司的披露义务。证券明细和回执保留在本地。代码许可与报告、行情使用权分开核对。

### 退市后怎样核对股票代码

2026 年 12 月 26 日查阅 [AKShare](https://github.com/akfamily/akshare/tree/6772b8db175e81a6f9071624bb85eecf1ad7d4a4)。仓库仍在维护，采用 MIT 许可，当天有推送。[沪深退市名单](https://github.com/akfamily/akshare/blob/6772b8db175e81a6f9071624bb85eecf1ad7d4a4/akshare/stock/issue/stock_info.py)可用于核对公司范围。[特殊股票行情](https://github.com/akfamily/akshare/blob/6772b8db175e81a6f9071624bb85eecf1ad7d4a4/akshare/stock/quote/stock_zh_a_special.py)能查当日板块。两者都无法逐日还原股东权利和个人实际交割。代码许可不包含数据授权。

沿用行情平台快照，在原有到期日核对中[逐份比对公开文件](exit-evidence.zh-CN.md)。[全国股转系统的审核目录](https://www.neeq.com.cn/disclosure/t_delisted_project_list.html)可作线索。[现行转让办法](https://www.neeq.com.cn/class_g/200029178.html)从 2026 年 8 月 28 日生效，晚于本研究全部原定到期日。评估流动性前应逐期查当时的规则和转让日历。

### 年报版式核对

[251 份疑难年报](statement-recovery.zh-CN.md)复用前次对照的原件清单和离线核对方法。Java 沿用 [Poppler 26.12.0](https://archlinux.org/packages/extra/x86_64/poppler/) 的版面文本，系统包列出 GPL 等多项许可。[Tesseract 5.5.6](https://archlinux.org/packages/extra/x86_64/tesseract/) 用于查找扫描报表，[程序代码采用 Apache 2.0](https://github.com/tesseract-ocr/tesseract)。不分发工具、语言模型、PDF 或提取页。

| 项目 | 许可及最近推送日期（UTC） | 决定 |
|---|---|---|
| [Apache PDFBox](https://pdfbox.apache.org/3.0/faq.html) | Apache 2.0 · 2026-12-26 | 保留文字顺序和缺字测试。更换 PDF 工具会改变本次输入。 |
| [Tabula Java](https://github.com/tabulapdf/tabula-java) | MIT · 2025-03-19 | 有文字层时可用来核查表线和单元格位置，报表口径仍需判断。 |
| [Docling PDF](https://github.com/docling-project/docling-pdf) | MIT · 2026-12-18 | 保留前 40 份对照。[完整 OCR 流程](https://docling-project.github.io/docling/reference/pipeline_options/)需要另备验证样本。 |
| [A-Share Financials](https://github.com/alicexl/a-share-financials) | README 写明 MIT，GitHub 未识别 · 2026-09-21 | 复用已有结果，保留误取母公司列的反例。 |
| [Moqian Fin Lens](https://github.com/zhaoxuejie/moqian-fin-lens) | MIT · 2026-11-05 | 用原有 70 份失败记录建立复查清单，保留前次对照。 |

核对时五个仓库均未归档。具体版本见[前次对照](parser-benchmark.zh-CN.md)。这次不比较速度。

### 网页排版

[Gazeta 演示页](https://gazeta.xocoweb.workers.dev/)用主文搭配窄栏短文。核查时可访问[付费主题页](https://astro.build/themes/details/gazeta/)，未购买或引入其主题、字体和代码。[Tufte CSS 示例](https://edwardtufte.github.io/tufte-css/)把说明放在对应正文旁边。[FT 图表目录](https://ft-interactive.github.io/visual-vocabulary/)展示如何用同一刻度比较数量。本站自行绘图，沿用现有汇总数据和浏览器原生控件。

| 仓库 | 许可证及最近推送（UTC） | 采用范围 |
|---|---|---|
| [Tufte CSS](https://github.com/edwardtufte/tufte-css) | MIT · 2026-06-24 | 注释紧跟图表，窄屏顺次排列。中英文继续用系统字体。 |
| [The Pudding 启动模板](https://github.com/the-pudding/svelte-starter) | MIT · 2026-12-16 | 可供数据长文参考。现有九个静态页面暂不增加 Svelte 构建步骤。 |
| [FT 图表目录](https://github.com/ft-interactive/visual-vocabulary) | GitHub 未识别许可 · 2021-08-18 | 仅参考图表选择，自行取数、绘图和编写交互。 |
| [OWID Grapher](https://github.com/owid/owid-grapher) | GitHub 返回 NOASSERTION · 2026-12-25 | 指标种类明显增加后再评估，届时逐项核对许可。 |

四个仓库均未归档。日期只反映仓库推送，不代表发布新版本。

### 研究工具

GitHub 仓库元数据显示下列项目均未归档。最近推送时间按 UTC 记录，只反映仓库活动。

| 项目 | 许可证及最近推送 | 决定与下一次核验 |
|---|---|---|
| [statsmodels](https://github.com/statsmodels/statsmodels) | BSD-3-Clause · 12 月 26 日 | 已用 0.15.0 的 OLS 配合 SciPy 1.18.0、NumPy 2.2.6 独立核算。改动后重查并列排名与结果缺失。 |
| [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) | Apache-2.0 · 12 月 23 日 | 可做分组对照，先对齐日期、退出缺价和分组规则。 |
| [Qlib](https://github.com/microsoft/qlib) | MIT · 12 月 9 日 | 可做滚动模型，待有按历史时点保存的面板后再评估。示例数据不能补出本项目缺失的时点。 |
| [Docling](https://github.com/docling-project/docling) | MIT · 12 月 26 日 | 已有[解析对照](parser-benchmark.zh-CN.md)。替换前先在 62 份重叠失败样本的同一批页面上比较。 |

本项目负责计算和来源核验。现有 quant-factor-observatory 负责发布审查后的因子汇总，quant-backtest-engine 负责模拟成交，global-market-research 独立核查行情存档。跨项目读取和展示不涉及实盘操作。

### 首页和导航

12 月 26 日复核了以下未归档项目。日期是 GitHub 仓库的最近推送日（UTC）。保留本项目的静态 Pages 和双语链接，不复制模板或迁移框架。

| 参考 | 许可证及最近推送 | 取舍 |
|---|---|---|
| [Observable Framework](https://github.com/observablehq/framework) | ISC · 5 月 15 日 | 把数据与页面分开，图谱和预览读取同一组披露。这里无需构建服务器。 |
| [Starlight](https://starlight.astro.build/guides/site-search/) | MIT · 12 月 25 日 | 参考键盘搜索与全站导航。小目录直接查双语名称及代码，暂不引入全文索引。 |
| [Astro Theme Scholars](https://github.com/jxpeng98/astro-theme-scholars) | MIT · 12 月 12 日 | 参考按主题组织研究成果。项目以报告出处为主，省略个人履历模块。 |
| [Three.js](https://threejs.org/manual/en/rendering-on-demand.html) | MIT · 12 月 24 日 | 复用项目已有的数学模块。按操作更新 SVG，不额外引入渲染器。 |

维护时运行 `node tests/home.test.mjs`。比较全部行业的节点、披露关系和跳转地址。球面网格只作背景，位置和大小不代表交易金额。

### 美股版本与跨语言核对

12 月 26 日按 UTC 查看 GitHub，以下三个仓库均未归档。复用本项目 SEC 目录和原有国际比较公式。只在本地使用获准读取的美股财务快照。

| 上游 | 许可证及最近推送 | 决定与下一次核验 |
|---|---|---|
| [EdgarTools](https://github.com/dgunning/edgartools) | MIT · 12 月 25 日 | 固定 6.7.0，离线解析与 Java 相同的 Companyfacts 文件。升级时先复核接口与日期规则，保留冲突和缺失。 |
| [Jackson Core](https://github.com/FasterXML/jackson-core) | Apache-2.0 · 12 月 26 日 | Java 21 用 2.21.2 流式读取单个公司的事实数据，拒绝重复键。新科目先与原件对照。 |
| [Apache Commons CSV](https://github.com/apache/commons-csv) | Apache-2.0 · 12 月 25 日 | 沿用 Java 模块的依赖，处理表头和分隔符。对照 Python 的 30 组筛选计数。 |

[复核记录](us-vintages.zh-CN.md)区分解析一致与历史可用性。

### 到期报价核对

2026 年 12 月 26 日复查了行情平台 e952518 的停复牌和日线口径、quant-backtest-engine b0f476c 的执行模拟边界，以及 quant-factor-observatory c6bb4a8 的发布职责。继续使用已有离线行情和事件回执。没有在本项目重建回测引擎或发布收益。

GitHub 显示下列仓库均未归档。上文的 [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded/blob/main/src/alphalens/utils.py) 支持跨期收益分析，[Qlib](https://github.com/microsoft/qlib/blob/main/qlib/backtest/exchange.py) 把停牌和方向性限制纳入交易判断。[Zipline Reloaded](https://github.com/stefan-jansen/zipline-reloaded/blob/main/src/zipline/finance/ledger.py)（Apache-2.0，最近推送 12 月 24 日 UTC）单独处理平仓事件。这些实现都不能提供个案交割回执。沿用原有分组，在同一输入上让两种语言[独立核对](exit-evidence.zh-CN.md)。以后接入执行模拟时须对齐日期、实际持有权和成交规则。

## 2026 年 12 月 27 日 · R3

核对了 [exchange_calendars](https://github.com/gerrymanoim/exchange_calendars)（Apache-2.0，仓库于 UTC 12 月 1 日有推送）和 Research Desk E1 cf6922d。沿用原始版本记录并显式提供开盘时刻。日历库可交叉核对时间表，无法证明完整性、交易资格或个股停牌。未引入该库或数据。新检查使用合成观察值，不替换既有基准。

### 披露后的首次常规开盘

2026 年 12 月 27 日沿用 83425bd 的 [US1 固定清单](../artifacts/us1/announcements.csv)，在同样 20 条记录上对照原有 announcements 和[原件回执核对](event-study.zh-CN.md)。两种方法在复核日都得到 6 条时间齐全的记录。最短、中位和最长延迟保留两位小数均一致。新命令还核对原件字节，区分未来与已经发生的开盘。E1 接口来自 Research Desk 8f60558，市场名 NASDAQ 与 global-market-research dddef13 一致。

[exchange_calendars 4.13.2](https://pypi.org/project/exchange_calendars/4.13.2/)（Apache-2.0，2026 年 3 月 10 日发布）将 XNAS 映射到 XNYS。本次仅用作离线对照。按 [Nasdaq 日历](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule)独立复算 2026 年的 251 次常规开盘，结果逐项相同。未新增依赖。两种日历均不能证明个股可交易、数据使用权或早期版本可得。

### 2026 年 12 月 28 日 · 固定研究输入

参考 [DVC](https://github.com/treeverse/dvc) 的 [dvc.lock](https://doc.dvc.org/user-guide/project-structure/dvcyaml-files#dvclock-file) 分开记录参数和依赖摘要的做法。仓库采用 Apache-2.0，12 月 25 日 UTC 有推送。现有 Python 核查只需比较本地清单，无需引入流水线或远端存储。沿用上次独立核对的 251 次开盘和 Research Desk 0e860d4 的历史导出。[双入口复算](event-study.zh-CN.md)未变更样本和算法。工具许可不包含年报、原件或交易日历的授权。
