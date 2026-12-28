# Does a bigger R&D budget buy more growth?

[简体中文](rd-markets.zh-CN.md) · [Compare two samples](growth.html#en) · [Read eight sets of accounts](spending.html#en) · [Research backlog](todo.md)

Companies that spent a larger share of sales on R&D tended to grow sales faster in the following year in both samples. But once we accounted for industry and current spending intensity, the three-year measure was associated with slower growth. Scaling each year's expenses by its own sales took the five-year average close to zero. These results give little reason to buy or sell a stock on the strength of past R&D alone.

## Why look back three years?

It can take years to sell a new product. The income statement records the current period's expenses. Do earlier budgets tell us more about future sales? Even if they do, investors may already be paying for it.

[Sparkline’s work on intangible value](https://www.sparklinecapital.com/post/intangible-value) asks how conventional valuation treats intangible investment. Its [16 April 2024 international study](https://www.sparklinecapital.com/post/international-intangible-value) also covers Japan and China. We test one narrower idea independently, using expensed R&D. We do not estimate brands, human capital or total intangible assets, or replicate Sparkline’s portfolios.

## Five fiscal years in common

Each estimate is the equal-weight mean of annual rank correlations with next-year sales growth. Positive values mean the rankings tend to move together. The six comparisons in a column use the same eligible pairs. Firms can appear in more than one year. Correlations are unitless.

| FY2020–24, outcomes through FY2025 | Mainland A shares | US original 10-K sample |
|---|---:|---:|
| Firm-years at formation | 16,295 | 419 |
| Comparable firm-years | 16,108 | 400 |
| Current R&D divided by sales | +0.095 | +0.266 |
| Three years of R&D over latest sales | +0.069 | +0.247 |
| Adjust for industry | +0.065 | +0.259 |
| Also adjust for current R&D intensity, our primary test | −0.079 | −0.132 |
| Use each year’s sales, keeping both adjustments | +0.016 | +0.015 |
| Also adjust for current sales growth | −0.036 | −0.073 |

Let D be R&D expense and S be sales. Subscripts count years back. Compare (D + 0.8D₁ + 0.64D₂) / S with D/S + 0.8D₁/S₁ + 0.64D₂/S₂. Both use the same weights. A fall in current sales inflates all three terms in the first measure and only one directly in the second. Slowing growth can also influence spending. We cannot establish causality.

- Rank within a market and year. Ties get average ranks. For industry adjustment, subtract each industry's average from each rank. Regress both the measure and the outcome on the remaining controls in those ranks. Correlate the two residuals. Require at least five firms per industry and 30 per year. Leave missing values blank.
- For the chart, use only information required at formation. Remove industries with fewer than five firms. Sort on the primary R&D residual, breaking ties by security identifier. Take the top and bottom fifths, rounding down, with at least six firms each. Keep the places of firms with missing future sales. Take the median among those observed, then average those five annual medians. High and low averaged 3.92% and 7.59% in China and 6.91% and 12.55% in the US. Differences use unrounded numbers. The order reversed in the [2022 US sample](growth.html?market=US&year=2022#en). The two medians were 11.56% and 10.54%. Across all 82 comparable firms that year, including the middle groups, the primary rank correlation was slightly negative (−0.014).
- For correlations, screen industries again and rerank firms with observed outcomes, including the middle three fifths. Dropping one year at a time gives primary means of −0.091 to −0.071 in China and −0.161 to −0.103 in the US. The [original A-share study](decade.md) used a longer list of controls and yielded −0.034. The [eight-year US comparison](us-vintages.md) also includes earlier fiscal years.

## How much could already be in the price?

All 16,295 mainland observations had positive trailing price-to-sales ratios at the end of the following May. After industry adjustment, average rank correlations with that multiple were +0.406 for current R&D intensity and +0.428 for the three-year measure. Further adjusting the latter for current intensity left +0.146. These estimates measure ordering. They cannot tell us a percentage premium. Both ratios use sales, measured over different periods.

A separate check starts at the close on the first trading day in June, looking at adjusted price changes over three and twelve months. We charge 25 basis points for each entry and exit on both sides. The twelve-month average difference between high and low was positive after costs on observed prices. It turned negative when missing exits lost 100% on the high side and gained 100% on the low side. Short losses can exceed this assumption. Recoveries, price limits, stock borrow, capacity and failed trades remain unresolved. Price records and estimates stay private. The [exit review](exits.html#en) used the earlier full controls and cannot document every holding under the new grouping.

## Who is in each sample?

We retain [Shanghai and Shenzhen nonfinancial firms](decade.md) outside the blind list. The original screen uses historical industry assignments, market capitalisation and other fields, including an entry quote in June. The US study draws on [186 original filers](us-vintages.md) selected by FY2020 across five two-digit SIC groups. Both studies use December year ends, reports dated by the following May 31, three years of positive sales and nonnegative R&D. Missing or nonpositive next-year sales give no growth observation. Almost half the next fiscal year has elapsed by May 31. The outcome includes months that have already passed.

This is a follow-up after seeing earlier findings. On 28 December 2026, at base `1b9a51f`, we recorded the common years, weights, denominator test, costs and issuer list before running this comparison. We retained that plan and input fingerprints. No firms were substituted to improve a result. Industries, vintages and listing status can still introduce bias. Five years cannot establish significance. We keep separate rankings because the universes and industry definitions differ. The two implementations check calculations on shared inputs.

## Eight examples from Japan and Hong Kong

The [source index](../artifacts/studies/rd-disclosures.csv) records fiscal ends in 2018–25, source years, units and originals. Dates refer to exchange publication in Hong Kong, filing for Japanese securities reports and the [integrated report release](https://www.tel.com/news/sustainability/2026/20260915_001.html) for Tokyo Electron. Unverified dates stay blank. Costs are positive magnitudes even when expenses carry a negative sign. We use consistent units within a firm and do not translate currencies.

- [Nintendo](spending.html?company=nintendo&year=2025#en) reports combined administrative and manufacturing R&D in note 3 to the consolidated accounts. First hold sales at the prior year's level, then substitute this year's sales. Higher spending added about 0.36 percentage points to the ratio and lower sales added 3.74. The order of substitution affects the split.
- [Capcom](spending.html?company=capcom&year=2022#en) reported ¥1,877 million of administrative R&D in June 2022. The June 2023 comparison included manufacturing and showed ¥29,862 million for the same year. Sales were ¥110,054 million in both. The chart links both filings and keeps periods of different scope apart.
- Tokyo Electron and Advantest use issuer histories. Lenovo and all four Japanese companies close in March. Tencent, Xiaomi and NetEase close in December. We use net revenues for NetEase. Some history predates Hong Kong listings. Recognition varies and some firms may capitalise other development spending. We do not rank markets from these examples.

Older archives help locate issuers and check dates. We lack complete comparable histories as known at the time for both markets. The published examples use public originals and support no conclusions about local returns.

## Reproduce offline

Set `DECADE`, `SEC` and `CONTRACT` to the private historical study directory, original filing review directory and market data manifest respectively. Use a fresh private parent `RUN` outside the checkout. Neither output subdirectory may already exist. Use Python with DuckDB and Java 21. The cases and synthetic tests run without private data.

```sh
python -B -m src.quant_alternative_data rd-cases | cmp - docs/rd-cases.mjs
mvn -B -ntp -f src/java/pom.xml clean verify
python -B -m src.quant_alternative_data rd-markets "$DECADE" "$SEC" "$CONTRACT" "$RUN/first"
java -jar src/java/target/filing-audit.jar rd-window "$RUN/first/components.csv" > "$RUN/check.csv"
python -B -m src.quant_alternative_data rd-markets "$DECADE" "$SEC" "$CONTRACT" "$RUN/repeat" --audit "$RUN/check.csv"
cmp "$RUN/repeat/rd-results.mjs" docs/rd-results.mjs
```

The [Java implementation](../src/java/src/main/java/filings/rd/) recomputes the ratios from amounts, subtracts industry means and solves the one- or two-variable normal equations. [Python](../src/quant_alternative_data/evaluation/rd_markets.py) uses the existing orthogonal projections. The public summary requires agreement within 1e-10 on counts, six correlations, group medians, missing counts and three mainland valuation correlations in each applicable year. The two implementations share extracted inputs. They cannot validate every filing.

Reserve FY2026–30 and the following operating outcomes separately for each market. Verify historical membership, publication vintages, calendars and exits before freezing a new validation plan. The current study does not support a trading signal.
