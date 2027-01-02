# Strategy backlog

[简体中文](todo.zh-CN.md) · [Engineering backlog](engineering-todo.md) · [A-share research map](directions.md) · [Existing pilot](pilot.md)

Track investment hypotheses, operating forecasts and portfolio tests here. Start with R3 and R4 when the evidence is ready. Keep data preparation and tooling in the engineering backlog. Each task has one checkbox across the two lists.

## Buffett in China · 2 January 2027

- [ ] BIC-01　[27 cases](buffett-in-china.md) show sensitivity to spending dates. Trace Qingju collections and Tongli credit before testing net returns on unseen peers.

<a id="hog"></a>

## Strategy exploration · Shuanghui and the hog cycle (paused 2 January 2027)

- [x] Completed the [first study and interactive examples](hog-cycle.md). Compared operating measures, portfolios, rotation and hog price ranks. Separated announcement reactions from T+1 returns. Discard the earlier results because the event window used future prices and counted part of the exit day twice. Public examples use simulated inputs only.

The evidence does not establish a reliable hedge for Shuanghui’s input costs through breeder shares. Resume with HOG-05 to identify the exposure in each business.

- [ ] HOG-05 · Reconcile slaughter and processed meat segments to original filings. Separate quarterly from cumulative figures. Check prices, volumes, frozen inventory write-downs and expenses to explain why gross margin and parent earnings may move in opposite directions.
- [ ] HOG-04 · Add Wens and Haid alongside Muyuan and equal cash weights on matched months. Report losses and drawdowns, isolating months when hog prices surged and Shuanghui fell. During price shocks replace the same share of Shuanghui with Muyuan or cash and include dividends and trading costs in both arms.
- [ ] HOG-06 · Reconstruct breeding sow inventories by release date, retain revisions and compare hog price forecasts with the last known price.
- [ ] HOG-07 · Verify supplier coverage and availability dates. Compare earnings forecast errors with and without industry data. Check first publication dates and test whether spot hog prices and frozen inventory reduce next-quarter Shuanghui margin forecast error against a filings-only baseline.
- [ ] HOG-08 · Measure the gap between procurement and live hog futures prices. Account for rolls, margin and trading costs. Separate procurement hedges from shareholder risk.
- [ ] HOG-01–03 and 09 · Verify historical price release times, freeze rules and retest on unseen periods. Include rebalancing costs, account for overlapping holdings and retain cash controls.
- [ ] HOG-10 and 11 · Verify disclosure times, suspensions and fills at price limits. Compare full event windows with the two-price sample, explain exclusions and retest after costs.

Verify data use and redistribution rights before publishing empirical results.

## Pause point and next priorities (30 December 2026 UTC)

