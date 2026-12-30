# Can we still score Korean forecasts when the report type is missing?

[简体中文](kr-annual.zh-CN.md) · [Why FY2022 loses its score](kr-cash.html?year=2022&view=labels#en) · [Original study](kr-cash.md)

Requiring an annual label on each row leaves the first three of six tests. Across those 4,089 company-years, adding operating cash flow reduced mean absolute rank error from 16.8130 to 16.4658 percentage points. It helped in each year. Accepting the annual file names under the original rule restores three more tests.

All 5,525 eligible company-years in FY2023–25 have the same pattern. The report type reads `null` for assets and net profit. The operating cash flow row explicitly identifies an annual report. All three amounts are present. To score the 1,609 eligible firms for FY2022 we need profit and assets from FY2023. The profit-only model hits the same gap.

## Three rules for the same files

| Annual evidence | Eligible | Scored | Test years | Profit only | Add cash less profit | Add cash | Error reduction with cash |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Original](kr-cash.html?view=labels&labels=archive#en) | 9,432 | 8,606 | 6 | 16.8668 | 16.6493 | 16.3942 | 0.4726 |
| [Explicit rows](kr-cash.html?view=labels#en) | 6,085 | 4,089 | 3 | 16.8130 | 16.6414 | 16.4658 | 0.3472 |
| [File names in all years](kr-cash.html?view=labels&labels=uniform#en) | 9,434 | 8,610 | 6 | 16.8736 | 16.6557 | 16.4007 | 0.4729 |

Counts total FY2019–24. Eligibility requires usable inputs and enough industry peers. If no outcome qualifies, the program counts eligible firms and skips fitting and scoring for that year. Errors in percentage points give each scored year equal weight. Differences precede rounding. The outcome is the rank of next year's net profit divided by year-end assets, less the average rank of the original industry. All three screens require the same security code and company name. The name-change comparison at the top of the page runs separately.

The explicit rule gives exactly the same lists, training counts and scores for FY2019–21 as the original study. It retains the FY2022 inputs and loses even the inputs in FY2023 and FY2024. The last three original tests cover 4,517 scored observations. The average reduction there was 0.5980 points, accounting for 63.3% of the sum of the six annual improvements. The difference between the three- and six-year means reflects different years. It cannot measure the effect of a label by itself.

With one more year of delay before using earnings in training, the original rule improved by 0.5245 points over five tests. The explicit rule improved by 0.4326 over two and the all-years rule by 0.5248 over five. These are reported earnings. We lack contemporaneous versions by company and did not test stock returns.

## Read the type before combining amounts

The [Financial Supervisory Service](https://engopendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do) supplies text exports from periodic reports. Corrections can change the figures. We reread the 40 retained ZIPs, checking the receipt, year, byte count and digest. Assets, profit and operating cash come from annual consolidated members in fourth-quarter archives. Separate statements and changes in equity get integrity checks only.

Count types after checking the target concept, KRW and a valid code, before checking the close and issuer filters. Accept Annual Report or 사업보고서. The original screen also accepts the literal `null` from FY2023. The uniform rule extends that exception to all ten years. It cannot fill a blank, reinterpret another report type or supply a missing amount.

| FY | Lines marked null | Original complete inputs | Assets and profit need the file label, cash explicit | Profit and assets with explicit labels |
| --- | ---: | ---: | ---: | ---: |
| 2016–21 | 0 | 9,024 | 0 | 9,120 |
| 2022 | 6 | 1,741 | 0 | 1,749 |
| 2023 | 4,227 | 1,783 | 1,783 | 0 |
| 2024 | 4,421 | 1,831 | 1,831 | 0 |
| 2025 | 4,608 | 1,911 | 1,911 | 0 |

One line can hold current and prior amounts. An issuer may have many lines. The last three columns count distinct codes per year. The last allows missing cash flow. Filter before combining duplicates. Conflicting values leave the amount unusable. See the [original study](kr-cash.md) for industry thresholds, name changes and missing results.

The [uniform rule](kr-cash.html?view=labels&labels=uniform&year=2021#en) accepts six more lines in FY2022, taking complete inputs from 1,741 to 1,743. This supplies two more outcomes for FY2021 and two more test records for FY2022. FY2023 and FY2024 each use four more training observations while their test lists stay fixed.

## Verification

We recorded the [plan and two supplements](../artifacts/studies/korea-annual.json) on 30 December 2026 UTC after seeing the original results. The first supplement followed the finding that all 5,525 records mixed explicit and missing labels, before we checked which items were involved. We added the second after seeing the six missing types in FY2022 and before testing a uniform rule. There is no independent timestamp. Both calculations use the same source. Original filings and amendment dates still need separate evidence.

[Java 21](../src/java/src/main/java/filings/kr/KoreaAnnual.java) streams the ZIP entries. [Python](../src/quant_alternative_data/evaluation/kr_annual.py) uses the central directory. The checks compare normalized lines including missing amounts, 17,785 complete triples before listing filters, annual accounts and the three sets of cohort lists. Python reproduced the original private 16,412-row panel byte for byte. The two implementations rank and fit separately. Absolute differences in errors must not exceed 10⁻⁹. The site contains only annual summaries.

Use the two private inputs from [the original study](kr-cash.md). Choose a new `CHECK` directory outside Git and use absolute paths. Keep the audit file private. Creating STOP there halts the scan before the next ZIP.

~~~sh
set -eC
umask 077
mkdir "$CHECK"
mvn -B -ntp -f src/java/pom.xml clean verify
java -Xmx1400m -jar src/java/target/filing-audit.jar kr-annual "$KR_ARCHIVE" "$KR_MANIFEST" "$CHECK/STOP" > "$CHECK/audit.json"
python -B -m src.quant_alternative_data kr-annual "$KR_ARCHIVE" "$KR_MANIFEST" "$CHECK/audit.json" > "$CHECK/result.mjs"
cmp "$CHECK/result.mjs" docs/kr-annual-data.mjs
~~~

Without the archives run `python -B -m unittest tests.test_kr_dart tests.test_kr_cash tests.test_kr_annual`, `mvn -B -ntp -f src/java/pom.xml -Dtest=KoreaAnnualTest,KoreaCashTest test` and `node tests/kr-annual.test.mjs`. See the [reuse review](reuse.md).
