# 代码和数据放在哪里？

[English](layout.md) · [运行示例](getting-started.zh-CN.md) · [首页](../README.zh-CN.md) · [用 Java 核对年报](java-audit.zh-CN.md)

[研究首页](index.html#zh)采用报刊分栏。[专题](issue.html?year=2020#zh)用一条线表示一家样本公司，橙色表示能从 SEC 原始申报配齐当年现金指标和次年盈利的数量。线条顺序不对应具体公司。只有首篇跟随所选财年，其余三篇保留原来的披露年份。[研究正文](vintages.html?year=2020#zh)用旁注说明样本和取数规则，窄屏下移到相应段落之后。首页、专题和正文共用导航、外观和中英文目录。运行 `node tests/edition.test.mjs` 检查数据和链接。

在仓库根目录运行 `python3 -m src.quant_alternative_data --help` 查看命令。查看单个命令的选项时，可以运行 `python3 -m src.quant_alternative_data x1 --help`。

## 网页导航

[首页](index.html#zh)展示研究和行业入口。[研发跟踪](projects.html#zh)保留原来的 100 份开发样本。按 `/` 或 `Ctrl/⌘ + K` 查中英文名称或股票代码，图谱链接会保留行业、选中的主体和财年。用方向键旋转三维预览。图谱的下拉菜单列出所有节点。搜索范围限于已收录主题和主体，不查年报全文。

从[库存封面](index.html?story=inventory#zh)进入[库存与销售](inventory.html?company=advantest&year=2023#zh)。切换公司和指标，查看跳过的年份，再在同一批记录上比较两种算法。[核对原表和页面模块](inventory.zh-CN.md)，运行 `node tests/inventory.test.mjs`。进入[分项页](inventory-mix.html#zh)，用 `node tests/inventory-mix.test.mjs` 核对四种筛选条件。带市场参数的旧链接仍打开[上一期](index.html?story=growth#zh)。

在[研发研究封面](index.html?story=growth#zh)选择市场，点选财年或用方向键、Home 和 End 切换。图表下方的链接会打开相应年份的[收入增速对照](growth.html?market=US&year=2022#zh)。点选算法可以比较两地结果。[八家公司](spending.html?company=capcom&year=2022#zh)可查[两种计算顺序](annual-accounts.zh-CN.md)。核对网易[上市前的缺口](spending.html?company=netease&year=2019#zh)和[历史对照](spending.html?company=netease&year=2019&view=history#zh)。在数据核对部分可以找到[美股披露日期专题](issue.html?year=2020#zh)和[停牌与退市核查](exits.html#zh)。[美股披露日期对照](vintages.html?year=2020#zh)固定的 185 家公司取自 186 家 SEC 样本，快照可能含后续修订，横杠表示缺数据。进入[全部主题](index.html?view=library#zh)可先看目录。搜索[直线执行器](projects.html?project=actuator#zh)等项目名可直达对应项目。

在[数据覆盖](coverage.html?span=5#zh)选择[连续十年](coverage.html?span=10#zh)，查看补档结果。和 [12 月 27 日的统计](coverage.html?asof=2026-12-27&span=10#zh)比较。打开[营收初筛](coverage.html?span=revenue#zh)或直接查[300503](coverage.html?code=300503#zh)的更正明细。搜[福星股份](coverage.html?code=000926#zh)可对照两版年报的季度现金流。按[复算步骤](research-panel.zh-CN.md)核对[历次汇总](coverage-history.js)和[初筛统计](coverage-data.js)，不要发布原始清单。

在[研发项目表](rd-screen.html?rule=extended&year=2024#zh)把「兼看两种表头」切回「原有读法」。沪市从 24 份降到 2 份，深市仍为 970 份。切到 2016 财年，沪市没有样本，深市有报告但没找到。[复算方法](rd-screen.zh-CN.md)。

打开[日股申报时间图](jp-ledger.html?year=2023&clock=close#zh)，从 2023 年拉到 2025 年。这三年的 6 月 30 日依次是 15 点收盘、周末和 15 点半收盘。[核对记录](jp-ledger.zh-CN.md)分开统计目录记录、去重编号和已下载原件。

[年报里的上年收入](reading.html?compare=000789&pages=annual#zh)直接打开比较图。可以分别切换读表范围和核对日期。[核对方法](revenue-periods.zh-CN.md)解释还有哪 64 对没读全，以及为什么要用 949 作分母。

打开[万年青的披露时间线](reading.html?compare=000789&at=2026-02-12#zh)。这时只能看到原报金额。切换至 3 月 27 日后，拖动毛利率门槛，再核对[两年年报的样本与取数方法](revenue-pairs.zh-CN.md)。[加上跨页年报](reading.html?compare=000789&pages=joined#zh)，切换日期规则并核对[复读结果](revenue-continuations.zh-CN.md)。运行 `node tests/comparatives.test.mjs` 和 `node tests/revenue-sensitivity.test.mjs`。

打开[美股现金流研究](cash-forecast.html?market=US&sample=additional&joint=dated&test=extra&year=2024#zh)。2024 年训练多用 11 条，评分数量没变。选 2019 年，两项分别多八条、两条。切到原样本再切回，检查[旧链接](cash-forecast.html?market=US&sample=additional&exclude=0#zh)和[筛选方法](sec-joint.zh-CN.md)。运行 `node tests/sec-joint.test.mjs`。

打开[日本年报复核名单](jp-reviews.html?year=2023#zh)，核对从 272 份里选 201 份时可能抽到的结果。切换训练结束年份，比较[五种选法](jp-reviews.zh-CN.md)。

首页、盈利配对、现金流预测、韩国盈利预测、研发筛选和选股两页、日本研究两页需要同一版目录和相关脚本。修改后在仓库根目录运行 `node tests/page-assets.test.mjs --write`，核对 HTML 差异。不带参数运行 `node tests/page-assets.test.mjs` 只做检查。导入映射放在第一个模块前，给入口脚本和相关样式表单独加版本号。首页也会读韩国预测脚本。浏览器重新加载前仍可能显示旧网页。复查时让浏览器保留旧脚本，打开新网页，核对目录、研究方法和相关专题链接。

在[转亏率首页](index.html?lossYear=2024#zh)打开[美股对比](profit-spreads.html?market=US&year=2024#zh)。核对 85 对中查全 65 对，切换起初盈利条件再刷新。跳到沪深 2024 财年，原始平均差应为 −1.51。运行 `node tests/profit-spreads.test.mjs` 检查[两种分母](profit-spreads.zh-CN.md)。

查看[美股时间表](profit-pairs.html?market=US&year=2022#zh)，两次分别查全 234 和 240 对。切到六年合计，检查缺失的 358 条里有 257 条查到通知，能打开[核对条件](us-pair-gaps.zh-CN.md)。换市场后用美股入口跳转，焦点应回到这个小节标题。

[上一期首页](index.html?pairYear=2024#zh)按市场打开[盈利配对](profit-pairs.html#zh)。选美股，改变缺失假设再刷新。运行 `node tests/profit-pairs.test.mjs` 检查逐年和六年平均的分母。见[配对和边界](profit-pairs.zh-CN.md)。

[研发表头封面](index.html?listYear=2024&listRule=original#zh)展示[表头如何改变名单](rd-selection.html#zh)。检查沪深名额、更换数量、[上期盈利封面](index.html?story=ranks#zh)、语言和年份切换。运行 `node tests/rd-selection.test.mjs` 核对[固定的收入预测](rd-selection.zh-CN.md)。

在[盈利封面](index.html?rankMarket=CN&rankYear=2024#zh)切换年份和市场后打开[盈利排名](profit-ranks.html#zh)。用 `node --test --test-isolation=none tests/profit-ranks.test.mjs` 检查逐年和均值链接、并列名次与缺失假设。[毛利封面](index.html?story=gross#zh)保留样本和检验选项。见[复算方法](profit-ranks.zh-CN.md)。

用键盘[切换韩国年报筛法](kr-cash.html?view=labels&year=2022#zh)。在最后一个选项按空格，焦点应留在原处，六年评分数变为 8,610。切回中间一项，2022 年有 1,609 家符合预测条件、零个评分，误差处显示横线。运行 `node tests/kr-annual.test.mjs` 核对[三种筛法](kr-annual.zh-CN.md)。

在[韩国盈利预测](kr-cash.html#zh)里播放年份，切换证券代码和公司名的配对规则。按[归档核验说明](kr-cash.zh-CN.md)复算，运行 `node tests/kr-cash.test.mjs` 检验数据校验值、配对数及缺失记录的影响。

在[毛利研究](gross-profit.html#zh)里分别切换预测目标和公司样本。[复算说明](gross-profit.zh-CN.md)列出固定分组，运行 `node tests/gross-profit.test.mjs` 核对两组汇总的校验值。

在[新动力专题](business-mix.html#zh)播放财年、切换财报日期，再看[毛利与资产之比](business-mix.html?at=2025-04-29&year=2024&basis=assets#zh)。原报应只显示两个财年。核对[三份原件](business-mix.zh-CN.md)，运行 `node tests/business-mix.test.mjs`。

首页使用已核对的[分组汇总](rd-results.mjs)、[当年报告](rd-annual.mjs)、[历史对照](rd-cases.mjs)和[预测汇总](decade-data.js)。[复算研发比较](rd-markets.zh-CN.md)后运行 `node --test tests/rd-markets.test.mjs tests/rd-annual.test.mjs`。更换主文时核对 [edition.mjs](edition.mjs) 的表述、样本范围和刊期。执行器插图只作示意，不对应公司的实际产品设计。本站支持跟随系统、浅色和深色模式。为避免图表文字被二次改色遮住，页面[请求 Dark Reader 跳过改色](https://github.com/darkreader/darkreader/blob/main/CONTRIBUTING.md#disabling-dark-reader-on-your-site)。

从[美股 2024 年的研究](growth.html?market=US&year=2024#zh)进入[收入对照](sales.html?market=US&year=2024#zh)。切换算法时，市场和年份保持不变。选前两年可查看没有预测的原因。按[复算说明](sales-control.zh-CN.md)核对结果，再运行 `node --test tests/rd-sales.test.mjs`。

在[管理层讨论](discussion.html?code=601998#zh)里切换抽查样本和全库，查看每年有多少对可比。按公司代码找原件，检查两份年报里讨论的起止位置。用[复算命令](discussion.zh-CN.md)核对汇总，再运行 `node --test tests/discussion.test.mjs`。

从[读年报](reading.html#zh)进入，或搜索[东方电气](reading.html?code=600875#zh)。核对[各行金额](reading-model.mjs)时查看所链接的原页，按[复查步骤](statement-recovery.zh-CN.md)重算[汇总](statement-counts.mjs)。[跨年对照](reading.html?compare=002567#zh)取自[公开比较数](comparatives.mjs)，检查两份公告日期和报表期间。打开[天健集团](reading.html?code=000090#zh)，对照第 91、177 页。切换补查前后和界面语言，核实每个字段仍合计 70 份，待查从 109 项减到 34 项。

搜原代码 600747 或退市板块代码 400078，都能打开[大连大福](exits.html?notice=600747#zh)。按[离线复算步骤](exit-evidence.zh-CN.md)生成[公告名录](exit-notices.mjs)，输入只用已核对的公开文件。公告筛选与上方的到期日图表相互独立。

页面和研究目录由 [library.mjs](library.mjs) 维护。新增入口时补齐两种语言、检查链接，并运行 `node --test tests/*.test.mjs`。生成本地研究报告时继续使用独立页面，不加载站点搜索。

从[联想 2023 年](cash.html?company=lenovo&year=2023#zh)进入。切到[天健集团的同比变化](cash.html?company=tagen&year=2024&view=change#zh)，展开明细，核对金额精度与[原始记录](../artifacts/studies/cash-accounts.csv)。更正抄录后按[说明复算](cash-accounts.zh-CN.md)。

在[经营现金流预测页](cash-forecast.html?market=US&year=2022&test=extra&exclude=1#zh)切换年份、比较方法和共同申报筛选。检查分享链接能否还原这几项。网页只放[汇总误差和记录数](cash-results.mjs)。[离线复算](cash-forecast.zh-CN.md)需要私有输入。

## 代码

Python 新功能放在 [src/quant_alternative_data](../src/quant_alternative_data/)，测试放在 [tests](../tests/)。
[Java 年报核验工具](java-audit.zh-CN.md)是独立的 Maven 模块，放在 [src/java](../src/java/)。

| 目录 | 职责 |
|---|---|
| [collection](../src/quant_alternative_data/collection/) | 检查归档，采集巨潮、SEC 和台股公告 |
| [processing](../src/quant_alternative_data/processing/) | 解析公告索引、识别版本、对比年报文本 |
| [universe](../src/quant_alternative_data/universe/) | 建立股票池、抽取样本、核查月末覆盖情况 |
| [research](../src/quant_alternative_data/research/) | cn_rd 研究 A 股研发（CN1），us_earnings 研究美股业绩（US1），cross_market 研究跨市场传导（X1） |
| [market_baselines](../src/quant_alternative_data/market_baselines/) | 计算只使用行情的基准（M1 和 M2） |
| [evaluation](../src/quant_alternative_data/evaluation/) | 按时点筛选，检验因子，准备回测输入 |

## 旧命令怎么改

在仓库根目录运行右列命令，把原参数接在后面。运行 `python3 -m src.quant_alternative_data --help` 查看全部命令。

| 已移除的入口 | 新命令 |
|---|---|
| `python3 audit_filings.py` | `python3 -m src.quant_alternative_data audit-filings` |
| `python3 review_headers.py` | `python3 -m src.quant_alternative_data review-headers` |
| `python3 cn1.py` | `python3 -m src.quant_alternative_data cn1` |
| `python3 commercial.py` | `python3 -m src.quant_alternative_data commercial` |
| `python3 milestones.py` | `python3 -m src.quant_alternative_data milestones` |
| `python3 -m cn1_holdout.holdout` | `python3 -m src.quant_alternative_data holdout` |
| `python3 -m us1.pilot` | `python3 -m src.quant_alternative_data us1` |
| `python3 x1/compare.py` | `python3 -m src.quant_alternative_data x1` |
| `python3 -m market_baselines` | `python3 -m src.quant_alternative_data baselines` |
| `python3 -m market_baselines.synthetic` | `python3 -m src.quant_alternative_data synthetic` |

直接导入旧入口的脚本也需要更新。在 `src.quant_alternative_data` 下，研发、盲审和证据工具放在 `research.cn_rd`，美股业绩放在 `research.us_earnings`，跨市场比较放在 `research.cross_market`。行情基准使用 `src.quant_alternative_data.market_baselines`。示例文件请使用下方的 artifacts 路径。

## 数据

[artifacts](../artifacts/) 存放随代码一起管理的小型研究材料。examples 是虚构披露，cn1 是研发案例线索，us1 是美股公告和附件记录，x1 分开存放公开案例和合成样本，studies 保存扩样计划及来源表。PDF 原件、盲审表和运行结果放在[仓库外的数据目录](local-archive.zh-CN.md)。

盲审协议中的旧路径是固定标识。程序按[协议](../artifacts/cn1_holdout/protocol.json)核对原始脚本快照、[登记表](../artifacts/studies/filings.csv)、[漏检记录](../artifacts/studies/exceptions.csv)和候选名单。当前脚本只允许更换两处导入。开发时不使用盲审样本。

## 财报解读如何引用原件？

已有巨潮归档时，调用 [cn_pdf.locate 和 verify](../src/quant_alternative_data/collection/cn_pdf.py) 离线核验。传入解析后的公告记录和归档绝对路径，先运行 `number, url, folder = locate(record, root)`，再运行 `receipt = verify(number, url, folder)`。按公告编号和 SHA-256 关联两边的记录，另存发行人、财年和版本。回执的 retrieved_at 只表示取得时间。公开时间和处理完成时间须单独记录，不能用后来补档的时间倒推历史可用性。

财报解读工具返回金额时，应保留页码、币种、原始单位、指标口径和比较期间，单独标记追溯调整。这里约定了后续对接方式，现有命令不会调用财报 Agent。

## 产业星系

[供货网络](galaxy.html#zh)和[年度表](network-ledger.mjs)共用[行业目录](library.mjs)。[半导体](galaxy-model.mjs)、[其他行业](sector-reports.mjs)、[历年补充](sector-history.mjs)和[背景页](network-notes.mjs)逐份记录原件网址、指纹、观察时间和页码。增补记录前运行 [Java 核对](java-audit.zh-CN.md)。财年无法确定实际披露时间。

播放跳过缺样年，拖动、方向键和[直达链接](galaxy.html?sector=medicine&company=688202&year=2021#zh)会保留空年。标签放不下时，可通过下拉菜单选择公司。Three.js 计算旋转，SVG 绘图，星空模式可手动开启。运行 `node tests/galaxy.test.mjs` 核对年度表、时间边界、播放、标签和供货方向。下列命令从仓库根目录在临时目录重建数学模块。保留 [MIT 许可证](vendor/three-LICENSE.txt)。

```sh
out="$PWD/docs/vendor"
build=$(mktemp -d)
(
  cd "$build" || exit 1
  npm install --ignore-scripts --no-audit --no-fund three@0.188.0
  cp node_modules/three/LICENSE "$out/three-LICENSE.txt"
  printf '%s\n' 'export { Vector3 } from "three/src/math/Vector3.js";' 'export { Euler } from "three/src/math/Euler.js";' > math.js
  npm exec --yes --package=esbuild@0.28.2 -- esbuild math.js --bundle --minify --format=esm --outfile="$out/three-math.js"
)
```
