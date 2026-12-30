# When profits are close, does cash break the tie?

[简体中文](profit-pairs.zh-CN.md) · [Try the assumptions](profit-pairs.html?market=US#en) · [Annual counts](pair-data.mjs)

In our China A sample, a company earning slightly less than a peer but generating much more operating cash drew ahead on earnings the following year in 56.7% of comparable pairs, averaging six years. Even assigning all 45 missing results to the other firm leaves 55.0%. The US rate looks higher, yet 335 pairs lack at least one result. The US data allow either choice to win. In Korea a small change in the pairing rule can undo the result.

[A second comparison](profit-spreads.md) keeps the matches and asks how often a profitable peer falls into a loss. It also checks whether wins are large enough to matter to average earnings.

[Checking the same US pairs through August](us-pair-gaps.md) settled just 16 more comparisons. Of 358 missing company results in May, 281 lacked a matching original 10-K in the archive. We keep the original May results here.

All ratios use each company’s own year-end assets. For every $100 of assets, the firm we follow earns up to $1 less in net income than its peer and generates at least $5 more operating cash. Its next year's net income per $100 of next year's assets must exceed its peer's to win. The dollar amounts illustrate ratios and require no currency conversion.

|Market|Eligible records|Pairs|Qualified|Known|Wins|Losses|Known rate|All pairs|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|China A|22,770|8,292|1,646|1,601|907|694|56.71%|55.01–58.02%|
|US|15,246|5,299|1,618|1,283|760|523|59.26%|47.12–67.57%|
|Korea|9,432|3,272|820|720|419|301|58.35%|51.22–63.41%|

## What do the missing pairs change?

Pair in FY2019–24 and check FY2020–25. The table sums counts and averages the six rates, giving each year equal weight. Companies can recur. No qualifying pair tied next year. In general each tie earns half a win. The two decisions are exact opposites on these pairs, so at 50% picking higher current earnings and picking higher cash flow do equally well.

For each year divide wins plus half of ties by complete pairs. For the lower endpoint divide the same numerator by all qualifying pairs. For the upper endpoint add all missing pairs to the numerator. Each firm appears at most once per year, so either extreme is possible under unrestricted missing results within the year. These are missing-data bounds conditional on the fixed matches. They do not measure sampling uncertainty.

- Only the higher cash flow firm's result is missing in 13 China A pairs, 145 US pairs and 41 Korean pairs. Only its peer's is missing in 32, 167 and 52. Both are missing in 0, 23 and 7 respectively.
- The [US slider](profit-pairs.html?market=US&assume=14#en) applies the same assumed win fraction to unresolved pairs in every year. The line between the two six-year endpoints crosses 50% at about 14.1% of the missing pairs. This describes a scenario. The true outcomes are unknown.
- Recompute the six-year lower endpoint after dropping each represented industry in turn. China A ranges from 54.71% to 55.51% across 227 omissions. The US stays below 50% across 43, and Korea stays above across 67. Dropping a year leaves China A at 53.96% or more. Omitted groups are never replaced.

## How much of a lead?

The [design note and comparison input](../artifacts/studies/profit-pairs.json) have local fingerprints dated 30 December 2026 UTC, without an independent timestamp. We knew the [earlier rankings](profit-ranks.md) when fixing the thresholds, before computing the pair outcomes. The 0.5 and 2 point profit tolerances, any positive cash lead, a lead of at least 10 points, profitability split, agreement of both measures, and omissions were part of that note. A 0.5 or 2 point tolerance puts the Korean lower endpoint at 48.43% or 48.68%. China A remains above 53% in both cases.

**After seeing the results**, we separated three non-overlapping cash gaps. For each year subtract the six outcome counts for a lead of at least 5 points from those for any lead. Next subtract at least 10 from at least 5. The third group uses the original 10 point rule. The matched peers stay fixed. Compute the annual rates after subtraction.

|Extra cash per $100 of assets|China A pairs|Complete|Mean win rate|Including missing|
|---|---:|---:|---:|---:|
|Above $0, below $5|2,393|2,352|48.24%|47.34–49.27%|
|$5 to under $10|1,101|1,072|56.67%|55.02–57.92%|
|$10 or more|545|529|56.81%|55.06–58.27%|

A small cash lead alone would have lost to the higher-profit peer in China A on average, even granting every missing pair a win. The two larger gaps look similar. All three US ranges span 50%. Korea's last group has a lower bound of 50.13%. These splits cannot identify the best cutoff or show that the difference persists in new firms.

## Why these pairs?

1. Reuse the same [input records and exclusions](profit-ranks.md) with current profit and operating cash, positive assets and at least five current industry peers including the firm. Keep losses. Convert each input ratio from the stored binary value to millionths of assets, rounding exact halves to even. Only the code and current profit ratio reach the matcher within a group.
2. Sort by profit ratio then issuer code within each market, industry and year. Maximize the number of disjoint pairs with at most one percentage point between them. Minimize total distance next. Among ties link the earliest adjacent pair first. Pairing firms with identical current profitability can use places, but they cannot count as a reversal. There is one such pair in China A, three in the US and none in Korea.
3. Adjacent pairs suffice. For four sorted observations in crossing or nested pairs, pairing the first two and last two cannot increase total distance or violate the cap. If a matched pair spans an unused observation, pairing with that nearer observation is at least as good. Compare skipping the first observation with linking the first two and solving the rest. Running the calculation on sorted values avoids materializing a general graph.
4. Only after matching do we look up the cash and result of each firm. No new match follows a missing outcome. A direct comparison requires no industry ranking next year, so even two known outcomes suffice. This differs from the [top-fifth test](profit-ranks.html#en). The two measures agreeing is a separate test of staying ahead.

[China A](decade.md) inherits the prior study’s controls and June entry price requirement. [US](sec-cash.md) uses the additional calendar-year nonfinancial sample, excluding 144 candidates that shared filing numbers, even some detected only later. It requires a verified original 10-K, with profit and positive assets for the next outcome. [Korean archives](kr-annual.md) require the same issuer code and name. A change of name, missing amount or unmatched filing can lose an outcome. Missing does not establish a delisting. Some classifications and statements were obtained later. Industries do not equalize firm size, debt or growth. This repeated exploratory sample cannot establish causality or returns on securities.

[Sloan (1996)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2598) motivated the earnings persistence question. [Sparkline's international comparison](https://www.sparklinecapital.com/post/international-intangible-value) motivated examining markets and industries separately. These pair rules and cutoffs are ours.

## Reproduce offline

Use Python 3.11+, Java 21, Maven and Node. The fourth check is optional and uses cached NetworkX 3.7 on 1,200 synthetic inputs. The [small exhaustive test](../tests/test_profit_pairs.py) also checks tie order. For the private replay use the absolute [rank study directory](profit-ranks.md) as `RANK_JOB` and a new absolute folder `PAIR_JOB` outside Git. Keep the panel and Java audit private. [Java](../src/java/src/main/java/filings/model/ProfitPairs.java) and [Python](../src/quant_alternative_data/evaluation/profit_pairs.py) compare pair identities, classifications, missing sides, counts by industry and original formation totals. The published aggregates omit issuer codes, industry counts by name and private signatures. Both programs can share errors in the upstream inputs.

```sh
python -B -m unittest tests.test_profit_pairs tests.test_profit_ranks
mvn -B -ntp -f src/java/pom.xml clean verify
node --test --test-isolation=none tests/profit-pairs.test.mjs
uv run --offline --no-project --with networkx==3.7 python -B -m unittest tests.profit_pair_reference

(
  set -euC
  umask 077
  mkdir "$PAIR_JOB"
  java -jar src/java/target/filing-audit.jar profit-pairs \
    "$RANK_JOB/members.csv" > "$PAIR_JOB/private.json"
  python -B -m src.quant_alternative_data profit-pairs \
    "$RANK_JOB/members.csv" "$PAIR_JOB/private.json" > "$PAIR_JOB/annual.json"
  node --input-type=module - "$PAIR_JOB/annual.json" <<'JS'
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {evidence} from './docs/pair-data.mjs';
assert.deepEqual(evidence,JSON.parse(readFileSync(process.argv[2])));
JS
)
```
