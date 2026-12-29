# Does a more accurate profit forecast lead to better picks?

[简体中文](profit-ranks.zh-CN.md) · [Compare the lists](profit-ranks.html#en) · [Annual numbers](rank-evidence.mjs)

In the [FY2024 China A sample](profit-ranks.html?market=CN&year=2024#en), adding operating cash cut the average forecast error by 0.209 percentile points. It changed 94 of 814 places at the top of each industry. A year later, the additions ranked **0.765 points lower** than the removals on profitability among firms we could score. Across the entire list this amounts to a loss of 0.088 points. No missing result could change the sign in the sensitivity below.

Forecast error counts a better forecast for a company far from the cutoff. Selection gains nothing from that improvement unless it changes who gets a place. Even a genuine improvement in selected earnings might already be reflected in stock prices. We have no return test here.

## Six annual decisions

Start with FY2019–24, check profitability in FY2020–25. Give each year equal weight within each market. The counts add firm-years, including repeat firms. The error and the last two columns use percentile points. Positive rank changes favor the list that uses cash. Switched places compare two models in the **same** year.

|Market|Scored / formed|Mean absolute error|Places switched|Fixed known ranks|Rebuilt ranks|
|---|---:|---:|---:|---:|---:|
|China A|22,401 / 22,770|13.438 → 13.211|13.03%|+0.222 … +0.553|+0.196 … +0.575|
|US|13,383 / 15,246|12.401 → 11.659|16.05%|−0.015 … +3.478|−0.335 … +3.701|
|Korea|8,606 / 9,432|16.867 → 16.394|18.98%|−0.338 … +2.963|−0.562 … +3.120|

Error fell in all 18 market-years. The China A six-year mean rank difference stays positive even with adverse missing outcomes, though the result is concentrated. Omit FY2022 and the lower end of the rebuilt range drops to +0.021 points. This check removes a year only from the summary and keeps later fits intact. The US and Korea ranges each include both signs. These bounds address missing results, without accounting for sampling variation or changes in data definitions.

## How we made the lists

[The design and follow-up fingerprints](../artifacts/studies/profit-ranks.json) identify two private notes from 29 December 2026 UTC. The first fixed the comparison before computing these scores, after earlier studies in all three markets. The second added the rebuilt ranking and year omissions after seeing the first results. The notes have no independent timestamp. Both checks are exploratory. No reserved outcomes were opened. [Sloan (1996)](https://www.cuhk.edu.hk/acy2/workshop/June2009Wasley/1996TAR%29.pdf) motivated the cash question. [Sparkline’s international study](https://www.sparklinecapital.com/post/international-intangible-value) motivated separate country and industry comparisons. We did not reproduce either paper’s trading strategy.

1. Take annual profit P, operating cash C and positive year-end assets A. Compare P/A alone with P/A plus C/A. Also try P/A plus (C−P)/A. Ranking a difference can change the answer, as the [Korean example](kr-cash.md) illustrates. The target is next year’s P/A.
2. Keep industries with at least five complete current observations. Rank each input over the market-year, using unrounded ratios, average positions for ties and ranks starting at one. Divide by the number of companies and subtract the current industry mean. For labels, require five usable next profits in the original industry and at least 30 across the market. Recompute the target ranks on those observations. Keep every current prediction and selection fixed before reading that year’s outcomes.
3. Start the training cohorts in FY2016. Fit least squares on all earlier scored firm-years with equal observation weights, no intercept and a penalty of 0.001 times the sum of squared coefficients added to mean squared error. Require three earlier cohorts. In year t the most recent training pair uses t−1 inputs and t outcomes. Withholding the newest pair uses t−2 inputs and t−1 outcomes. [Compare both](profit-ranks.html?lag=1&year=mean#en) over FY2020–24 only. The delay cannot recover earlier data versions.
4. Within an industry of n firms, take the highest floor(n/5) scores. For comparison only, convert the score to floor(score × 10⁹ + 0.5). Split remaining places equally among all tied at the cutoff. A full place weighs one. Every model gets the same total weight in each industry, so the industry center cancels in the difference. The selected group is often smaller than 20% overall.

## What a missing result can change

Let S be the number of places in a year and w the new weight minus the old weight on each company. The weights sum to zero. The fraction switched is the sum of positive changes divided by S. For an outcome percentile p on a 0 to 1 scale, the mean difference in points is 100 × Σ(w × p) / S. Dividing the annual difference by that year’s switched fraction gives additions minus removals. Average these yearly figures separately.

**Original test.** Keep known midranks divided by the scored count. Set missing additions to zero and missing removals to one for the lower bound. Reverse for the upper bound. Common missing weight always cancels. The slider starts at 0.5 for both and moves them in opposite directions. With an assumed shift of d points, the midpoint difference falls by d times the sum of both missing fractions. This is a scenario. At the six-year mean it takes 49.57 points in the US and 39.77 in Korea to erase a positive midpoint. No shift up to 50 suffices in China A.

For absolute error, keep known targets. A missing outcome can change the paired improvement by at most the distance between the two forecasts, by the triangle inequality. Add or subtract the sum of these distances from the **sum** of known improvements, then divide by the full count. This conservative interval need not be attainable. It does not re-estimate industry centers.

**Follow-up.** Insert every unscored firm, even one absent from both lists, in a single common earnings order. Hold the observed order and ties fixed, then divide midranks by the full formed count. In FY2024 China A, none of the 19 missing results carried changed weight. They can still move other companies’ percentiles. The entire list difference lies between −0.094 and −0.084 points. The corresponding range for the 94 changed places is −0.810 to −0.726 points.

For the exact endpoints, each pair of unequal observations contributes the weight change of the higher member to the rank sum, in addition to a constant per member. A tie averages the two orders. Inserting an unknown of weight w after k known firms contributes k × w plus the weights of known firms above it. Try every boundary of the known tie blocks. Within a tied block this expression is linear in the number passed, so no interior placement improves an endpoint. For a maximum, heavier unknowns optimally pass at least as many known firms as lighter ones. This follows because the extra payoff of passing more firms increases with w. Placing unknowns in increasing weight order also maximizes their mutual contributions. Reverse the order for the minimum. Thus all individual optima can be attained together. [Python](../src/quant_alternative_data/evaluation/profit_ranks.py) sums these contributions with fractions. [Java](../src/java/src/main/java/filings/model/ProfitRanks.java) independently merges the two ordered sequences by dynamic programming. [Small exhaustive cases](../tests/test_profit_ranks.py) include coincidences and ties.

## Why the samples differ

- [China A](decade.md) reuses the nine [frozen annual selections](../artifacts/studies/cash-fingerprints.json), with existing exclusions and requirements for controls, prior statements and a positive June entry quote. Recover C/A by adding stored P/A and (C−P)/A. We ignore all subsequent price fields. This later extract and its reconstructed industries cannot establish what investors knew at the time. The separate 0.105-point result also controls for valuation, momentum and other characteristics.
- [United States](sec-cash.md) uses [5,431 additional candidates](../artifacts/studies/sec-cash-fingerprints.json) outside the original pilot and removes 144 with shared filing numbers. Require a verified original calendar-year 10-K and use the first two digits of the later industry code. For current features we need profit, assets and cash, so we can keep many more firms than in the separate three-adjustment study. Next year needs only profit and positive assets from the next original.
- [Korea](kr-cash.md) requires the same security code and name in later annual archives for the label. We reproduced the original forecast errors for both cash inputs and both training schedules. Filing versions, classification and fiscal coverage differ across all three markets.

## Run offline

Use Python 3.11+, Java 21 and Maven. The first three checks require no private data. For a full replay set `CN_CASH` to the frozen annual directory, `US_SELECTION` to the additional selection JSON, `US_PANEL` and `KR_PANEL` to the verified annual CSVs and `RANK_JOB` to a new directory under the project data root, outside all checkouts.

```sh
python -B -m unittest tests.test_profit_ranks
mvn -B -ntp -f src/java/pom.xml clean verify
node --test --test-isolation=none tests/profit-ranks.test.mjs

(
  set -euC
  umask 077
  mkdir "$RANK_JOB"
  python -B -m src.quant_alternative_data profit-ranks \
    "$CN_CASH" "$US_SELECTION" "$US_PANEL" "$KR_PANEL" "$RANK_JOB/members.csv"
  java -jar src/java/target/filing-audit.jar profit-ranks \
    "$RANK_JOB/members.csv" > "$RANK_JOB/comparison.csv"
  python -B -m src.quant_alternative_data profit-ranks \
    "$CN_CASH" "$US_SELECTION" "$US_PANEL" "$KR_PANEL" "$RANK_JOB/annual.json" \
    --audit "$RANK_JOB/comparison.csv"
  node --input-type=module - "$RANK_JOB/annual.json" <<'JS'
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {comparisons} from './docs/rank-evidence.mjs';
assert.deepEqual(comparisons, JSON.parse(readFileSync(process.argv[2], 'utf8')));
JS
)
```

[Input checks](../src/quant_alternative_data/evaluation/profit_inputs.py) reject changed files. The two calculations share a normalized panel. They must agree on yearly counts and signatures of industry membership, observed outcomes and fractional selections. Check all 66 comparisons to 10⁻⁹ points, including the two additional endpoints. Keep the panel and signatures private. Only the annual aggregate fields appear on the site. Independent arithmetic cannot detect an omission common to both input paths.
