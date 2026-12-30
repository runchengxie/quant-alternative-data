# Which Japanese annual reports would we check first?

[简体中文](jp-reviews.zh-CN.md) · [Try the review list](jp-reviews.html#en) · [How we read EDINET](jp-ledger.md)

If a team can check one report in ten, the previous report's amendment history is a useful place to start in this sample. The history rule would find an average of 14.61 later amendments per 100 reports reviewed, compared with 10.10 for random selection. The difference was positive in each of the five years. Yet the rule would still miss about 86% of amended reports. We would retain a random sample for checking what a priority list misses.

**Our main question was whether a filing that slipped by a week added anything to history.** Its average contribution was only +0.060 per 100 reviewed. It was negative in four of five years and −0.016 on average without 2025. When we withheld the latest training cohort it was −0.090. We would leave this extra rule out. No returns, misstatements or fraud were measured.

| March close | Eligible | Later amendments | Places | Random per 100 | History per 100 | History and delay per 100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2021 | 1,832 | 177 | 183 | 9.662 | 13.636 | 13.631 |
| 2022 | 1,977 | 244 | 197 | 12.342 | 18.812 | 18.810 |
| 2023 | 2,018 | 216 | 201 | 10.704 | 13.971 | 13.934 |
| 2024 | 2,049 | 192 | 204 | 9.370 | 17.167 | 17.146 |
| 2025 | 2,059 | 173 | 205 | 8.402 | 9.470 | 9.837 |

## What was observable by June 30?

Use the [fixed annual directory](jp-ledger.md), with Japanese local dates. Start in March 2017 so that the first training year, 2018, has a prior filing. Keep one eligible filing per issuer and year with a March 31 close, 350–380 days inclusive, a single occurrence of its document ID and submission on or after the close. The fixed directory and status flags were observed later. They may miss former listings, edits or changes of identity.

1. Set the cutoff at the end of June 30 in year t. Of 10,410 March reports in 2021–25, 40 missed the cutoff. A further 345 lacked a comparable previous report from the same EDINET issuer by its own June 30. Another 90 had already been amended. We have 9,935 remaining reports and 990 places.
2. Count the first linked amendment to each current report from July 1 through June 30 of the following year inclusive. This is a calendar window of 365 or 366 days. It differs from the [365 days after submission](jp-ledger.html#en). The archive includes the final endpoint, June 30, 2026. We observed 1,002 such reports. An amendment may concern wording alone. A document ID cannot tell us whether earnings changed.
3. Require a direct link to the original ID, the same issuer and a submission time no earlier than that of the original. Of the 7,099 distinct amendments across the full archive, two point to original IDs with inconsistent period starts. Each has two or more distinct, nonempty dates. The other checked identifiers, period end and submission clock agree. Neither original is among the 30,694 eligible filings. We leave the dates unresolved and reject a replay if an ambiguity touches the selected population.

## Which information improved the list?

* History means any amendment to the preceding March report by the current cutoff, including one filed before the previous June cutoff. A delay means at least seven calendar days after the anniversary of the prior submission. This is relative to the company’s own timing. It says nothing about a legal deadline. Only 55 of 9,935 reports met that condition, of which seven received a later amendment. The final-week check uses June 24–30.
* Estimate five rules from past cohorts. Use the pooled group, delay alone, history alone, history crossed with delay and history crossed with the final week. For each group estimate its probability as (amended + 1) / (reports + 2). Use the pooled estimate for an empty group. Start in 2018 and end in t−1. For 2021 the 5,596 training outcomes run through June 30, 2021. The alternative ends in t−2, so the final training outcome is a year earlier. A submission date never establishes a live receipt.
* Rank candidates by this fraction, highest first. Allocate the floor of 10% of each year's reports. Give equal scores equal shares of the places remaining at their cutoff. Random selection is equivalent to assigning the pooled probability to everyone. Compute expected amended reports per 100 reviews, the share of all amended reports found, and the share of places reassigned relative to history alone. The latter counts increases in weights, once. Independent random draws can differ even when the weights are identical.
* Average each measure over five years with equal year weights. Dropping a test year from the mean leaves the models unchanged. Repeated companies and a small delayed group limit interpretation. Average [squared probability error](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.brier_score_loss.html) was 0.090870 for pooled forecasts, 0.090610 for history and 0.090640 for history plus delay. Lower is better.

## What if the last place is tied?

In [2023](jp-reviews.html?year=2023#en), all 201 places came from the 272 issuers whose previous reports had amendments. Of these, 38 had an amendment to the current report. A uniform draw without replacement would yield 201 × 38 / 272 = 28.08 on average. Any integer from zero through 38 is possible. The distribution peaks at 28 with probability 15.70%. In [2025](jp-reviews.html?year=2025#en), all 200 with prior amendments fit, leaving five places among 1,859 others.

For n tied reports with h amendments and k available places, the chance of finding j in the tied group is `C(h, j) C(n−h, k−j) / C(n, k)`. Add any already selected amendments to the count. This describes possible draws from a fixed historical sample. It cannot quantify uncertainty about next year.

## How to check the calculations

We recorded the [plan](../artifacts/studies/japan-reviews.json) on 30 December 2026 UTC before joining timing and outcomes, after seeing the separate annual totals. We added the distribution of tied draws after seeing the comparisons. Neither note has an independent timestamp. See the [research and software review](reuse.md).

Use the frozen private paths defined in the [ledger replay](jp-ledger.md) and a fresh private directory. Keep both the window file and the audit JSON private.

```sh
set -eC
umask 077
mkdir "$CHECK"
mvn -B -ntp -f src/java/pom.xml clean verify
JAR=src/java/target/filing-audit.jar
java -Xmx512m -jar "$JAR" jp-window "$DIRECTORY" "$JP/index" > "$CHECK/windows.csv"
java -Xmx256m -jar "$JAR" jp-reviews "$CHECK/windows.csv" > "$CHECK/audit.json"
python -B -m src.quant_alternative_data jp-reviews "$JP" "$DIRECTORY" "$CHECK/windows.csv" "$CHECK/audit.json" > "$CHECK/panel.mjs"
cmp "$CHECK/panel.mjs" docs/jp-reviews-data.mjs
```

[Python](../src/quant_alternative_data/evaluation/jp_reviews.py) rechecks receipts and all 30,694 window decisions. [Java](../src/java/src/main/java/filings/jp/JapanReviews.java) uses the sealed output of the Java window reader. Compare annual counts, eight digests covering the issuer, inputs and outcome, and 50 digests covering the estimates and list weights. Integer and fraction comparisons are exact. Numerical metrics must agree within 10⁻¹⁰. An offline check with scikit-learn 1.9.1 on the same labels and probabilities reproduced all 50 Brier scores within 10⁻¹². All implementations share a source.

With no private data run `python -B -m unittest tests.test_jp_reviews`, `mvn -B -ntp -f src/java/pom.xml -Dtest=JapanReviewsTest test` and `node tests/jp-reviews.test.mjs`. The [published counts](jp-reviews-data.mjs) also support the history and random baselines and exact tie calculation.
