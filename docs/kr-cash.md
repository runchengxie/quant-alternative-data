# Korean earnings and operating cash

[中文](kr-cash.zh-CN.md) · [Annual comparison](kr-cash.html#en) · [International evidence](international.md)

Operating cash flow improved a forecast of next year’s profitability rank in all six Korean tests. In the main sample, adding cash flow to current earnings reduced mean absolute error from 16.867 to 16.394 percentage points. First subtracting earnings from cash reduced it to 16.649. A small difference in the ranking of reported earnings tells us little about stock returns. A trading test would need dated originals, investable prices and exits.

The [three-market comparison](profit-ranks.html?market=KR&year=mean#en) reproduces these Korean forecast errors and tests the highest fifth in each industry. Missing results can reverse the difference in selected profitability.

[Check which rows identify annual reports](kr-annual.md). Requiring explicit labels leaves 4,089 observations across three years. Each of these three tests matches the original. The [2022 example](kr-cash.html?view=labels&year=2022#en) shows why an earlier forecast can lose its outcome.

## Why the two cash forecasts differ

Take three totals from the consolidated accounts. Let A be year-end assets, P net profit or loss, C operating cash flow. The baseline uses P/A. Add either (C−P)/A, the original question about cash backing, or C/A, a check on how the subtraction affects the answer. The two sets of unranked variables span the same linear space. Here the model ranks the ratios first. The rank of a difference can change even when neither component changes rank. A fixed penalty also depends on the choice of inputs.

Here is one arithmetic illustration, separate from the data. With assets of 100, a company earning 1 and generating 5 in cash has a gap of 4. Another earns 8 and generates 10. It generates more cash but has a gap of only 2. A wide gap can reflect low earnings.

Over nine adjacent years from 2016 to 2024, the raw rank correlation between the gap ratio and next year’s P/A averaged −0.170. It was negative in all nine. Subtract each industry’s mean rank, then remove the linear association with current P/A rank from both variables. The resulting correlation averaged +0.148 and was positive every year. These are adjusted associations within the scored sample. The forecasts below use a different test.

## Six rolling forecasts

Each row starts with the indicated fiscal year and predicts the next. The first three errors are percentage points of the industry-adjusted rank. “Gain” subtracts the model’s error from the baseline error, so a positive number favors cash. “Cash floor” includes every firm initially selected and assigns missing outcomes the least favorable error difference, holding predictions and observed ranks fixed. We compute differences before rounding.

| FY | Formed | Scored | Profit | Add gap | Add cash | Gap gain | Cash gain | Cash floor |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2019 | 1429 | 1312 | 16.715 | 16.584 | 16.561 | 0.131 | 0.154 | -0.131 |
| 2020 | 1501 | 1355 | 16.970 | 16.830 | 16.544 | 0.140 | 0.427 | 0.114 |
| 2021 | 1546 | 1422 | 16.754 | 16.509 | 16.293 | 0.244 | 0.461 | 0.186 |
| 2022 | 1609 | 1473 | 17.318 | 17.083 | 16.737 | 0.235 | 0.580 | 0.241 |
| 2023 | 1657 | 1495 | 16.802 | 16.551 | 16.296 | 0.251 | 0.506 | 0.071 |
| 2024 | 1690 | 1549 | 16.642 | 16.338 | 15.935 | 0.304 | 0.707 | 0.371 |
| Six years | 9432 | 8606 | 16.867 | 16.649 | 16.394 | 0.218 | 0.473 | 0.142 |

Counts add across years. Errors and endpoints give each year equal weight. Dropping one scored year at a time puts the mean gap gain between 0.200 and 0.235 and the cash gain between 0.426 and 0.536. Using the code alone instead of the code and name keeps 9,018 observations. It gives mean gains of 0.228 and 0.489. A repeated code does not establish a continuous business.

- **Form the year.** Require all three items. Keep only three-digit industries with five or more eligible firms that year. Rank each predictor across the whole selected year, average ties, subtract the original industry mean rank and divide by the year’s count. Do this before looking at later matches. A company need not appear in ten consecutive years.
- **Score the next result.** Match the security code and the exact trimmed name. Next year requires P and positive A, even when C is unavailable. Keep changes of industry or listing venue between eligible years. Require five observed outcomes per original industry and 30 in the year. Calculate the target rank using the scored sample and the original industry. The correlation exercise re-ranks both sides on this sample. The forecast keeps its original predictor ranks.
- **Fit the model.** Pool earlier scored pairs after three years of labels. Use a linear model with no intercept, adding 0.001 times the sum of squared coefficients to mean squared training error. Score each model by mean absolute error on the same rows. For the 2019 inputs, the last training pair is 2018 → 2019. Waiting one extra year for labels leaves five forecasts, with a mean gap gain of 0.231. Neither timing convention removes revisions from the files.

## Where the result could change

The default match loses 826 of 9,432 observations. The next accounts are missing or fail eligibility in 359 cases. Another 363 have a different name. A further 104 are in groups that fall below five. For two forecasts a and b of the same unknown target y, the absolute value of |y−a| minus |y−b| cannot exceed |a−b|. Add or subtract that allowance for every unscored firm from the sum of observed gains, then divide by the entire formed cohort. Average those endpoints over years.

| Error reduction | Observed | All formed, lower to upper |
|---|---:|---:|
| Profit only to profit plus gap | 0.218 | −0.020 to 0.417 |
| Profit only to profit plus cash | 0.473 | 0.142 to 0.720 |
| Profit plus gap to profit plus cash | 0.255 | 0.039 to 0.427 |

The first bound was specified before reading the scores. We added the other two after seeing how direct cash performed. Direct cash could still lose to profit alone in the first year. The limits hold only for the fixed fits and observed ranks. A changed universe, new ranks or training on the missing outcomes could move them. Six overlapping annual cohorts cannot establish statistical reliability.

We also read each later report’s comparative amounts without replacing any input. All three matched in 7,814 cases. The gap model gained 0.231 points on average over six years there. Among the 783 cases with at least one different value it gained 0.043 and won in four years. Nine cases lack a full comparison. These groups use later information. A difference might reflect changed reporting scope or an amendment. It cannot date the change.

## Archive and reproduction

The [Financial Supervisory Service’s English DART bulk files](https://engopendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do) are a December 2026 snapshot of the 2016–25 annual accounts. Submitters can correct figures. The archives supply no usable first-publication and amendment history for this test. We verified 40 ZIPs against local receipts, including the changes-in-equity files used only for integrity. The broad three-item ledger matched an earlier extraction on all 17,785 security and closing-date keys and amounts. Its unit differs from the 18,089 code-years with at least one relevant row.

[The reader](../src/quant_alternative_data/evaluation/kr_dart.py) checks the URL, file length, SHA-256, annual consolidated member name and column names. It accepts the English or Korean annual label. From 2023 it accepts the literal null label only in a named annual statement inside a fourth-quarter archive. All 5,525 complete inputs in 2023–25 rely on that rule for assets and profit. The cash flow rows have annual labels. We retain KRW accounts for KOSPI and KOSDAQ with a single December 31 close. Exclude [industry prefixes 64–66](https://mods.go.kr/boardDownload.es?bid=12030&list_no=434392&seq=1#page=25) and require a single company name, sector and market within the annual items. Read IFRS Assets, ProfitLoss and CashFlowsFromUsedInOperatingActivities. Exact repeats are allowed, conflicting amounts are unusable. A blank never supplies a zero. There are 16,290 full inputs and 122 additional rows usable only as outcomes.

The [frozen design](https://github.com/runchengxie/quant-fundamental-research/commit/aaeedabef73c217348152cfe639abf38505fd0c9) follows the existing [rank study](decade.md). The [additional limits](https://github.com/runchengxie/quant-fundamental-research/commit/991a78fda508cbcb684fa564e614c5c671691da1) left the typed panel and every original estimate unchanged. The [input fingerprints](../artifacts/studies/korea-cash.json) bind the plans and the private map of archive names to receipt hashes. This is a local research record. Output and access to the underlying files remain separate.

Use an authorized local archive in `KR_ARCHIVE`, its matching manifest in `KR_MANIFEST` and a new empty directory in `KR_JOB`. Use absolute paths outside Git. The first step produces a private panel. Java 21 reconstructs memberships and uses a QR solver. The final Python step rereads the ZIPs, checks membership fingerprints and requires identical counts and missing values plus absolute agreement within 10⁻⁹ before writing a summary. These commands use a shared extraction and independent calculations. The [annual report check](kr-annual.md) also reads the ZIPs independently in Java. The public data omit errors for the few missing-comparative cases. The last command compares the remaining fields. Without the archive, run Maven and the Python and Node tests separately.

~~~sh
set -eu
umask 077
test -d "$KR_ARCHIVE" && test -f "$KR_MANIFEST" && test -d "$KR_JOB"
mvn -B -ntp -f src/java/pom.xml clean verify
python -B -m src.quant_alternative_data kr-cash "$KR_ARCHIVE" "$KR_MANIFEST" "$KR_JOB/panel.csv"
(
  set -C
  java -jar src/java/target/filing-audit.jar kr-cash "$KR_JOB/panel.csv" > "$KR_JOB/check.csv"
)
python -B -m src.quant_alternative_data kr-cash "$KR_ARCHIVE" "$KR_MANIFEST" "$KR_JOB/summary.json" --audit "$KR_JOB/check.csv"
python -B -m unittest tests.test_kr_dart tests.test_kr_cash
node tests/kr-cash.test.mjs
~~~

~~~sh
node --input-type=module - "$KR_JOB/summary.json" <<'JS'
import {readFileSync} from 'node:fs';
import {deepStrictEqual} from 'node:assert';
import {korea} from './docs/kr-evidence.mjs';
const data=JSON.parse(readFileSync(process.argv[2],'utf8'));
for(const mode of ['name','code']){
  data[mode]=data[mode].years;
  for(const row of data[mode])delete row.missing_gain;
}
deepStrictEqual(data,korea);
JS
~~~
