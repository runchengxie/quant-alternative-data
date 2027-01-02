# Quantamental Research roadmap

[简体中文](roadmap.zh-CN.md) · [Strategy backlog](todo.md) · [Engineering backlog](engineering-todo.md) · [Reuse log](reuse.md) · [Published research](https://runchengxie.com/quant-fundamental-research/)

We study six research directions: financial reports; business operations and business models; industry and supply chains; alternative data; earnings forecasts and valuation; empirical tests of investment hypotheses. Traditional financial reports and market data are the baseline; alternative data is a sub-direction. What can we learn about a business before the change shows up in price, volume or standard financial metrics? Test each lead against subsequent operating results before asking whether investors could have traded on it. Annual reports can reveal project milestones and customer relationships. They can also help verify what happened later.

| Question | Evidence | Remaining limit |
|---|---|---|
| Can breeders hedge Shuanghui input costs? | The [first study](hog-cycle.md) found no reliable hedge. Discard the old event window because it used future prices. | [HOG-05](todo.md#hog) checks segment costs first. Separate shareholder drawdown from company margins. |
| Do separate working capital items improve cash forecasts? | The sum beat separate items in [six mainland tests](cash-forecast.md). Mean rank errors were 17.804 and 17.963 percentage points respectively. | The US pilot depends on 2022. Operating forecasts do not establish stock returns. |
| Can we follow R&D annually? | Headers matched [73 of 100 filings](pilot.md). Five consecutive matches retained only 8 of 20 issuers. | [Review misses](exceptions.md) to avoid selecting for stable reporting formats. |

## Start with one product line

We propose industrial automation equipment. Use the [Inovance case](pilot.md) to design the review, then test it on companies whose outcomes we have not seen. When a product enters validation, how close is it to reaching a customer?

1. Fix the products, companies, observation dates and next reporting period before reading outcomes. Use [Research Desk](https://github.com/runchengxie/research-desk) to find launches, reporting and authorized video. Check buyers’ award, delivery and acceptance records. Keep delays, cancellations and unresolved cases.
2. Distinguish demonstration, sampling, validation, order, delivery and acceptance. A prototype on stage establishes a demonstration. Count syndicated reports once. Flag unresolved identities, product models or stages. Silence does not establish zero orders.
3. On the same companies and dates, predict whether delivery will be confirmed by the next reporting period. Start with industry, prices, volume and standard accounts. Test news text, video evidence and buyer records separately. Report coverage, false positives, lead time and reversals at each step. Verify outcomes independently so the same story cannot supply both the predictor and its answer.
4. If sample changes or later corrections account for the gain, record the failure and stop. Replicate stable findings in another industry and market. A return test requires a separate plan covering execution time, historical membership, exits, turnover and costs. Retain observations without reliable timing for case review only, subject to rights.

## Working with Research Desk

| Stage | Owner and output |
|---|---|
| Discovery | Research Desk searches its [source catalog](https://github.com/runchengxie/research-desk/blob/main/docs/editorial-sources.md) and [authorized local materials](https://github.com/runchengxie/research-desk/blob/main/docs/local-materials.md). Retain links, excerpts or timecodes. Check automated access for each source. |
| Review | Research Desk maintains [claims, contrary evidence and corrections](https://github.com/runchengxie/research-desk/blob/main/docs/company-events.md). Use the complete `company-events.history.v1` export. A briefing, latest snapshot or model summary cannot replace source evidence. |
| Sample construction | This project checks publication, first observation and version effective times. Map companies, subsidiaries, brands and securities. [Freeze membership and trading sessions](event-study.md). Apply corrections only once they were available. |
| Evidence returned | This project can return [filing references](filings.md) and [annual evidence](annual-evidence.md) to Desk for review. All 48 summaries from 40 reports lack verified receipt times and remain outside historical backtests. |

The existing offline exchange covers part of this workflow. Test real video, hiring and procurement cases for missing fields before proposing changes upstream. Specialized regulatory, patent or satellite data can also come directly from authorized archives. Keep source material and credentials with their owners. Publish only cleared evidence and aggregates. This plan activates no collection, schedules or publishing jobs.

## Research sequence

The sequence below covers the alternative data sub-direction on top of the financial-report and market-data baseline.

| Priority | Backlog | First outcome |
|---|---|---|
| Products and orders | R3 multimedia, R4 procurement and logistics, X1 overseas customer links | Delivery and repeat purchases. Verify suppliers and contracts separately from overseas expansion plans. |
| Talent and technology | R1 vacancies, patents and technical work | Deduplicate listings and use patent publication dates. Compare technical headcount and launch milestones. |
| Demand and distribution | R2 brands, searches, stores and reviews, R7 platform activity and approvals | Visits, sales and retention after separating promotions, advertising and controversies. |
| Capacity and assets | R5 power, night lights and shipping, R8 real estate operations | Output, utilization, occupancy and rent, accounting for seasonality and geography. |
| Management follow-through | R6 governance, staff changes and public commitments | Delivery, postponement and withdrawal against the original scope and deadline. |

Use the [existing research list](todo.md#follow-up-studies) for sources and market comparisons. Prices, rates and volatility in M1–M9 serve as controls or outcomes. Check disclosure rules and coverage separately for mainland China, the US, Hong Kong, Japan and Korea. Report index entries, archived documents and usable observations separately.

## Resuming work

Start with the [engineering backlog](engineering-todo.md). Try existing tools for general collection and parsing. Compare versions, missingness, timing and amounts on identical inputs before replacing code. Prioritize critical checks in Java. Add code only for demonstrated gaps. See [open-source choices](reuse.md#alternative-data-tool-choices).
