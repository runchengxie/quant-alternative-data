# Does a change in a cash forecast carry over to prices?

[简体中文](cash-prices.zh-CN.md) · [Operating results](cash-forecast.html?market=CN#en) · [How we forecast](cash-forecast.md)

A lower error in next year’s operating cash rank tells us little about the price someone paid for the stock. Investors could already have allowed for the improvement. [Asness, Frazzini and Pedersen (2018)](https://www.aqr.com/insights/research/working-paper/quality-minus-junk) ask how much investors pay for quality. We ask a narrower question about changes in forecasts. We have no evidence suitable for trading. The prices and results of this diagnostic stay private.

## What was known when we chose the comparison?

The first [cash study](cash-forecast.md) included a private comparison for the forecast with three separate inputs. We had seen that result and the errors for all three operating models before adding this test on 28 December 2026 UTC. The internal plan is identified by `price-plan.txt` in the [fingerprint list](../artifacts/studies/cash-fingerprints.json). These six historical tests cannot establish out-of-sample validity.

Use the same 2019–24 mainland samples, models and training dates. For each company, subtract the starting forecast from the forecast that adds the signed sum of the three adjustments. Both use current reports screened through May 31 of the following year. Compare the highest and lowest fifth of changes, rounding each count down. Equal scores are sorted by code. Flag differences below `1e-12` at either boundary. Decline to calculate if the separation between the groups is at most `1e-8`, or either group has fewer than six firms.

Form the groups before checking next year’s accounts or exit quotes. Keep all companies in their original group even when both of those observations are missing. Each comparison is the higher group mean less the lower group mean. Give companies equal weight within a group and each year equal weight in the summary.

## Read the quantities separately

- **Forecast and outcome.** `forecast_gap` compares forecast changes. `surprise_gap` compares actual industry-adjusted cash ranks less the starting forecasts where the ranks are observable. A positive difference means the higher group beat its starting forecast by more, or fell short by less. It does not measure absolute error. [Forecast errors](cash-forecast.html?market=CN&test=total#en) use all comparable companies.
- **Prices.** The main observation runs from the first June trading close after the deadline to the first June close a year later. The September close is secondary. Use the original adjusted price changes where available. Deduct 25 basis points four times for entry and exit on both sides. Apply the same deduction to the stress case, replacing missing higher-group changes with −100% and lower-group changes with +100%. Retain the original group sizes. This cannot bound losses where a price can rise by more than 100%.
- **Common industries.** Within each industry represented on both sides by observed prices, compare the two means. Weight each difference by the smaller of its two observed counts. `support` sums those weights. `within_gross` is before fees. These figures describe a subset.
- **Composition.** Compare contemporary ranks of size, sales relative to price, profit margin, sales growth, past price change and the cash and profit measures. For the `adjusted` comparison, regress changes in the sum forecast on these seven industry-centered ranks and an intercept in each formation cross-section. Rank the residuals. This removes linear exposures across the full set. The two tails can still differ. `sum_beta` always refers to the sum model. `total_low` and `total_high` count shared membership with its unadjusted tails.
- **Continuity.** Count firms in the same group in adjacent annual samples, by code. One less this count divided by the current group size is the share of incoming members. This ignores drift in weights and code changes. There is no cost rebate for overlap.

Repeat the original separate-input comparison. Check positive years and omit each test year from the summary in turn, keeping the original training data. Later data snapshots, reconstructed industry labels and the requirement for an entry quote limit interpretation. Borrowing, price limits, liquidity, delisting payments and actual transaction costs remain unverified. No portfolio is constructed.

## Reproduce privately

First follow [the cash study instructions](cash-forecast.md), including its optional private check. Keep that run outside Git. Use Java 21, Python 3.11+, pandas and NumPy. Set `TMPDIR` outside Git for the synthetic cases. The output must be new. With authorized inputs, run from the checkout root.

~~~sh
mvn -B -ntp -f src/java/pom.xml clean verify
python -B -m tests.check_cash_price_cases

umask 077
java -jar src/java/target/filing-audit.jar cash-prices \
  "$RUN/private/accounts.csv" "$DECADE" "$RUN/comparisons.csv"
python -B -m tests.check_cash_prices \
  "$RUN/private/accounts.csv" "$DECADE" "$RUN/comparisons.csv" "$RUN/stress/price-check.json"
~~~

[Java](../src/java/src/main/java/filings/cash/CashPrices.java) writes only annual group statistics. The [independent check](../tests/check_cash_prices.py) verifies file versions, recomputes 36 comparisons with a separate rank and SVD calculation, and checks the earlier split results. Counts and missing values must agree exactly. The absolute tolerance for fractions is `1e-9`. A mismatched input, a failed comparison or missing check invalidates the file. Keep the calculation and any summaries outside public exports.
