# Why are 335 US pairs still open in May?

[简体中文](us-pair-gaps.zh-CN.md) · [Change the year](profit-pairs.html?market=US#en) · [Original comparison](profit-pairs.md) · [Annual counts](us-pair-data.mjs)

Three more months settled only 16 of the 335 unresolved pairs. In the 2019–24 US sample we compared two industry peers with similar earnings. We asked how often the peer earning slightly less but generating much more operating cash would pull ahead on earnings. Even in August we cannot tell whether that choice wins more than half the time across the full sample.

|Check next-year earnings through|Known / 1,618|Wins|Losses|Known win rate|If every missing pair loses or wins|
|---|---:|---:|---:|---:|---:|
|May 31|1,283|760|523|59.26%|47.12–67.57%|
|August 31|1,299|773|526|59.51%|47.86–67.39%|

A win means higher net income per dollar of closing assets in the next fiscal year. There were no ties. Both rows use the original 1 point earnings tolerance and 5 point cash lead. Counts add across the years. Average the six yearly rates with equal weights, including at each extreme. Those extremes describe missing outcomes on fixed pairs. They say nothing about sampling error or stock returns.

## What a longer wait can fix

The 335 pairs included 145 missing only the stronger cash generator, 167 missing only the peer and 23 missing both. That leaves 358 company-years to trace, out of 3,236. A company can appear in more than one year. The archive can itself be incomplete.

|First problem in May|Company-years|
|---|---:|
|No original 10-K for the same issuer identifier and December 31 in the archive|281|
|Originals outside the observation window|34|
|Original without the XBRL structured reporting flag|5|
|Neither required amount in the selected facts|12|
|Missing net income only|26|

We rechecked just the 34 timing cases. August recovered 18 company results, enough for 13 more wins and three more losses. For [pairs formed in FY2022](profit-pairs.html?market=US&year=2022#en) the count rose from 234 to 240 of 315. For FY2024 it stayed at 195 of 254. No existing outcome changed. Missing amounts in the structured data do not establish omissions in the financial statements.

## Why the remaining cases matter

For each company-year look for a filing under the same SEC issuer identifier (CIK) concerning registration, reporting or listing. [Form 15](https://www.sec.gov/files/form15.pdf) includes reporting suspensions. [Form 25](https://www.sec.gov/files/form25.pdf) can concern removal of a particular class from listing. Neither establishes what happened to the common shares, why a result is missing, or whether an investor lost money.

|May result|Company-years|Form 15|Form 25|Both|Either, counted once|
|---|---:|---:|---:|---:|---:|
|Missing|358|217|224|184|257 (71.8%)|
|Known|2,878|63|165|41|187 (6.5%)|
|Of the missing, no original|281|213|214|182|245 (87.2%)|

Those large differences make it hard to treat known results as typical of all peers. Among the 281, four have a nearby foreign annual report, none a nearby change in 10-K year end or transition filing under this rule. We did not substitute another period, entity or filing type. Company reorganizations, identifier changes and the affected securities require separate evidence.

## What we checked

- Freeze matches from [the original study](profit-pairs.md) and its historical filters, including the exclusion of 144 candidates with shared filings discovered even in later years. The [design fingerprint and May totals](../artifacts/studies/us-pair-gaps.json) were saved on 30 December 2026 UTC after seeing the initial win rates and before this comparison. There is no independent timestamp.
- Use the [SEC archives](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) dated 26 December 2026 and received on 28 December UTC. Read all retained submission pages for each matched CIK, including unlinked pages. Reconcile exact calendar-year 10-K and 10-K/A entries with the [original index](sec-cash.md). Keep one original 10-K. For FY2022 pairs, for instance, FY2023 must close on 31 December 2023. Both the filing date and the acceptance date in New York must be later than that close and no later than 31 May 2024 or, for the extended check, 31 August 2024. These dates are study choices.
- Match the original filing number and fiscal year for annual `us-gaap:NetIncomeLoss` and closing `us-gaap:Assets` in USD. Require positive assets and keep losses. No amendments or later comparative figures. Use the [original precision](profit-pairs.md). For the two verification dates, `may` and `august` contain wins, losses, ties, missing high cash only, missing peer only, and missing both. The `reasons` vector counts known, no original, outside the window, multiple qualifying originals, no XBRL flag, conflicting amounts, neither amount found, only income missing, only assets missing and nonpositive assets, in order. The `late` vector repeats these categories in August for timing cases alone.
- For the notice check both dates must fall between January 1 of the outcome year and the May cutoff, inclusive. Some notices come after the original selection. Never use them to pick peers. In `known`, `unresolved` and its subset `absent`, count company-years, then any 15-12B/15-12G/15-15D, any 25/25-NSE, both groups, [NT 10-K](https://www.sec.gov/files/form12b-25.pdf) with the target close, other 10-K periods or 10-KT, then 20-F or 40-F. The last two flags require a period end within 90 days of December 31 and filing and acceptance after that end. Flags can overlap. No amendments count.

## Reproduce offline

Use Java 21, Maven, Node and Python 3.11+ with time zone data and EdgarTools 6.7.0. Set absolute paths to the [rank inputs](profit-ranks.md) (`RANK_JOB`), the [original index, panel and ZIPs with receipts](sec-cash.md) (`RUN`, `BULK`) and a fresh private directory outside Git (`CHECK`). A new archive would change the study. Create `$CHECK/STOP` to interrupt scanning. Keep the audit and inputs private.

[Java](../src/java/src/main/java/filings/us/PairGaps.java) and [Python](../src/quant_alternative_data/evaluation/us_pair_gaps.py) reproduced the member and pair checks twice. The replay compares pair identities, original filing numbers, profit ratios, reasons, notice flags and final counts. Both implementations share the source archives and the original sample.

```sh
python -B -m unittest tests.test_us_pair_gaps tests.test_profit_pairs
mvn -B -ntp -f src/java/pom.xml clean verify
node --test --test-isolation=none tests/us-pair-gaps.test.mjs

(
  set -euC
  umask 077
  mkdir "$CHECK"
  mkdir "$CHECK/edgar"
  export EDGAR_NETWORK_MODE=offline EDGAR_LOCAL_DATA_DIR="$CHECK/edgar"
  java -Xmx1600m -jar src/java/target/filing-audit.jar us-pair-gaps \
    "$RANK_JOB/members.csv" "$RUN/screen/index.csv" "$BULK" "$CHECK/STOP" > "$CHECK/private.json"
  python -B -m src.quant_alternative_data us-pair-gaps \
    "$RANK_JOB/members.csv" "$RUN/screen/index.csv" "$RUN/panel.csv" \
    "$BULK" "$CHECK/private.json" "$CHECK/STOP" > "$CHECK/annual.json"
  node --input-type=module - "$CHECK/annual.json" <<'JS'
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {records} from './docs/us-pair-data.mjs';
assert.deepEqual(records,JSON.parse(readFileSync(process.argv[2])));
JS
)
```
