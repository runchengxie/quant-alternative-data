# The same 422 issuers, a different cash forecast

[简体中文](sec-joint.zh-CN.md) · [Change the rule](cash-forecast.html?market=US&sample=additional&test=extra&joint=dated&year=2024#en) · [Original sample](sec-cash.md)

The two screens scored the same 422 issuers for FY2024. Using earlier years before companies first shared an annual filing added 11 observations to the training set. The forecast changed. Keeping inventory, receivables and payables separate increased the mean ranking error by 0.1495 percentage points against their sum. Excluding those companies in every year increased it by 0.1515 points.

I would keep the sum as the benchmark. Under the date rule, separate inputs reduced average error by 0.0026 points over six tests and won in only two years. Leave 2019 out and the sum wins. The target is the next year's operating cash divided by assets, ranked across companies and adjusted for industry. The study says nothing about stock returns.

## Six forecasts, four ways of choosing companies

The [original sample](sec-cash.md) excludes any issuer that shared a 2016–25 calendar-year 10-K number in the earlier scan, even in years before that happened. The extended scan found four more issuers. None had all the required inputs. The two all-years exclusions produced identical test lists and errors.

| Treatment of shared filing numbers | Scored company-years | Separate items vs baseline | Separate vs sum | Omit one year, separate vs sum |
| --- | ---: | ---: | ---: | ---: |
| [Keep all](cash-forecast.html?market=US&sample=additional&exclude=0&test=extra#en) | 2,613 | +0.0888 | +0.0014 | −0.0460 to +0.0319 |
| [Original, exclude 144](cash-forecast.html?market=US&sample=additional&test=extra#en) | 2,577 | +0.0948 | +0.0005 | −0.0460 to +0.0309 |
| [Full archive, exclude 148](cash-forecast.html?market=US&sample=additional&joint=ever&test=extra#en) | 2,577 | +0.0948 | +0.0005 | −0.0460 to +0.0309 |
| [Use the first joint filing date](cash-forecast.html?market=US&sample=additional&joint=dated&test=extra#en) | 2,579 | +0.0971 | +0.0026 | −0.0423 to +0.0331 |

Positive values denote a smaller mean absolute error in percentage points. Use equal year weights. When omitting one test year, leave the fitted models unchanged. These ranges show sensitivity to individual years. Issuers recur across years. Do not read these ranges as confidence intervals.

The [date rule](cash-forecast.html?market=US&sample=additional&joint=dated&year=2019&test=extra#en) checks the filing date and the acceptance date in New York. Both must have passed by May 31 of the following year. At the first shared filing in the window, remove the issuer from that cutoff onward. Check the outcome separately one year later. If the first joint filing falls between those two cutoffs, keep the forecast and withhold the outcome. This happened once for FY2020. Keep industry groups of at least five companies, first among firms with the required inputs and again among those with an outcome. Recalculate ranks and refit every year using pairs from t−2 and earlier.

| Fiscal year | Training records, all-years exclusion → date rule | Scored, all-years exclusion → date rule | Date rule, separate vs sum (pp) |
| --- | ---: | ---: | ---: |
| 2019 | 489 → 497 | 408 → 410 | +0.2272 |
| 2020 | 878 → 887 | 409 → 409 | −0.0782 |
| 2021 | 1,286 → 1,297 | 465 → 465 | −0.0419 |
| 2022 | 1,695 → 1,706 | 441 → 441 | −0.0176 |
| 2023 | 2,160 → 2,171 | 432 → 432 | +0.0758 |
| 2024 | 2,601 → 2,612 | 422 → 422 | −0.1495 |

Both additional scored records were for FY2019. For each, both reports preceded the first joint filing in the study window. Training gained seven FY2016 pairs and one each from 2017 and 2018, plus the two from 2019. Of the seven in FY2016, four came from previously excluded companies and three regained enough industry peers to qualify. Earlier records enter more than one fit. The two additional FY2020 forecasts had no additional scored outcomes.

## Where did the 36 observations go?

The full-period exclusion directly removed 30 scored records. Both reports in the pair used a shared number in 24 cases. Only the first did in one case and only the second in another. Neither did in four. Of these four, two pairs preceded the first shared filing. Six other records lost their industry comparison group at formation, two each in 2019, 2020 and 2024. Each loss is counted at its first failed step.

An accession identifies a submission. A submission can cover several registrants. The [SEC XBRL guide, November 2026, p. 130](https://www.sec.gov/files/edgar/filer-information/specifications/xbrl-guide-2026-11-20.pdf#page=130) explains how other entities can appear under a legal entity dimension. [CompanyFacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) focuses on standard concepts that apply to the filing entity as a whole. We never transfer an amount to a second company or infer who controls whom.

* In the [asset check](market-queue.md) across all fiscal year ends, nine original filing numbers matched a positive year-end USD asset amount for more than one issuer. The same two company identifiers account for all nine. Looking up every matched number in the wider directory found 1,044 shared numbers with at least one matched asset value.
* The forecast starts with 30,079 distinct original numbers for 5,431 December-year-end candidates. None of the nine numbers above appears in that set. Counting only shared numbers within the candidates found 364 numbers covering 130 candidates. The original broader scan flagged 144 candidates. The full submissions archive found 560 numbers covering 148 candidates. These counts use different populations.
* The retained archive has 998,668 company files, 5,588 history pages and one 16-byte placeholder. These are directory files. One file can list many reports. All listed history pages were present. The archive also has 101 pages absent from their issuer's directory. Only one row on these pages matched a study number. It duplicated an indexed record exactly on issuer, accession, form, period end and both clocks. It adds no observation. Unmatched claims or conflicting metadata on a study number would exclude the affected candidate for all years in the two new tests. No such case remained.

## Checks and limits

On 30 December 2026 UTC we recorded the [plan fingerprints](../artifacts/studies/sec-joint.json) after seeing the two original totals. We added the unlisted-page rule after the first scan stopped and after decomposing the 36 earlier losses, before inspecting the overlaps and new model results. Neither plan has an independent timestamp. The [earlier study](sec-cash.md) describes the two December snapshots, sector codes, exclusions, amount checks and model. Current metadata can include later changes. The date rule addresses one specific use of future information. It cannot establish historical receipt, independent companies, listing status or distinct economic exposure.

Use the same private inputs as [the SEC replay](sec-cash.md) and the [asset check](market-queue.md), with canonical absolute paths. Use a new private directory for `CHECK`. Keep the audit and membership signatures outside Git. A STOP file there interrupts the scan. Use the same local archive for the second run.

```sh
set -eC
umask 077
mkdir "$CHECK"
mvn -B -ntp -f src/java/pom.xml clean verify
java -Xmx1400m -jar src/java/target/filing-audit.jar us-joint "$BULK" "$RUN/screen/index.csv" "$ASSETS/coverage.csv" "$RUN/model/accounts.csv" "$CHECK/STOP" > "$CHECK/audit.json"
python -B -m src.quant_alternative_data us-joint "$BULK" "$RUN/screen/index.csv" "$ASSETS/coverage.csv" "$RUN/panel.csv" "$RUN/model/accounts.csv" "$CHECK/audit.json" > "$CHECK/chart.mjs"
cmp "$CHECK/chart.mjs" docs/sec-joint-data.mjs
```

[Java](../src/java/src/main/java/filings/us/SubmissionLinks.java) and [Python](../src/quant_alternative_data/evaluation/sec_links.py) read the ZIP independently. The [forecast audit](../src/java/src/main/java/filings/cash/JointReports.java) and [comparison](../src/quant_alternative_data/evaluation/sec_joint.py) check the same archive matches, first dates, four membership lists per year and rule, training counts and all model errors. The error tolerance is 10⁻¹⁰. Both readers use the same SEC archive. Without private inputs run `python -B -m unittest tests.test_sec_links tests.test_sec_joint`, `mvn -B -ntp -f src/java/pom.xml -Dtest=SubmissionLinksTest,JointReportsTest test` and `node tests/sec-joint.test.mjs`. See the [reuse review](reuse.md).
