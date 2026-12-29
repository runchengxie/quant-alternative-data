# What transfers across markets?

[简体中文](international.zh-CN.md) · [A-share tests](decade.md) · [Reuse review](reuse.md)

The cash signal has the same direction in the Chinese and US retrospective comparisons. Neither sample establishes live alpha. Do not pool coefficients, issuer counts or currencies. The Hong Kong cases test accounting definitions only.

## Lower error and better selection

The [same top-fifth test](profit-ranks.html?year=mean#en) improved forecast accuracy every year in all three markets. Only China A had a positive six-year mean change in selected profitability under every placement of missing results. The [FY2024 exception](profit-ranks.md) shows why a better average forecast can still produce a slightly worse list. No stock returns enter this comparison.

## Japan · From the report date to a decision time

For March 2017–25 year-ends, [waiting three months](jp-ledger.html#en) included 1,279 more reports than waiting 90 days. None had been submitted before the open on June 30. Of those, 248 arrived at or after the normal close. Keep [filing times](jp-ledger.md), earnings releases and download receipts separate. The 99 archived report pairs support a reading check only.

## Korea · ten annual exports per statement

The [Korean study](kr-cash.html#en) uses the same cash-minus-profit question on local consolidated accounts. A forecast based on profit alone missed next year’s adjusted rank by 16.867 points. Adding cash less profit cut that error by 0.218 and adding cash directly cut it by 0.473. The [six annual comparisons](kr-cash.md) use a narrower baseline than the mainland study, which also adjusts for market variables. Comparing the sizes of the reductions across markets would conflate the question with the starting model. We have no full series of filing vintages for Korea.

## Three outside ideas, three decisions

- [Sparkline, International Intangible Value](https://www.sparklinecapital.com/post/international-intangible-value) motivates checking whether intangible measures transfer. We keep local accounting and sample dates separate. The expense proxy covers only one aspect of intangible investment.
- [AQR, Quality Minus Junk](https://www.aqr.com/Insights/Research/Working-Paper/Quality-Minus-Junk) separates quality from the price paid for it. We compare cash support conditional on profitability. The US trial lacks valuation controls and cannot confirm the Chinese specification.
- [Research Affiliates, Why Value, Quality, and Momentum Belong Together](https://media.researchaffiliates.com/1110_why_value_quality_and_momentum_belong_together_50c51ed6c0.pdf) motivates checking the incremental contribution after valuation and momentum in China. We do not import any manager’s weights or claimed returns.

## United States · ten fiscal years

SimFin USA snapshot dated 7 July 2026. Use USD December 31 general-company statements, one record per SimFinId and year. Use year-end Q4 balance stocks and FY flows. R&D expenses have a negative sign in this source. Exclude positive entries and blanks. The snapshot ends at FY2024 for these December income statements. It cannot supply FY2025 outcomes.

| FY | Latest positive revenue | Cash pairs | R&D pairs | Date-screened cash before grouping |
|---|---:|---:|---:|---:|
| 2015 | 2013 | 1910 | 564 | 1 |
| 2016 | 2100 | 1991 | 604 | 9 |
| 2017 | 2198 | 2072 | 625 | 13 |
| 2018 | 2285 | 2142 | 640 | 22 |
| 2019 | 2410 | 2270 | 665 | 0 |
| 2020 | 2640 | 2425 | 701 | 0 |
| 2021 | 2636 | 2311 | 709 | 0 |
| 2022 | 2531 | 2172 | 764 | 0 |
| 2023 | 2346 | 1927 | 709 | 0 |
| 2024 | 2040 | 0 | 0 | 0 |

Compare next-year operating results with the [same two formulas](decade.md). Adjust ranks for snapshot industry and one contemporaneous baseline (net income/assets or R&D/revenue). Require five observations per industry and 30 per year. Latest revised figures give mean partial rank correlations of +0.141 (nine positive years of nine) and −0.059 (one of nine). Static industry membership and revisions leak information. Requiring publication after period end and recorded revision on or after publication, both by the following May 31 for each statement, leaves zero testable years. Missing original vintages cannot be recovered by dropping a date filter. This is a sensitivity test, not an investment result.

### Use original SEC accessions

The [annual comparison](vintages.html#en) fixes 185 identities across sources. For FY2020, there are 160 pairs in the latest database snapshot, 159 with first publication dates restricted and zero with revision dates also restricted. Original 10-K accessions yield 114 pairs. A later revision date does not prove the number changed.

The primary SEC study retains one extra issuer without a unique database match. Across 1,006 cash pairs the mean adjusted rank correlation is +0.246. Nine raw years are negative and all ten adjusted years are positive. For R&D and growth, 602 pairs yield eight negative adjusted years averaging −0.101. Selection uses FY2020 filings and later industry codes. See [sample, limits and reproduction](us-vintages.md).

## Hong Kong · FY2024 and FY2025

Use consolidated profit including minorities and year-end total assets from the FY2025 comparative tables. Confirm cash flow separately. Tencent reports in millions of CNY and SMIC in thousands of USD.

| Issuer | Profit and assets | Operating cash flow | (Cash − profit) / assets | Profit / assets |
|---|---|---|---|---|
| Tencent | [p.4](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0409/2026040901231.pdf#page=4) | [p.139](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0409/2026040901231.pdf#page=139) | 3.48% → 3.59% | 11.03% → 11.27% |
| SMIC | [p.18](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0408/2026040801181.pdf#page=18) | [p.28](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0408/2026040801181.pdf#page=28) | 4.97% → 4.22% | 1.48% → 1.89% |

SMIC’s cash measure fell while profitability rose. Different investment cycles, working capital and depreciation can affect these measures. Do not infer causation. The cases use later comparatives and cannot be traded retrospectively.

## Provider gate and replication

The global-market-research offline verifier (144bbf8) verified retained US and HK daily snapshot bytes. Both start on 3 January 2023 and end on 20 October 2026, with ten names and one benchmark each. Both remain blocked for strategy evidence. Historical membership, identities, corporate actions, availability, ownership provenance and holdout governance lack acceptance. No connection or acquisition was used. No raw prices are published.

Run the HK case alone or supply a licensed SimFin archive and its external manifest digest. The US command requires zstd. Retain aggregate output privately.

```sh
python -B -m src.quant_alternative_data international
python -B -m src.quant_alternative_data international --us "$USA_ARCHIVE" --sha256 "$USA_SHA256"
```
