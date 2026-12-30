# How a project heading changes the stock list

[简体中文](rd-selection.zh-CN.md) · [Compare the lists](rd-selection.html#en) · [Heading rules](rd-screen.md) · [Sales forecasts](sales-control.md)

In FY2024, a filter on the wording of the annual report changed 110 of 221 picks. The number of places for Shanghai stocks fell from 102 to one. The new list ranked about 4.47 percentage points lower on sales growth from 2024 to 2025. The scores and the number of places in each industry stayed the same.

We would keep the companies whose reports lack these headings and record what we could read. Rejecting them would quietly change the mix of exchanges. This comparison measures operating growth. It says nothing about stock returns or whether writing a report differently would change sales.

## From forecasts to picks

| Base FY | Forecasts | Scored | Readable | Original hits | Eligible industries | Replaced / places | Shanghai | Growth rank change, pp |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 3,306 | 3,265 | 1,441 | 793 | 116 | 105 / 198 | 98 → 0 | −1.623 … −0.004 |
| 2023 | 3,722 | 3,708 | 1,591 | 859 | 123 | 102 / 214 | 95 → 0 | −4.395 … −4.361 |
| 2024 | 4,058 | 4,052 | 1,631 | 862 | 122 | 110 / 221 | 102 → 1 | −4.481 … −4.464 |

The first two counts cover the full financial sample. Readable reports and hits are counted before the industry test. The last column allows every placement of missing results. In 2022 the upper end was close to zero.

1. Use the [original nonfinancial A-share sample](rd-markets.md) with December year ends, three years of positive sales and nonnegative R&D, historical industry assignments and the original market filters including a June quote. Exclude the ten [reserved issuers](cn1.md) throughout. Keep the original date rules. Records were assembled later and may include revised figures. By May 31 of the following year almost five months of the outcome year had elapsed.
2. Keep the [two sales models](sales-control.md) fixed. With S denoting sales, H = (0.8S₁ + 0.64S₂) / S uses the two previous years. Add the current expensed R&D share of sales as a separate predictor. Rank each input in the broad cohort, starting at one. Average tied positions, divide by cohort size and subtract industry means. The target applies the same steps to next-year sales growth on comparable observations. Require five per industry and at least 30 comparable observations across the market. Train on pooled FY2020 through t−2 pairs, with 2,443, 5,083 and 8,348 pairs respectively. Minimise mean squared error plus 0.001 times the sum of squared coefficients, without an intercept.
3. Match by code, venue and year, setting aside all reports from the 20 pilot codes for this step only. Require a single [archive match](rd-screen.md) with a date in the announcement URL no later than the following May 31 and text on the first pass. The date does not establish an exact release time or a match to the financial database version. The three years lose 16, 17 and 18 pilot names, 1,849, 2,113 and 2,409 without a unique match, none to date and one unreadable file in 2023. A code can outlive a business.
4. For each industry reserve one place per five readable companies, rounding down. Omit industries with fewer than five (249, 272 and 292 companies) or too few original hits to fill their allocation (16, 21 and 27 companies). That leaves 1,176, 1,298 and 1,312 candidates. Keep these industries and allocations for both formats. Use the full model with R&D, without refitting or changing ranks. For selection round each prediction with `floor(score × 10⁹ + 0.5)`. Take the highest scores, splitting ties at the cutoff equally.

## How much follows from the exchange mix?

List L takes all eligible companies as candidates. G requires a matching heading. For Q copy G's number of places on each exchange **within each industry**, then pick by score without checking headings. These quotas use the result of the screen. They describe one way to account for composition and cannot isolate cause. Count replacement weight once, as the sum of increases in company weights.

| Equal-weight mean of three years | Places changed | Growth rank difference, pp |
| --- | ---: | ---: |
| G − L, require a heading | 50.16% | −3.500 … −2.943 |
| Q − L, match the exchange mix only | 46.53% | −3.575 … −3.022 |
| G − Q, add the requirement at the same mix | 4.90% | +0.073 … +0.089 |

The last comparison changes sign in 2024 (−0.447 to −0.444). That year the two steps replaced 101 and 11 places. They can affect the same positions, so those counts need not add up to 110. Each range uses its own worst and best ordering. Omitting one year at a time from the mean, with earlier fits untouched, keeps G − L negative. Accepting [both heading formats](rd-selection.html?year=2022&rule=both#en) changes 47.30% on average, with G − L between −2.683 and −2.134 points. Its 2022 range includes zero.

## Why the two kinds of rank differ

* **List quality.** Compare the mean raw percentile of next-year growth, ranked over the broad observed financial cohort. Every place carries equal weight. With observed percentiles fixed, missing contributions can range from zero to one. All switches in 2024 have usable outcomes, so the difference at fixed ranks is −4.471 points. Six unscored firms elsewhere in the cohort can still move percentiles. The table uses [all possible reorderings](profit-ranks.md), preserving observed ties and order and dividing by the full formed count. These ranges only address missing results.
* **Forecast error.** Compare mean absolute error in industry-adjusted ranks. The three-year average reduction from adding R&D was 0.136 points across the broad sample, 0.120 among readable reports, 0.106 among original hits and 0.136 among other readable reports. These groups precede the industry allocation. Hold known targets fixed and allow each missing observation to change the summed error reduction by up to the absolute distance between its two predictions. Divide by the entire group size. Among original hits in 2023, the observed gain was 0.0082 points. The sensitivity interval was −0.0009 to +0.0171.

## Reproduce the check

We fixed the [plan and source fingerprints](../artifacts/studies/rd-selection.json) on 29 December 2026 UTC after seeing the separate studies, before joining outcomes to the screen. It has no independent timestamp. This is exploratory work with three overlapping cohorts. The archive is incomplete. The [research context and software review](reuse.md) describe the design choices.

Use absolute canonical paths to the exact private components CSV and first-pass reports JSON. Set `NEW` to a fresh private task directory. Keep the audit file private.

```sh
python -B -m src.quant_alternative_data holdout draw
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar rd-selection "$COMPONENTS" "$REPORTS" > "$NEW/audit.json"
python -B -m src.quant_alternative_data rd-selection "$COMPONENTS" "$REPORTS" "$NEW/audit.json" > "$NEW/selection.mjs"
cmp docs/rd-selection-data.mjs "$NEW/selection.mjs"
```

[Java](../src/java/src/main/java/filings/rd/SelectionAudit.java) and [Python](../src/quant_alternative_data/evaluation/rd_selection.py) check all three years on the same records. They compare counts, 27 private digests of classifications, comparable sets, rounded scores and picks, and numerical results to an absolute tolerance of 10⁻⁹. Python also verifies the broad results against the earlier sales study and emits only [annual aggregates](rd-selection-data.mjs). Agreement checks the calculations. It leaves source and coverage errors unresolved.
