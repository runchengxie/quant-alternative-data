# Alternative data research backlog

[简体中文](todo.zh-CN.md) · [A-share research map](directions.md) · [Existing pilot](pilot.md)

Start with earnings Q&A and R&D milestones because both can be checked against the original disclosure. All tasks below are open. Pick one market, source and target per experiment. Follow [#4](https://github.com/runchengxie/quant-alternative-data/issues/4) for independent validation of A-share R&D extraction. The original 100 filings remain development data.

## First deliverables

- [ ] **US1 Standalone US stock selection.** Choose ten peers and two adjacent reporting periods. Pair 10-Q, 10-K or 8-K earnings exhibits with licensed call transcripts. Label changes in orders, pricing, inventory and guidance. Separate management responses from analyst questions. Check subsequent revenue growth and separately measure 5- and 20-day industry-relative returns after release. Keep a filings-only baseline when transcripts are missing.
- [ ] **CN1 Standalone A-share selection.** Match CNINFO disclosures with investor relations records, earnings briefings and exchange Q&A from Shenzhen and Shanghai. Separate intent, signed contracts, acceptance, revenue recognition and delays. Deliver paired excerpts and counterexamples before comparing with project milestones in #4. Estimate weights and report results separately by market.
- [ ] **X1 Overseas events mapped to A-shares.** Start with semiconductor equipment. Track changes in capex guidance or orders in the US, Hong Kong, Japan and Korea. Link to A-share customers, suppliers and competitors using relationships public at the time. Record evidence, direction, effective dates and unknowns. Compare overseas industry returns alone, then add disclosures, then company links. Use unlinked peers as controls and distinguish demand growth from competitive pressure.
- [ ] **Acceptance.** Record security and entity IDs, source location, publication and availability timestamps with zones, revisions, model version and human labels. Deliver sanitized examples, missed events and false positives, baseline comparisons and reproducible tests. Small samples test the process only. Freeze industries, dates, windows and unseen firms before scaling. Report missing and delisted firms separately.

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

## Public evidence

- [CITIC Securities procurement notice, 2026](https://www.citics.com/newsite/xxgs/cgxmjg/202602/t20260210_1208117.html) specifies hiring, patents, analyst sentiment and theme links. Procurement does not establish performance. [China Securities Journal interviews, 2023](https://cs.com.cn/tzjj/jjdt/202307/t20230721_6357154.html) describe supply-chain data and earnings forecasts.
- Sparkline on [intangibles](https://www.sparklinecapital.com/post/intangible-value), [AI investment](https://www.sparklinecapital.com/post/investing-in-ai-navigating-the-hype) and [brands](https://www.sparklinecapital.com/post/superstar-brands) informs R1 and R2.
- [Robeco on earnings calls](https://www.robeco.com/en-uk/insights/2024/08/quant-chart-swings-in-sector-sentiment), [BlackRock on retail and hiring](https://www.blackrock.com/uk/professionals/en/insights/insights-series/alpha-reimagined) and [Acadian on coverage](https://www.acadian-asset.com/investment-insights/systematic-methods/investing-with-big-data) inform comparisons. None of these external studies has been replicated here.
