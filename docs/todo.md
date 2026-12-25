# Alternative data research backlog

[简体中文](todo.zh-CN.md) · [A-share research map](directions.md) · [Existing pilot](pilot.md)

Inventory A-share annual reports first. Continue earnings Q&A and R&D milestones as auditable pilots. Pick one market, source and target per experiment. Follow [#4](https://github.com/runchengxie/quant-alternative-data/issues/4) for independent validation of A-share R&D extraction. The original 100 filings remain development data.

[Six-market coverage and expansion](markets.md) · [Ten-year universe and filing intake](universe.md)

## Status and GitHub tasks on 2026-12-25

Reconcile the filing universe and missing versions first. The archive check covered 1,000 distinct PDF hashes across 468 security codes and 997 issuer-years. Of 388 new pairs, 387 yielded text in both years. See the [screening notes](x1.md). The historical pool cannot serve as a market denominator. P0 still needs measured coverage and costs for a complete fiscal year.

| Tracker | Scope | Next check |
|---|---|---|
| P0–P6 below | Data, coverage and daily operations | Complete the 2026 publication window for FY2025 and reconcile missing filings and revisions |
| [#4](https://github.com/runchengxie/quant-alternative-data/issues/4) · 9 items | Independent CN1 validation and follow-up studies | Check sampling and blinded forms against the [frozen protocol](cn1.md), keeping development separate |
| [#6](https://github.com/runchengxie/quant-alternative-data/issues/6) · 22 items | US1, CN1, X1, acceptance, R1–R8, incremental testing and M1–M9 | Review X1 supply direction, dates and counterexamples before measuring incremental value |

The 25 unchecked items here overlap with both issues at different levels of detail. Some have working prototypes. Do not sum these counts or derive a completion rate from them.

## Market-wide A-share research and daily updates

These are targets. Measure coverage by fiscal year and test signals by availability date. Use the P0 gap report to budget collection and compute.

- [ ] P0 Inventory existing storage, market data and filing archives. Check security histories, calendars, prices, adjustments, filing indexes and originals. List rights, owners, gaps, duplicates, free space and incremental costs by source and year. Estimate total costs from one measured fiscal year.
- [ ] P1 Reconstruct issuers required to file each year. Start with FY2016–2025, add FY2011–2015 for fifteen years and assess FY2010 separately. Use historical listing status and reporting duties, including delisted firms, renamings, code changes and multiple listings. Report expected, acquired, parseable and missing issuer counts and rates by year, exchange and industry. Flag unknown denominators. Use the [two top-800 pools](universe.md) only as comparisons.
- [ ] P2 Archive and parse reports. Keep checksums, pages, corrections and withdrawals by issuer, fiscal year, filing and version. Record publication, first observation and processing completion with time zones. Replay only versions meeting all three conditions before cutoff. Use backfills descriptively or from actual availability onward. Sample across years and layouts, reporting table location, field extraction and year-to-year matching errors separately.
- [ ] P3 Register 10–20 candidate indicators. Extend the [annual panel](panel.md), starting with whether R&D progress improves next-period revenue growth forecasts. Then test delays and delivery, changes in management discussion and risk language, and customer and supplier concentration. Specify formulas, lags, missingness, baselines and counterexamples. Tag the 100 development reports, 90 exploratory reports and #4 blind sample separately. Check overlap and isolate holdouts.
- [ ] P4 Measure incremental value. Test operating forecasts first. Require point-in-time evidence for returns. Freeze horizons and rolling out-of-sample windows. On identical dates and securities compare size, valuation, profitability, growth, momentum and available expectations with and without candidate indicators. Report forecast errors, Rank IC before and after industry and size controls, ICIR, decay, turnover and net results. Document multiple testing, delistings, suspensions and null findings. Where timing fails, report coverage gaps only.
- [ ] P5 Validate daily operation. Agree on versions, fields, owners and acceptance commands with market data, factor evaluation, backtest and daily report projects. Trial incremental runs each trading day and log delays, missing records and parsing failures. Test duplicate imports, corrections, recovery and alerts. Reconcile incremental runs with full rebuilds and prevent stale output from appearing current.
- [ ] P6 Expand sources and markets. Add interim and quarterly reports, event filings, earnings calls, investor Q&A and site visits. Follow R1–R7 for patents, hiring, tenders and social media. Verify historical subsidiary links. Under the six-market plan assess 15–20 years for the US and ten each for Hong Kong, Japan and Korea. Continue Taiwan intake. Report actual start dates, rights and gaps per market.

## Pilot status on 2026-12-24

| Track | Evidence so far | Next step |
|---|---|---|
| [US1](us1.md) | 20 releases across ten issuers, ten with stated times. Intel and AMD have two quarters of filing comparisons. | Collect remaining originals and filings. Verify Q&A and price permissions. |
| [CN1](cn1.md) | Ten unseen issuers, three fiscal years and blinded forms are fixed. None of seven Inovance leads confirms delivery for a specific project. | All 30 PDFs passed file checks. Two independent reviews are pending. |
| [X1](x1.md) | [Semiconductor map](https://runchengxie.github.io/quant-alternative-data/industry.html#en) shows five unreviewed cases spanning materials, vaporizers, past customers and an unknown relationship. Both event windows expired. | Review validity dates and identify unlinked controls. |
| [M1 and M2](market-baselines.md) | Synthetic prices test time zones, night sessions and contract rolls. | Verify trading calendars and price data permissions before aligning events. |

## First deliverables

- [ ] **US1 Standalone US stock selection.** Choose ten peers and two adjacent reporting periods. Pair 10-Q, 10-K or 8-K earnings exhibits with licensed call transcripts. Label changes in orders, pricing, inventory and guidance. Separate management responses from analyst questions. Check subsequent revenue growth and separately measure 5- and 20-day industry-relative returns after release. Keep a filings-only baseline when transcripts are missing.
- [ ] **CN1 Standalone A-share selection.** Match CNINFO disclosures with investor relations records, earnings briefings and exchange Q&A from Shenzhen and Shanghai. Separate intent, signed contracts, acceptance, revenue recognition and delays. Deliver paired excerpts and counterexamples before comparing with project milestones in #4. Estimate weights and report results separately by market.
- [ ] **X1 Overseas events mapped to A-shares.** Start with semiconductor equipment. Track changes in capex guidance or orders in the US, Hong Kong, Japan and Korea. Link to A-share customers, suppliers and competitors using relationships public at the time. Record evidence, direction, effective dates and unknowns. Compare overseas industry returns alone, then add disclosures, then company links. Use unlinked peers as controls and distinguish demand growth from competitive pressure.
- [ ] **Acceptance.** Record security and entity IDs, source location, publication and availability timestamps with zones, revisions, model version and human labels. Deliver sanitized examples, missed events and false positives, baseline comparisons and reproducible tests. Small samples test the process only. Freeze industries, dates, windows and unseen firms before scaling. Report missing and delisted firms separately.

## CN1 pilot · What would establish commercial delivery?

- [x] Reproduce the [three manual Inovance matches](pilot.md) as development examples using names and objective judgments. Retain both page ranges and flag ambiguous matches, possible renames, splits and missing rows. Two moved to R&D validation. Unchanged disclosure does not establish a stalled project.
- [x] Separate the reported R&D stage from [evidence of orders, shipment, acceptance and recognized revenue](pilot.md#check-commercial-evidence-separately). Record the project, claim, source version, page, publication and first observation, reviewer and counterevidence. Require a project-specific reference. Leave unsupported claims unknown, including when only segment sales are available.
- [x] Replay the [snapshot rules](rd.md) around each release and correction using synthetic records. Keep the old result until both publication and first observation precede the cutoff. Test a revision, an ambiguous match and a missing date. Withhold undated evidence from replay.
- [ ] Collect real project-level commercial evidence for the three projects, including delays and counterexamples, with an independent second review. None is recorded yet.
- [ ] Document first observation for real sources so they can enter the replay. A retrospective download cannot establish historical availability.
- [ ] Publish a reviewed side-by-side comparison with a counterexample and source links before exposing a versioned public summary. Keep extraction and computation here. Consumers must handle missing fields and stale versions. Validate extraction on unseen issuers under #4 and report matching errors separately from commercial evidence. Do not infer a return signal from this case.

## Follow-up studies

Test each idea in one market before adapting local sources in the other. Check comparability and entity ownership before expanding coverage.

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

- [ ] **Register one R1–R8 study.** Specify permissions, historical coverage and stopping criteria. Prefer R1 or R2. Use authorized public or aggregate data only. Do not publish personal records or restricted material.
- [ ] **Measure incremental value.** Separate pre-open and intraday decisions, use only received versions and start intraday measurement at the next tradable point. Align holidays and daylight saving. On matched samples, compare fundamentals, price, volume, industry and disclosure length controls against augmented models. Report rolling forecast errors, rank correlations and bucket returns. Include turnover, costs and trading restrictions for portfolios. Track null results and multiple testing.

## Additional sources and measures

These are candidates. Record permissions, historical versions, coverage dates, granularity and cost for each. Without historical snapshots, start collecting prospectively. Never backfill from current status. Platform names identify leads only.

| Task | Candidate sources and fields | First test |
|---|---|---|
| R1 Hiring and exports | LinkedIn aggregates, BOSS Zhipin, Zhaopin, 51job, Liepin and annual workforce disclosures. Track new posts, posting survival, education, experience, pay, technical and sales shares, overseas locations and languages | Do overseas sales and support openings predict foreign revenue? Separate expansion from evergreen and duplicate listings |
| R1 Technology networks | CNIPA, PatSnap and incoPat. Track applications, publication, grants and legal status. Deduplicate families and measure stock, grant rates, international reach, diversity, citations and joint applications | Scale by R&D or market cap and test technology shifts against commercialization. Compare grant rates at equal application ages |
| R2–R3 Consumers and attention | Licensed aggregate card spending, app stores, industry panels, Zhihu, financial and government news, public WeChat articles, search and social topics. Link brands, firms, securities and themes. Track unique authors, posts, likes, complaints and persistence | Test engagement against visits before sales. Separate promotions, controversy, reposts and organic demand |
| R4–R5 Orders and plants | China Government Procurement, public resource exchanges, supply-chain and competitor disclosures, infrared temperature, night lights and authorized aggregate plant telecom and traffic activity | Check deliveries against awards relative to sales, repeat orders and activity. Control for weather, neighboring firms and seasonality |
| R6 Culture | Glassdoor, Kanzhun, Maimai, Jobui, public executive histories and workforce mix. Use authorized aggregates with minimum sample sizes | Compare management and pay satisfaction with staff stability. Check selection bias by role and region |
| R6 Disclosure and expectations | Prospectuses, exchange responses, investor meetings, analyst sentiment, forecasts and consensus changes. Track repeated questions, specific evidence, inconsistencies, deadlines and delivery | Check impairments, defaults, earnings revisions and forecast errors. Separate management tone from question tone and control for analyst coverage |
| R7 Sector events | Clinical registration, reimbursement lists, device registration, vehicle suppliers, game licenses and rankings, software releases, consumer filings, robot specifications and chip customer qualification | Measure time from approval or validation to launch, repeat purchases and revenue by sector. Separate delays, termination and lost follow-up |

**Joint tests.** Cross technology, workforce, brand, customer and execution scores with valuation. An optional extension covers 2019–2025 reports from about 100 automation, robotics and semiconductor equipment firms, distinct from the existing 100 reports. Review project matching, stalls and time to commercialization. Check revenue, margins and ROIC over the next two years, then industry-relative returns at 6, 12 and 24 months on matured samples. Keep the independent design in #4 unchanged.

## X1 cross-market and cross-asset tests

Start with M1 semiconductor equipment and M2 copper supply chains. All items are hypotheses. Use the [global-market-research timing plan](https://github.com/runchengxie/global-market-research/blob/main/docs/research/asia-crypto-signals.md) for market data. This project links companies, products and events to test whether operating evidence improves forecasts. Exchange versioned tables with instrument, market, time zone, cutoff, actual availability, units, source and version.

- [ ] M1 Overseas equities. Aggregate overnight US, early Japanese and Korean, and available Hong Kong returns by theme. For semiconductor equipment, does adding customer capex guidance improve supplier rankings over theme returns alone?
- [ ] M2 Commodity futures. Compare copper, crude oil, gold, silver and processing spreads. Use contemporaneous disclosures of products, input costs and hedges to separate producers from users. Test next-quarter margins and within-industry rankings. Flag rolls and assign night sessions to trading dates.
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
