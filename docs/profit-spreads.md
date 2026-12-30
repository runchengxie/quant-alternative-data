# Which profitable peer slips into a loss?

[简体中文](profit-spreads.zh-CN.md) · [Choose a market and year](profit-spreads.html?market=CN#en) · [Annual counts](spread-data.mjs)

In China A shares, the peer that earned a little less but generated more operating cash turned unprofitable less often the next year. Loss rates averaged 11.84% and 16.19% respectively. The gap favored the higher-cash company in each of the six years, even under the least favorable assignment of missing results.

The US gap was larger on average but less consistent. Known loss rates were identical for FY2019 pairs. In FY2024 the 20 incomplete pairs could reverse the sign. In Korea the FY2021 lower bound was zero.

|Market|Complete / qualified|Higher cash turned unprofitable|Higher profit turned unprofitable|Gap (pp)|Including missing (pp)|
|---|---:|---:|---:|---:|---:|
|China A|1,407 / 1,446|11.84%|16.19%|4.35|3.29 to 6.12|
|US|454 / 555|19.88%|32.41%|12.53|2.34 to 20.62|
|Korea|502 / 555|16.53%|24.58%|8.05|3.82 to 13.95|

Keep the [original pairs](profit-pairs.md) within the same market, industry and fiscal year. Per $100 of assets, one company earned up to $1 less in net income but generated at least $5 more operating cash. We matched on earnings before considering cash flow. We never replaced a peer on seeing its outcome. Each ratio uses that year's closing assets. The dollars illustrate proportions and require no currency conversion.

Match in FY2019–24, then check FY2020–25. The table covers 2,556 pairs where both firms started profitable. A company can recur across years but appears at most once in any year. Add counts and average the six annual rates equally. Subtract the higher-cash loss rate from the higher-profit loss rate to obtain the gap in percentage points (pp). Check next-year losses before rounding. Zero counts as breaking even.

## What if we know just one side?

Of 85 [US pairs from FY2024](profit-spreads.html?market=US&year=2024#en), 65 were complete. The higher-cash side recorded 14 losses and its peers recorded 20. The gap is 6 divided by 65, or 9.23 percentage points.

Include the known sides of the other 20 pairs. We now have 17 confirmed losses with 8 unknown on the higher-cash side, against 21 losses and 13 unknown on the other. Both outcomes are unknown in one pair.

- At the low end, all 8 higher-cash firms with unknown outcomes lose money and none of the 13 peers do. Subtract 25 from 21 and divide by 85 to get −4.71 points.
- Reversing the assignments gives 34 minus 17, divided by 85, or 20.00 points.

Calculate the endpoints each year, then average them separately. Keeping the known side and switching to the full denominator can move the entire range past the complete-pair estimate. In [China A shares for FY2024](profit-spreads.html?market=CN&year=2024#en), one result is missing. The gap on complete pairs is 16 divided by 231. On all pairs it cannot exceed 16 divided by 232.

Including peers at a loss or breaking even at the start changes the question to who reports a loss next year. For [all US pairs](profit-spreads.html?market=US&base=all#en), the gap ranges from −1.31 to 20.50 points. Either side could fare better.

## How often does the cash leader earn at least $1 more?

The primary comparison for this follow-up uses all 4,084 pairs. The higher-cash company started up to $1 behind on earnings per $100 of assets. Did it pull at least $1 ahead? Each year subtract deficits of $1 or more from leads of $1 or more, divide by all complete pairs and multiply by 100. Count equality at the threshold. Smaller gaps remain in the denominator. Count all unresolved pairs as deficits or leads for the bounds and divide by all qualifying pairs.

|Market|Ahead|Behind|Gap under $1|Incomplete|Net leads per 100|Including missing|
|---|---:|---:|---:|---:|---:|---:|
|China A|718|509|374|45|12.96|9.57 to 15.60|
|US|721|489|73|335|18.06|−6.11 to 34.79|
|Korea|386|257|77|100|18.08|3.65 to 28.03|

The low end stays positive for China A and Korea. In the US the direction could reverse. Raise the required earnings gap to $5 and Korea's lower endpoint falls to −2.33 per 100 pairs. At $10 the China A lower endpoint also turns negative at −1.45. These are counts of wins relative to defeats.

Keep the same matches and vary the initial cash lead. At $3, $5 and $7 the China A net scores using the $1 earnings margin were 8.87, 12.96 and 14.76. The samples overlap. They cannot identify an optimal cutoff.

## How much more did the firm earn?

Among the [China A pairs from FY2024](profit-spreads.html?market=CN&year=2024#en), the higher-cash side led by at least $1 in 136 pairs and trailed by that much in 95. It earned $1.51 less on average with all extremes included. With a $5 limit on each difference it earned $0.53 more. A large loss deserves investigation even when it makes the average inconvenient.

|Earnings gap per $100 of assets|Raw mean|Mean of yearly medians|Mean capped at ±$5|At ±$5 including missing|
|---|---:|---:|---:|---:|
|China A|0.20|0.59|0.49|0.32 to 0.62|
|US|2.39|2.98|0.83|−0.36 to 1.68|
|Korea|2.15|1.59|0.77|0.07 to 1.29|

Subtract the peer's result from the higher-cash firm's result, then limit the signed difference to ±$1, ±$5 or ±$10. The main limit was $5. Put every missing pair at either limit for the endpoints. With even one missing pair the raw mean has no finite bound under these assumptions. Extreme assignments for different measures need not occur together.

In the US, 833 of 2,026 company codes recurred. Removing each code in turn and every pair involving it, the raw mean for complete pairs ranged from $0.20 to $8.47. Capping the gap at ±$5 narrowed the range to $0.82–0.85. We separately removed one year at a time. Neither check rematches firms. Codes may persist through changes in the business.

## Interpretation

[Sloan (1996)](https://www.cuhk.edu.hk/acy2/workshop/June2009Wasley/1996TAR%29.pdf) studies the persistence of earnings. [Sparkline's July 2025 article](https://www.sparklinecapital.com/post/buffetts-intangible-moats) examines competitive advantages and long-run profitability. We ask a narrower one-year question using our own rules. Following [Manski (2005)](https://www.sciencedirect.com/science/article/pii/S0888613X04001124), we bound what missing outcomes alone can change in these fixed pairs. No random missingness assumption is needed. The bounds exclude sampling error.

Retain the [original samples and dates](profit-ranks.md), including the May cutoff in the US. We report the [August check](us-pair-gaps.md) separately. Some industry labels and filing versions came from later records. Size, leverage and growth can differ. We had already seen the previous reversal rates and cash bands before recording the [design and input hashes](../artifacts/studies/profit-spreads.json) locally. The timestamp has no independent verification. Loss rates were a secondary check. These results lack a fresh sample and do not measure stock returns or causality.

## Reproduce

In the [yearly file](spread-data.mjs), `main` and `positive` preserve the original [six outcome counts](pair-data.mjs). The row-major matrices `losses` and `profitable` cover all qualifying pairs and initially profitable pairs. Rows denote higher cash, columns higher initial profit. Each axis runs loss, nonloss, unknown. The `leads` field lists leads and deficits at $1, $5 and $10. The `totals` field contains the raw sum of signed gaps followed by the three capped sums. The `median2` field doubles the raw median. All these sums and the doubled median use millionths of assets. The `smaller` and `larger` fields give leads, deficits, smaller gaps and incomplete counts at the $3 and $7 cash floors. The `omit` field reports code counts, repeat counts and extrema after dropping a code for net leads, raw mean and $5 capped mean in that order.

Java and Python separately used the frozen company records and reconciled pair digests, aggregates and omissions. NumPy checked all 36 published annual loss summaries and synthetic groups. The optional NumPy replay on the full private panel is still pending. The first four commands use local dependencies, synthetic cases and public aggregates. The NumPy check needs Node and the indicated cached version. Only run the remaining block with the original inputs offline. Set `RANK_JOB` and `PAIR_JOB` to the original tasks and `OUT` to a new directory outside the checkout. Keep panel records and internal digests private.

```sh
python -B -m unittest tests.test_profit_pairs tests.test_profit_spreads
mvn -B -ntp -f src/java/pom.xml clean verify
node --test --test-isolation=none tests/profit-spreads.test.mjs tests/profit-pairs.test.mjs
uv run --offline --no-project --with numpy==2.5.5 python -B -m unittest tests.profit_spread_reference

(
  set -euC
  umask 077
  mkdir "$OUT"
  java -jar src/java/target/filing-audit.jar profit-spreads \
    "$RANK_JOB/members.csv" > "$OUT/private.json"
  python -B -m src.quant_alternative_data profit-spreads \
    "$RANK_JOB/members.csv" "$PAIR_JOB/annual.json" "$OUT/private.json" > "$OUT/annual.json"
  node --input-type=module - "$OUT/annual.json" <<'JS'
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {observations} from './docs/spread-data.mjs';
assert.deepEqual(observations,JSON.parse(readFileSync(process.argv[2])));
JS
)
```
