# Does the R&D score reflect slowing sales?

[简体中文](sales-control.zh-CN.md) · [Explore the results](sales.html#en) · [Original comparison](rd-markets.md)

After allowing for sales history, the link between the three-year R&D measure and growth weakened in both samples. The valuation link in mainland China barely changed. These are comparisons of rankings. They cannot establish whether the stocks were overpriced.

## Use the same companies and change the measure

The hypothesis comes from the [original comparison](rd-markets.md), informed by [Sparkline’s international research](https://www.sparklinecapital.com/post/international-intangible-value) (16 April 2024). A sum of expenses from several periods divided by the latest sales can rise mechanically when sales fall. Ratios with shared components also need care in a regression. See [Kronmal (1993)](https://doi.org/10.2307/2983064). Our test uses no fund portfolio or commercial investment signal.

Let S be current sales and D current expensed R&D. Subscripts count years back. We compare four measures.

| Measure | Calculation |
| --- | --- |
| Current R&D intensity, I | D / S |
| Original three-year score, T | (D + 0.8D₁ + 0.64D₂) / S |
| Same weights, each year’s own sales, A | I + 0.8D₁/S₁ + 0.64D₂/S₂ |
| Sales-only comparison, H | (0.8S₁ + 0.64S₂) / S |

Suppose every company spent the same positive fraction k of sales each year. Then T would equal k(1 + H). The two scores would put firms in identical order. This is a thought experiment. H uses actual sales and no imputed spending. It leaves the original selection rule intact, so firms missing R&D still cannot enter. A company with falling sales can have a high H even if demand has since stabilised.

## Growth and valuation

Use fiscal years ending in December 2020–24 and sales growth through 2025. Hold the [original screen](rd-markets.md) fixed. Recalculate all ranks separately for the mainland and US samples and each base year. Ties take the average rank. Subtract industry means. For each additional control, remove its linear association with both ranks, then correlate the two residuals. Require at least five firms per industry and thirty per market-year. A constant residual or insufficient data leaves a blank. Rerank for growth when an outcome is missing and reapply the minimum industry size. The following figures are equal-weight means of five annual correlations.

| Pair of ranks | Adjust for | Mainland China | US sample |
| --- | --- | ---: | ---: |
| H and next growth | Industry | −0.137 | −0.364 |
| H and next growth | Industry, I | −0.145 | −0.313 |
| T and H | Industry, I | +0.459 | +0.411 |
| T and next growth | Industry, I | −0.079 | −0.132 |
| T and next growth | Industry, I, H | −0.015 | −0.030 |
| A and next growth | Industry, I | +0.016 | +0.015 |
| A and next growth | Industry, I, H | −0.028 | −0.071 |

The main comparison adds H to the adjustment for T. Both markets went from five negative annual coefficients to three. In the [2024 US cohort](sales.html?market=US&year=2024#en), 77 comparable firms gave −0.081 before and +0.143 after the change. US estimates are especially sensitive to the year. The difference between two partial correlations cannot be read as a share of growth caused by slower sales.

Sort all entrants without dropping missing outcomes. Remove industry and I from each of the T and H ranks, breaking ties by security identifier. Compare their top and bottom fifths, rounded down. Skip indistinguishable groups. The adjustments use actual current R&D on both sides. Across five years the top groups shared 1,477 of 3,257 positions in mainland China and 31 of 82 in the US sample. The bottom groups shared 1,432 and 39 respectively. Positions can repeat across years.

For valuation, use all 16,295 mainland entrants. T had a mean correlation of +0.146 with the following May’s trailing price-to-sales after adjusting for industry and I. Adding H left +0.139. H itself gave +0.050 under the first two adjustments. The operating comparison has 16,108 mainland and 400 US company-years. We have no matching US multiple. Fiscal-year and trailing sales cover different periods.

## A forecast with a gap in training

Rank the predictors among all entrants, divide each rank by that cohort’s size and subtract its industry mean. For the outcome, repeat on comparable pairs using next-year sales growth. Fit each market separately with the [existing ridge regression](../src/quant_alternative_data/evaluation/decade.py). Minimise mean squared rank error plus 0.001 times the sum of squared coefficients, without an intercept. Pool available historical pairs through base year t−2. For 2024 use cohorts 2020–22 and exclude 2023, then evaluate growth from 2024 to 2025. Earlier disclosure dates are not guaranteed. We knew the previous results before fixing this analysis.

The table shows mean absolute errors in industry-adjusted rank percentage points. T and A are alternative additions to H and I. All four models score the same firms in each test year. The means weight three years equally.

| Market and year | Train / test | H | H + I | H + I + T | H + I + A |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mainland 2022 | 2,443 / 3,265 | 21.4604 | 21.3443 | 21.3525 | 21.3448 |
| Mainland 2023 | 5,083 / 3,708 | 21.1640 | 21.0510 | 21.0507 | 21.0495 |
| Mainland 2024 | 8,348 / 4,052 | 20.5675 | 20.3899 | 20.3928 | 20.3888 |
| Mainland mean | | 21.0640 | 20.9284 | 20.9320 | 20.9277 |
| US 2022 | 78 / 82 | 23.6002 | 23.1966 | 23.3345 | 23.1652 |
| US 2023 | 161 / 80 | 22.4740 | 22.5004 | 22.6736 | 22.3208 |
| US 2024 | 243 / 77 | 22.3145 | 22.0818 | 22.1747 | 22.1300 |
| US mean | | 22.7963 | 22.5929 | 22.7276 | 22.5387 |

Adding the current R&D share to H cut mean error by 0.136 points in mainland China and 0.203 in the US. The next step, adding T, increased it by 0.004 and 0.135 points. Using A instead reduced it by 0.001 and 0.054 points. The ranking differences are small, companies recur and we have only three tests. These comparisons cannot support a strategy. They differ from the [earlier forecast](decade.md) in training cutoff, controls and peer selection. Fiscal years 2026–30 remain reserved.

## Reproduce offline

Start from the reviewed [rd-markets](rd-markets.md) output. Set `COMPONENTS` to its private `components.csv` and `RUN` to a fresh private directory outside the checkout. The last step is optional and uses pandas and NumPy.

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar rd-sales "$COMPONENTS" > "$RUN/sales-check.csv"
python -B -m src.quant_alternative_data rd-sales "$COMPONENTS" --audit "$RUN/sales-check.csv" | cmp - docs/sales-results.mjs
python -B -m unittest tests.test_rd_sales tests.test_rd_markets
node --test tests/rd-sales.test.mjs tests/rd-markets.test.mjs
python -B tests/check_rd_sales.py "$COMPONENTS" docs/sales-results.mjs
```

[Python](../src/quant_alternative_data/evaluation/rd_sales.py) pins the input bytes and checks the original published cohorts and correlations before emitting the [aggregate table](sales-results.mjs). [Java](../src/java/src/main/java/filings/rd/SalesAudit.java) uses a separate projection and a [QR solver](../src/java/src/main/java/filings/rd/LagForecast.java). Counts and blank cells must agree. Numerical tolerance is 1e-10 absolute. The [optional reference](../tests/check_rd_sales.py) reproduced 85 correlations, 20 overlap counts and 24 forecast errors on identical inputs. These checks do not validate historical membership or the original reports.