[Research roadmap](roadmap.md) · [Open-source choices](reuse.md#alternative-data-tool-choices) · [R1 through R8](#follow-up-studies)

This backlog spans six research directions: financial reports; business operations and business models; industry and supply chains; alternative data; earnings forecasts and valuation; empirical tests of investment hypotheses. Traditional financial reports and market data are the baseline; alternative data is a sub-direction. The dated entries below retain earlier work and open questions. Verify the archive in the [engineering backlog](engineering-todo.md) first. Prioritize evidence beyond filings for the next new study. This list grants no collection or deployment authorization.

- [ ] **Finish existing work.** The announcement comparison for 40 periods across five companies in Japan and Hong Kong is a draft. Verify documents, dates, accounting changes and controls before completing bilingual methods and tests. Revisit the three-market loss panel, 38 US observations missing amounts, Japanese corrections and Korean filing types. Preserve CN1 holdout isolation.
- [ ] **Test R3 and R4.** Freeze unseen products and companies. Evaluate text, images and buyer records separately. Report false positives, lead time, missed companies and null results. Use the roadmap to sequence R1, R2, R5–R8 and X1.

## Does stronger operating cash flow help a profitable peer avoid a loss?

- [x] [Check losses and earnings gaps](profit-spreads.md). Keep each known side in all 2,556 profitable pairs. Compare 4,084 pairs at fixed earnings margins and drop each recurring code and year in turn.
- [x] Match the Java and Python summaries, test the public missing-outcome bounds independently with NumPy and preserve both [interactive samples](profit-spreads.html#en).
- [ ] Cross-check the optional NumPy panel replay. Trace large differences to the two net income and asset amounts before interpreting the raw mean. Retain every extreme and publish only reviewed aggregates.

## Does cash flow break a close earnings tie?

- [x] [Pair industry peers](profit-pairs.md) before reading cash and outcomes. Java and Python agreed on 4,084 qualifying pairs, including 480 with at least one missing result. Check the optimization against a general matching library and exhaustive cases.
- [x] [Compare all three markets](profit-pairs.html#en). Leave out individual industries and years and vary the missing outcomes. Split the cash gaps after seeing the first results.
- [x] [Trace the 335 open US pairs](us-pair-gaps.md) under the original identifiers. Extending the outcome check recovered 18 records but resolved just 16 pairs. Keep company notices out of the selection.
- [ ] Check 38 missing amounts against original statements. Compare entity and reporting changes against separate evidence. Test the exploratory cash gaps in new samples before drawing selection or return conclusions.

## Can all six Korean forecasts be scored without relying on file names?

- [x] [Read the 40 ZIPs independently](kr-annual.md) in Java and Python. In 5,525 complete records, assets and profit lack the annual label while cash carries it. Reproduce the earlier panel and the names and scores in all three screens.
- [x] [Compare the three annual rules](kr-cash.html?year=2022&view=labels#en). Requiring an explicit label leaves three tests and 4,089 observations. Extending the file rule to every year adds four observations to the original 8,606.
- [ ] Check the actual report type and periods against the original filings, including the six additional FY2022 lines. The batch export alone cannot establish the first public version.

## Does a later joint filing change earlier cash forecasts?

- [x] [Trace the shared 10-K numbers](sec-joint.md) in all the submissions files. Of 148 flagged candidates, four were new to the screen. Count the six observations lost when industry groups became too small.
- [x] [Compare four rules](cash-forecast.html?market=US&sample=additional&joint=dated&test=extra&year=2024#en). Check the dates, company lists and forecasts in Java and Python. The date rule restores two scored observations in six years. Separate items beat the sum in only two tests.
- [ ] Before treating related companies as separate exposures, check original reporting contexts including the legal entity axis and dated evidence of control. Test on a new roster with known receipt dates.

## Do report formats change the companies we pick?

- [x] [Compare the same sales scores](rd-selection.md) with and without the R&D heading requirement in FY2022–24. In 2024, matching the industry and exchange mix alone replaced 101 places. Requiring the heading replaced 110 of 221.
- [x] Rebuild the lists in Java, check missing outcomes and [show both formats](rd-selection.html?rule=both#en). Keep the first sales study and the original screen unchanged.
- [ ] After independent page review, test a content measure on a separate sample. Retain companies without headings and compare with a model that already accounts for exchange and industry. Preserve the reserved issuers and future years.

## Earlier research checks

### 29 Dec 2026 UTC

- [x] [Compare the top fifth in three markets](profit-ranks.html#en). Verify all 66 annual model and delay comparisons, including shared and missing positions. Keep the FY2024 China A reversal and the [post-result sensitivity](profit-ranks.md).
- [ ] Check the selected lists against contemporary filing versions and dated industry membership. Before looking at price outcomes, define investability, delisting proceeds and costs on a new sample.

- [x] [Compare Korean operating cash and next-year profitability](kr-cash.html#en). Verify 40 annual ZIPs and 17,785 broad records. The default rolling sample has 8,606 observations. [Document](kr-cash.md) the code-only check, different comparative amounts and limits for missing outcomes.
- [ ] Recover first disclosures, amendments and issuer continuity for the Korean sample. Do not use the later snapshot to claim a historical trading return.

- [x] Trace the multi-version code. The product table at [Xiong’an New Power](business-mix.html#en) changed while the amounts in the FY2024 note stayed the same. Keep the three files outside the first sample. See the [sources and calculations](business-mix.md).
- [x] [Test gross profit persistence](gross-profit.html#en) on separate samples. The evaluation retained 212 of 714 companies. Of 70 firms with peers, 62 kept the same predicted rank. See [selection, paired errors and the later concentration check](gross-profit.md).
- [ ] Ask a second reader to verify the business definitions and the differing deductions at Xiong’an New Power. Review unmatched currency and scope evidence on the fixed panel separately. Keep this test frozen and use fresh periods for any rule change.

- [x] [Repeat the US cash forecast](sec-cash.md) outside all 191 pilot issuers. Reconcile 325,860 field positions from 5,431 candidates. Excluding shared filing numbers gives 2,577 scored observations from 720 issuers. [Run the comparison with and without shared filings](cash-forecast.html?market=US&sample=additional&test=extra#en).
- [x] Reopen all 42 rejected submission histories. Fifty pages disagree with their index on dates, row counts or both. One other issuer has no matching submissions entry in this archive. Keep all of them out.
- [ ] Resolve the archive inconsistencies against independent dated records. Separately trace the effect of combined captions and later industry codes. Retain the exact-tag forecast and the reserved years unchanged.

### 28 Dec 2026 UTC

- [x] [Compare inventory and sales](inventory.md) for five manufacturers. Of 30 potential comparisons, 27 survive accounting changes. [Compare both measures on the same 21 cases](inventory.html?company=lenovo&year=2024&basis=average#en).
- [x] [Trace inventory categories, orders and write-downs](inventory-mix.md). Advantest omits orders after March 2022. No continuous shipment count was found.
- [x] [Open the 40 reports in Research Desk](annual-evidence.md) as 48 page-linked summaries. Keep the three omissions explicit. All 48 lack verified receipt times and stay out of historical samples.
- [ ] Have a second reader verify the 40 reports and transitions. Check field coverage for a separate US and mainland replication before scoring new cases.

- [x] Trace [24 original group cash flow statements](cash-accounts.md) and 20 annual changes at four companies. [Lenovo’s 2023 adjustments](cash.html?company=lenovo&year=2023#en) absorbed USD 228 million even though inventories fell.
- [x] [Test operating cash forecasts](cash-forecast.md) on 22,127 mainland and 113 US company-years. The sum beat three separate inputs in each of the six mainland tests. [US 2022](cash-forecast.html?market=US&year=2022#en) changes the sign of the primary comparison. Keep all the years that failed the minimum count visible.
- [x] Replayed the [private price diagnostic](cash-prices.md) for the sum, separate inputs and a control adjustment. Checked 36 comparisons and reproduced the earlier result. No returns or stock lists published.

- [ ] Have another reader check the four sets of signed rows and dates directly. Check which combined US captions could support a comparable measure without relabeling the first test.

- [x] [Separate sales history from R&D](sales-control.md) on the original five annual samples in each market. Check four forecasts on the same companies in 2022–24. Adding the original three-year measure to sales history and current R&D raised average error in both samples. [Inspect one year](sales.html?market=US&year=2024#en).

- [x] Checked [64 dated reports from eight companies](annual-accounts.md) with Java and Python. Kept the original sources, later comparisons and both orders of calculation separate. Added a [local Hong Kong title check](java-audit.md).
- [ ] Verify the transcribed pages independently, including [Capcom’s simultaneous definitions](spending.html?company=capcom&year=2022#en). Check merger histories and changed fiscal ends before turning an index match into a time series.

- [x] [Compare R&D, sales growth and mainland valuations](rd-markets.md). Java and Python agree for all ten market-years. The sign depends on the denominator. Read the [Japan and Hong Kong cases](spending.html#en) including two scopes for one Capcom fiscal year. The front page now opens the investment question. Earlier date and exit evidence remain under data checks.
- [ ] Reconstruct membership, first filings and comparable R&D definitions for Japan and Hong Kong. Check the rights for each input separately. Keep the eight cases outside any statistical claim.
- [ ] Reserve FY2026–30 and subsequent operating outcomes. Freeze separate protocols before looking. Document executable exits and check independent data before any claim about returns.

### 26 Dec 2026 UTC

- [x] [Ten-year study](decade.md) screens structured FY2016–25 mainland financials. R&D and cash protocols at 083f537 and c93a476. Independently recomputed 44 correlation pairs and eight forward tests. Price diagnostics stay local.
- [x] [International comparison](international.md) covers two database vintaging rules, two HK annual reports and two global-market-research daily receipts. Updated the [reuse log](reuse.md).

## Tracking earlier issues

The nine tasks from [issue #4](https://github.com/runchengxie/quant-fundamental-research/issues/4) follow in order. The 22 tasks from [issue #6](https://github.com/runchengxie/quant-fundamental-research/issues/6) appear under first deliverables (four), follow-up studies (R1–R8 and incremental testing) and cross-asset tests (M1–M9). Issue closure records migration only. Choose one independent deliverable at a time. When checking it off, include the commit, verification results, remaining gaps, data permissions and coverage, timing, reproduction steps and result links. Publish only authorized indexes, methods, examples and aggregates.

## Independent CN1 validation and fundamental tests

Original baseline `66191a4`. See the [research map](directions.md), [study design](rd.md) and [27 missed reports](exceptions.md). Reserve the 100 FY2021–25 reports from 20 issuers for development. Rule design and review shared evidence, so these results cannot establish model improvement, fundamental predictability or returns.

- [x] Freeze the development baseline. The [protocol](../artifacts/cn1_holdout/protocol.json) in `ba90602` uses base `fb640b5` and Poppler 26.12.0 with `pdftotext -layout -enc UTF-8`. Strip whitespace and check 研发投入, 项目进展 and the header 主要研发项目名称项目目的项目进展. The union also accepts both 主要研发 and 拟达到 within 40 characters on either side of 项目目的 or 研发目的. At `7985aac`, `python3 -B -m unittest` passed 317 tests. Replaying the hash-matched `review_headers.py` on 100 originals yielded 73 exact and 93 nearby matches, with 95 candidates in the union.
- [x] Freeze selection before inspecting results. The [draw](cn1.md) selected ten unseen general machinery issuers with three consecutive reports each for FY2023–25. Record announcement URLs, publication and revision dates, first observation, fingerprints and missing reasons by version. All 30 files were checked on 2026-12-24 (`5e49dd0`). Retrieval cannot establish earlier availability.
- [x] Freeze [label instructions and two blinded forms](cn1.md) at `ba90602`. Distinguish planning, development, validation, customer acceptance, pilot production, award, batch delivery and termination. Preserve unknowns, renames and missing follow-ups. Keep future returns, predictions and the other person's answers hidden. This covers preparation only.
- [ ] Complete independent acceptance. Reproduce the sample with `holdout draw` and validate the manifest and both forms against the [field guide](cn1.md). Check issuer separation, unique notices and recorded gaps. Sampling and validation tests exist. Two independent reviews, independence checks and adjudication remain pending.
- [ ] Compare keywords, the union rule and a frozen model on identical pages. Report table recall, stage accuracy, false delivery claims, time and cost. Separate disagreements and parsing failures.
- [ ] Build point-in-time project histories. Measure progression rates, time to first delivery and stalled shares. Keep absent disclosures missing and never backfill revisions.
- [ ] Hold firms and years fixed. Compare next-year revenue growth errors for a fundamentals and price-volume baseline, then add disclosure count and length, then project progress.
- [ ] Separately test subsequent 12-month industry-adjusted returns, turnover and costs on matured observations. Record suspensions, price limits and other trading restrictions.
- [ ] Introduce hiring, patents, contract awards, brand and social data one at a time. Rerun benchmarks on identical coverage and synchronize reviewed results and limitations across both languages and the research site.

## A-share indicator tests

See [engineering](engineering-todo.md) for P0–P2 and P5–P6.

- [x] P3 Registered 12 indicators in [the study plan](annual-review.md) at 7c8add9. Checks at 231203e verified separation across 60 development, exploration and blind codes. Start with A1. Extraction and forecasting remain in P4.
- [ ] P4 Measure incremental value. Test operating forecasts first. Require point-in-time evidence for returns. Freeze horizons and rolling out-of-sample windows. On identical dates and securities compare size, valuation, profitability, growth, momentum and available expectations with and without candidate indicators. Report forecast errors, Rank IC before and after industry and size controls, ICIR, decay, turnover and net results. Document multiple testing, delistings, suspensions and null findings. Where timing fails, report coverage gaps only.

## Pilot status on 2026-12-25

| Track | Evidence so far | Next step |
|---|---|---|
| [US1](us1.md) | 20 releases across ten issuers, ten with stated times. Intel and AMD have two quarters of filing comparisons. | Collect remaining originals and filings. Verify Q&A and price permissions. |
| [CN1](cn1.md) | Ten unseen issuers, three fiscal years and blinded forms are fixed. None of seven Inovance leads confirms delivery for a specific project. | All 30 PDFs passed file checks. Two independent reviews are pending. |
| [X1](x1.md) | [Semiconductor map](https://runchengxie.com/quant-fundamental-research/industry.html#en) shows six unreviewed cases including SmartSens as a buyer from TSMC. Both event windows expired. | Review validity dates and identify unlinked controls. |
| [M1 and M2](market-baselines.md) | Synthetic prices test time zones, night sessions and contract rolls. | Verify trading calendars and price data permissions before aligning events. |

## First deliverables

- [ ] **US1 Standalone US stock selection.** Choose ten peers and two adjacent reporting periods. Pair 10-Q, 10-K or 8-K earnings exhibits with licensed call transcripts. Label changes in orders, pricing, inventory and guidance. Separate management responses from analyst questions. Check subsequent revenue growth and separately measure 5- and 20-day industry-relative returns after release. Keep a filings-only baseline when transcripts are missing.
- [ ] **CN1 Standalone A-share selection.** Match CNINFO disclosures with investor relations records, earnings briefings and exchange Q&A from Shenzhen and Shanghai. Separate intent, signed contracts, acceptance, revenue recognition and delays. Deliver paired excerpts and counterexamples before comparing with project milestones in the CN1 checklist. Estimate weights and report results separately by market.
- [ ] **X1 Overseas events mapped to A-shares.** Start with semiconductor equipment. Track changes in capex guidance or orders in the US, Hong Kong, Japan and Korea. Link to A-share customers, suppliers and competitors using relationships public at the time. Record evidence, direction, effective dates and unknowns. Compare overseas industry returns alone, then add disclosures, then company links. Use unlinked peers as controls and distinguish demand growth from competitive pressure.
- [ ] **Acceptance.** Record security and entity IDs, source location, publication and availability timestamps with zones, revisions, model version and human labels. Deliver sanitized examples, missed events and false positives, baseline comparisons and reproducible tests. Small samples test the process only. Freeze industries, dates, windows and unseen firms before scaling. Report missing and delisted firms separately.

## CN1 pilot · What would establish commercial delivery?

- [x] Reproduce the [three manual Inovance matches](pilot.md) as development examples using names and objective judgments. Retain both page ranges and flag ambiguous matches, possible renames, splits and missing rows. Two moved to R&D validation. Unchanged disclosure does not establish a stalled project.
- [x] Separate the reported R&D stage from [evidence of orders, shipment, acceptance and recognized revenue](pilot.md#check-commercial-evidence-separately). Record the project, claim, source version, page, publication and first observation, reviewer and counterevidence. Require a project-specific reference. Leave unsupported claims unknown, including when only segment sales are available.
- [x] Replay the [snapshot rules](rd.md) around each release and correction using synthetic records. Keep the old result until both publication and first observation precede the cutoff. Test a revision, an ambiguous match and a missing date. Withhold undated evidence from replay.
- [ ] Collect real project-level commercial evidence for the three projects, including delays and counterexamples, with an independent second review. None is recorded yet.
- [ ] Document first observation for real sources so they can enter the replay. A retrospective download cannot establish historical availability.
- [ ] Publish a reviewed side-by-side comparison with a counterexample and source links before exposing a versioned public summary. Keep extraction and computation here. Consumers must handle missing fields and stale versions. Validate extraction on unseen issuers under the CN1 protocol and report matching errors separately from commercial evidence. Do not infer a return signal from this case.

## Follow-up studies

Test each idea in one market before adapting local sources in the other. Check comparability and entity ownership before expanding coverage.

- [ ] R1 Talent flows, hiring and technical output
- [ ] R2 Trademarks, brand searches and consumer demand
- [ ] R3 Social posts, images, videos and product delivery
  - [x] [Check complete claim histories](event-study.md) and [return selected filing references](filings.md) offline. Synthetic tests retain the disputed correction and count one filing across two codes.
  - [x] [Pin expected IDs, sessions and input versions](event-study.md). Both commands reproduced the previous results for 20 releases and rejected a changed panel or a missing open. Scoring requires a matching lock.
  - [A first timing check](event-study.md) covers US semiconductor earnings. Obtain contemporaneous, authorized product delivery evidence and freeze an independent sample before comparing forecasts.
- [ ] R4 Tenders, repeat orders, shipping and supply chains
- [ ] R5 Industrial activity, satellite observations and capacity
- [ ] R6 Governance, organization and management commitments
- [ ] R7 Platform network effects and product approvals
- [ ] R8 REITs, operating cash flow and cross-asset controls

| ID | US inputs | A-share mapping and local inputs | Validation |
|---|---|---|---|
| R1 Talent and technology | AI claims, job skills, pay, turnover and patents | Subsidiary hiring, headcount mix, inventions, software registrations, standards and papers | Compare future R&D staff and product milestones. Deduplicate jobs and use patent publication dates |
| R2 Brand demand | Trademarks, search share, web visits, app downloads, stores and authorized spending aggregates | Brand licenses, Baidu Index, e-commerce ranks, prices and reviews | Match owners to segment sales and margins. Exclude promotions and controversies |
| R3 Multimodal evidence | News, launches, video captions, frames and engagement | Stock forums, Weibo, Bilibili, Douyin, Xiaohongshu, WeChat Channels, trade shows and livestreams | Timestamp product and delivery evidence. Compare text with text plus frames. Remove ads and reposts |
| R4 Orders and supply chains | Government contracts, customer concentration, trade and shipping | Tenders, public procurement, environmental assessments, customs, ports, freight and supplier purchases | Check cancellations, consortium shares, repeat orders and later cash flow. Keep industry totals separate from firm data |
| R5 Capacity and activity | Night lights, weather, sensors and licensed aggregate visits | Industrial power use, utilization, inventory and plant heat | Check output and orders controlling for holidays, weather and nearby sites |
| R6 Governance and workforce | Executive turnover, employee reviews, litigation and regulatory filings | Exchange inquiries, penalties, share pledges, legal risk and institutional visits | Test delivery against promises and earnings surprises. Control for self-selection and attention |
| R7 Platforms and products | Active users, merchant retention and medical approvals | Partners, vehicle catalogs, certification and releases | Check two-sided growth, repeat purchases and time from approval to sales |
| R8 REITs and real assets | Comparable rents, occupancy, lease expirations and visits | Logistics occupancy, toll traffic and operating disclosures | Predict cash flow by asset type. Treat commodity, crypto and REIT prices as cross-asset controls |

- [x] [R1 registered](annual-review.md) at 7c8add9 for authorized aggregate annual workforce disclosures. Three fiscal years cannot support a rolling test. The empirical R1 study remains open.
- [ ] **Measure incremental value on matched rolling samples.** Separate pre-open and intraday decisions, use only received versions and start intraday measurement at the next tradable point. Align holidays and daylight saving. On matched samples, compare fundamentals, price, volume, industry and disclosure length controls against augmented models. Report rolling forecast errors, rank correlations and bucket returns. Include turnover, costs and trading restrictions for portfolios. Track null results and multiple testing.

## Additional sources and measures

These are candidates. Record permissions, historical versions, coverage dates, granularity and cost for each. Without historical snapshots, start collecting prospectively. Never backfill from current status. Platform names identify leads only.

| Task | Candidate sources and fields | First test |
|---|---|---|
| R1 Hiring and exports | LinkedIn aggregates, BOSS Zhipin, Zhaopin, 51job, Liepin and annual workforce disclosures. Track new posts, posting survival, education, experience, pay, technical and sales shares, overseas locations and languages | Do overseas sales and support openings predict foreign revenue? Separate expansion from evergreen and duplicate listings |
| R1 Technology networks | CNIPA and licensed patent databases. Track applications, publication, grants and legal status. Deduplicate families and measure stock, grant rates, international reach, diversity, citations and joint applications | Scale by R&D or market cap and test technology shifts against commercialization. Compare grant rates at equal application ages |
| R2–R3 Consumers and attention | Licensed aggregate card spending, app stores, industry panels, Zhihu, financial and government news, public WeChat articles, search and social topics. Link brands, firms, securities and themes. Track unique authors, posts, likes, complaints and persistence | Test engagement against visits before sales. Separate promotions, controversy, reposts and organic demand |
| R4–R5 Orders and plants | China Government Procurement, public resource exchanges, supply-chain and competitor disclosures, infrared temperature, night lights and authorized aggregate plant telecom and traffic activity | Check deliveries against awards relative to sales, repeat orders and activity. Control for weather, neighboring firms and seasonality |
| R6 Culture | Glassdoor, Kanzhun, Maimai, Jobui, public executive histories and workforce mix. Use authorized aggregates with minimum sample sizes | Compare management and pay satisfaction with staff stability. Check selection bias by role and region |
| R6 Disclosure and expectations | Prospectuses, exchange responses, investor meetings, analyst sentiment, forecasts and consensus changes. Track repeated questions, specific evidence, inconsistencies, deadlines and delivery | Check impairments, defaults, earnings revisions and forecast errors. Separate management tone from question tone and control for analyst coverage |
| R7 Sector events | Clinical registration, reimbursement lists, device registration, vehicle suppliers, game licenses and rankings, software releases, consumer filings, robot specifications and chip customer qualification | Measure time from approval or validation to launch, repeat purchases and revenue by sector. Separate delays, termination and lost follow-up |

**Joint tests.** Validate each source separately first. For a single target, cross technology, workforce, brand, customer and execution scores with valuation. An optional extension covers 2019–2025 reports from about 100 automation, robotics and semiconductor equipment firms, distinct from the existing 100 reports. Review project matching, stalls and time to commercialization. Check revenue, margins and ROIC over the next two years, then industry-relative returns at 6, 12 and 24 months on matured samples. Keep the independent design in the CN1 checklist unchanged.

## X1 cross-market and cross-asset tests

Start with M1 semiconductor equipment and M2 copper supply chains. All items are hypotheses. Use the [global-market-research timing plan](https://github.com/runchengxie/global-market-research/blob/main/docs/research/asia-crypto-signals.md) for market data. This project links companies, products and events to test whether operating evidence improves forecasts. Exchange versioned tables with instrument, market, time zone, cutoff, actual availability, units, source and version.

- [ ] M1 Overseas equities. Aggregate overnight US, early Japanese and Korean, and available Hong Kong returns by theme. For semiconductor equipment, does adding customer capex guidance improve supplier rankings over theme returns alone?
- [ ] M2 Commodity futures. Compare copper, crude oil, gold, silver and processing spreads. Use contemporaneous disclosures of products, input costs and hedges to separate producers from users. Test next-quarter margins and within-industry rankings. Flag rolls and assign night sessions to trading dates.
  - See the [hog supply chain study](#hog).

- [ ] M3 Equity index futures. Align cash and futures hours and control for dividends and expiry. Test basis changes for index direction and separately compare high- and low-beta stocks.
- [ ] M4 Sovereign bonds and rates. Test yield and curve slope changes separately. Group by refinancing needs and valuation and compare growth with value.
- [ ] M5 FX. Compare onshore and offshore renminbi rates and dollar moves. Separate export revenue, imports, foreign debt and hedges. Validate against FX gains and earnings revisions.
- [ ] M6 Corporate credit. Match maturities for credit spreads and verify issuer, guarantor and listed parent links. Test risk events against debt schedules and exclude stale quotes.
- [ ] M7 Crypto. Separate BTC and ETH overnight, weekend and holiday returns and volatility. Control for window length and US returns. Test broad risk appetite first, then firms with disclosed exposure separately.
- [ ] M8 REITs. Separate traded prices from operating disclosures. Control for rates and compare occupancy, rents, traffic and distributable cash flow by asset type such as logistics parks and toll roads. Verify economic ownership.
- [ ] M9 Options and volatility. Match tenor and moneyness and remove illiquid quotes. Test implied volatility, skew and term structure against future volatility and drawdowns. Evaluate direction separately.

Compare a domestic price and volume baseline, then add market signals, then company events or exposures. Stop at the second step for market-only hypotheses. Run rolling tests on matched dates and instruments, separating pre-open from intraday decisions. Report index direction, industry ranks, stock ranks or operating outcomes separately. Log gaps, trading constraints and negative findings. Never reconstruct early trading from same-day closes when timestamps are missing.

## Public evidence

- [CITIC Securities procurement notice, 2026](https://www.citics.com/newsite/xxgs/cgxmjg/202602/t20260210_1208117.html) specifies hiring, patents, analyst sentiment and theme links. Procurement does not establish performance. [China Securities Journal interviews, 2023](https://cs.com.cn/tzjj/jjdt/202307/t20230721_6357154.html) describe supply-chain data and earnings forecasts.
- Sparkline on [intangibles](https://www.sparklinecapital.com/post/intangible-value), [AI investment](https://www.sparklinecapital.com/post/investing-in-ai-navigating-the-hype) and [brands](https://www.sparklinecapital.com/post/superstar-brands) informs R1 and R2.
- [Robeco on earnings calls](https://www.robeco.com/en-uk/insights/2024/08/quant-chart-swings-in-sector-sentiment), [BlackRock on retail and hiring](https://www.blackrock.com/uk/professionals/en/insights/insights-series/alpha-reimagined) and [Acadian on coverage](https://www.acadian-asset.com/investment-insights/systematic-methods/investing-with-big-data) inform comparisons. None of these external studies has been replicated here.
