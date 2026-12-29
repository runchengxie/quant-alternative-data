# What changed the gross profit measure at Xiong’an New Power?

[简体中文](business-mix.zh-CN.md) · [Explore the figures](business-mix.html#en) · [Two versions of revenue](revenue-pairs.md)

Other operations contributed 2.99% of FY2024 sales and 22.47% of gross profit. Their gross profit increased by CNY 2.44 million while core gross profit fell by CNY 17.00 million. Both changes raised the share. In FY2025 the share fell to 2.29% despite higher sales from other operations. We picked this case because the archive had two versions of its annual report. It stays outside the single-version comparison.

## What could a reader have calculated on each date?

| Publication | Product breakdown | Group income statement | Revenue and cost note | Group assets |
|---|---|---|---|---|
| 29 April 2025, original FY2024 | [15](https://static.cninfo.com.cn/finalpage/2025-04-29/1223390254.PDF#page=15) | [81](https://static.cninfo.com.cn/finalpage/2025-04-29/1223390254.PDF#page=81) | [154](https://static.cninfo.com.cn/finalpage/2025-04-29/1223390254.PDF#page=154) | [76–77](https://static.cninfo.com.cn/finalpage/2025-04-29/1223390254.PDF#page=76) |
| 23 June 2025, corrected FY2024 | [15](https://static.cninfo.com.cn/finalpage/2025-06-23/1223953081.PDF#page=15) | [81](https://static.cninfo.com.cn/finalpage/2025-06-23/1223953081.PDF#page=81) | [155](https://static.cninfo.com.cn/finalpage/2025-06-23/1223953081.PDF#page=155) | [76–77](https://static.cninfo.com.cn/finalpage/2025-06-23/1223953081.PDF#page=76) |
| 29 April 2026, FY2025 | [15](https://static.cninfo.com.cn/finalpage/2026-04-29/1225251876.PDF#page=15) | [82](https://static.cninfo.com.cn/finalpage/2026-04-29/1225251876.PDF#page=82) | [153](https://static.cninfo.com.cn/finalpage/2026-04-29/1225251876.PDF#page=153) | [77–79](https://static.cninfo.com.cn/finalpage/2026-04-29/1225251876.PDF#page=77) |

Page numbers refer to the PDF. Check the heading on the opening balance sheet page. The parent company has a separate balance sheet. The original FY2024 note already showed CNY 5,675,309.45 of other revenue and CNY 1,112,532.71 of other costs. The original product table assigned all sales to the clean combustion and boiler efficiency segment. A blank category in one classification tells us little about another.

The [correction notice](https://disc.static.szse.cn/disc/disk03/finalpage/2025-06-23/65b0ad27-59d6-4ef0-bac4-ef7d62bd4d58.PDF#page=1) documents the change in the product table. The revised split assigns 97.01% of FY2024 sales to that segment and 2.99% to other activities. Both versions of the group note and the FY2025 comparative show the same FY2024 revenues and costs for the two businesses. The product breakdown and the accounting note can follow different definitions even when the numbers agree.

The deduction line deserves its own check. [Page 8 of the revised FY2024 report](https://static.cninfo.com.cn/finalpage/2025-06-23/1223953081.PDF#page=8) still shows zero deducted. [The detailed note on pp. 155–156](https://static.cninfo.com.cn/finalpage/2025-06-23/1223953081.PDF#page=155) gives a deduction of CNY 5,675,309.45, also shown in [the later comparative on p. 8](https://static.cninfo.com.cn/finalpage/2026-04-29/1225251876.PDF#page=8). We use the revenue and cost note throughout. We do not use the deduction line to reconstruct gross profit.

The FY2023 column comes from the FY2024 accounts. The company describes an earlier consolidation change and a retrospective correction on [page 7](https://static.cninfo.com.cn/finalpage/2025-04-29/1223390254.PDF#page=7). Use the restated opening balance in FY2024. [Page 8 of FY2025](https://static.cninfo.com.cn/finalpage/2026-04-29/1225251876.PDF#page=8) confirms the three closing balances retrospectively. The chart does not claim access to those FY2023 figures at the original filing date. The three publication days do not establish the first time of availability or the time we received a file.

## Why the denominator matters

The question comes from Robert Novy-Marx’s [2010 working paper](https://www.nber.org/papers/w15940) on gross profit relative to assets, published in the [Journal of Financial Economics in 2013](https://www.sciencedirect.com/science/article/pii/S0304405X13000044). We examine one input to a profitability screen at one company. We have no portfolio return estimate.

| Fiscal year | Total gross profit, CNY | Other gross profit, CNY | Group assets, CNY | All gross profit / assets | Core gross profit / same assets |
|---|---:|---:|---:|---:|---:|
| 2023 comparative | 34,865,708.21 | 2,122,579.53 | 783,449,426.25 | 4.45% | 4.18% |
| 2024 | 20,306,084.31 | 4,562,776.74 | 756,173,917.29 | 2.69% | 2.08% |
| 2025 | 57,977,548.66 | 1,326,903.11 | 676,803,785.93 | 8.57% | 8.37% |

Subtract operating cost from operating revenue by line. Divide each gross profit by that line’s sales for its margin. For the contribution, divide other gross profit by total gross profit. For the [alternative view](business-mix.html?at=2026-04-29&year=2024&basis=assets#en), keep year-end group assets fixed and vary only gross profit. A change in the numerator is a sensitivity check. We do not allocate assets to individual business lines. The difference in FY2024 is 0.6034 percentage points before rounding. Figures rounded for display may not add up.

Use [the dated amounts](business-mix-model.mjs) and run `node tests/business-mix.test.mjs`. The model keeps amounts as integer fen. The only case where the product table omits other operations uses a null. Year-on-year changes use the two columns of one note. We checked printed totals on the group statements and notes using Poppler and Apache PDFBox. The two engines read the same original files. An independent reader has yet to verify the classifications.

The [paired forecast comparison](gross-profit.md) applies both ratios to a larger A-share sample and checks industry coverage. It excludes this case. Matching firms on starting profitability in an unseen period would answer a different question and would require dated classifications, publication times and filings for companies that later disappeared.
