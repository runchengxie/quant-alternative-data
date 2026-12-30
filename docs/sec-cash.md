# Can a larger US sample settle the cash forecast?

[简体中文](sec-cash.zh-CN.md) · [Compare models](cash-forecast.html?market=US&sample=additional&test=extra#en) · [Annual errors and method](cash-forecast.md)

For 720 other US filers, keeping inventory, receivables and payables separate reduced the average error by 0.0948 percentage points against the starting model. Almost all that advantage was available from their sum. The difference between the two forecasts averaged just 0.0005 points and changed sign across years. These are errors in the rank of next year’s operating cash relative to assets. We did not test investment returns.

The six tests cover 2,577 company-years. Some firms recur. Only 193 of the 720 appear in all six tests and 130 appear once. The original US pilot had just 113 scored observations. The models here never train on those companies.

## What qualified

We recorded the [plan fingerprint](../artifacts/studies/sec-cash-fingerprints.json) on 29 December 2026 UTC before computing these scores. It has no independent timestamp. We knew the pilot results and had seen asset coverage in the [SEC bulk files](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). The archives were dated 26 December and received on 28 December UTC. They describe earlier filings using later records and a single industry classification. The issuer screen can use information from later years. Calendar years overlap the pilot.

The starting list contains 21,115 Companyfacts entries. In order, we removed one without a submissions entry, 42 with unresolved histories, the other 185 pilot issuers, 12,532 without a December 31 original 10-K in the window, 185 without usable industry codes and 2,739 in SIC groups 60–69. Six pilot issuers were already in the history exclusions. None of the 191 entered this study.

We reopened all 42 rejected histories and checked the pages that intersected the screening window. Of 50 pages with discrepancies, 44 had filing dates outside the range stated in the index, one had a different number of records and five had both problems. The out-of-range rows included four 10-Ks and one amendment. These inconsistencies concern page metadata. They do not establish that an issuer made a reporting error.

Of 5,431 candidates, 130 shared an original filing number with another candidate. A wider check against all readable histories in the scan identified another 14. Exclude all 144 from every year, leaving 5,287. This conservative screen cannot resolve all common ownership. The [sensitivity check](cash-forecast.html?market=US&sample=additional&exclude=0&test=extra#en) restores all 144 before recomputing industry ranks and training. It has 734 issuers and 2,613 scored observations.

The [full directory check](sec-joint.md) found four additional candidates with shared filings. Excluding them did not change these scores. [Applying the dates](cash-forecast.html?market=US&sample=additional&joint=dated&test=extra#en) changes both the training data and two test records.

## How 5,287 became 422

The first column below counts company-years in the nine formation years, including training. The second follows the [2024 forecast](cash-forecast.html?market=US&sample=additional&year=2024#en) to the 2025 outcome.

|Screen|2016–24|2024|
|---|---:|---:|
|Candidate slots|47,583|5,287|
|One timely original 10-K with structured data|25,461|2,645|
|Profit, cash and positive assets|20,858|2,422|
|Also all three exact adjustments|4,543|529|
|Five or more firms per industry|3,947|467|
|Next cash and assets observed|3,510|429|
|Five or more observed pairs per industry|3,455|422|
|Used to score forecasts|2,577|422|

In 2024, 563 of the 2,645 filings had all three tags. Of these, 34 lacked at least one starting input. The screen excludes broader captions and missing tags. A company may have disclosed the information elsewhere.

For the wider 5,431 candidates, the ten filing years through 2025 give 54,310 slots. There were 29,211 timely, unique originals marked as structured (XBRL), 23,659 missing slots, 927 outside the cutoff, 461 without XBRL and 52 ambiguous. We counted 3,244 timely amendments and took no amounts from them. We retained the identity of each unique non-XBRL filing and left the amounts blank.

Require a filing date and a New York acceptance date after the fiscal close and through May 31. Match the exact original accession, filing date, USD unit, fiscal year, FY label and full calendar year, with assets at December 31. Keep one distinct amount per concept. The original [sign, ranking and training rules](cash-forecast.md) apply. The first forecast in 2019 trained on 179 pairs from 2016 and 310 from 2017. The 2018 outcome would use 2019 accounts. No fit uses that adjacent cohort.

## Offline reproduction

Java reads the ZIP without extracting individual files. EdgarTools 6.7.0 independently checked the six amounts and blanks on the same filing index. All 325,860 positions agreed, including 123,644 with values. This cross-check shares the selection index and cannot discover omissions in the archive. Java, Python and a separate pandas and NumPy calculation agreed on sample sizes and training windows. The tolerance for absolute differences in rank errors was `1e-10`.

Use Java 21, Maven, Python 3.11+ with time zone data, EdgarTools 6.7.0, pandas 3.1.2 and NumPy 2.4.6. The two Python checks can use separate environments. Set `BULK` to the folder with both ZIP files and their original receipts, `PILOT` to the verified 191-line identifier file and `RUN` to a new private folder under the project data root, outside Git. A fresh SEC download cannot reproduce a historical archive. For a new snapshot omit `--pages` and inspect the JSON privately. Only the [reviewed aggregate](cash-replay.mjs) belongs on Pages.

~~~sh
set -eu
umask 077
mvn -B -ntp -f src/java/pom.xml clean verify
jar=src/java/target/filing-audit.jar
python -B -m unittest tests.test_sec_cash tests.test_cash_forecast tests.test_cash_inputs
mkdir "$RUN"
mkdir "$RUN/edgar"
export EDGAR_NETWORK_MODE=offline EDGAR_LOCAL_DATA_DIR="$RUN/edgar"
python -B -m src.quant_alternative_data sec-cash index "$BULK" "$PILOT" "$RUN/screen"
java -jar "$jar" us-sec "$RUN/screen/index.csv" "$BULK" --bulk-cash > "$RUN/panel.csv"
python -B -m src.quant_alternative_data sec-cash prepare "$RUN/screen" "$RUN/panel.csv" "$RUN/model"
python -B -m src.quant_alternative_data sec-cash verify "$BULK" "$RUN/screen" "$RUN/panel.csv" > "$RUN/agreement.json"
input="$RUN/model/accounts.csv"
java -jar "$jar" cash-forecast "$input" --us-only > "$RUN/java.csv"
python -B tests/check_cash_forecast.py "$input" > "$RUN/check.csv"
python -B tests/check_cash_forecast.py "$input" --issuers
python -B -m src.quant_alternative_data sec-cash compare "$RUN/model" "$RUN/java.csv" "$RUN/check.csv" "$RUN/agreement.json" --pages > "$RUN/cash-replay.mjs"
cmp "$RUN/cash-replay.mjs" docs/cash-replay.mjs
node --test tests/cash-forecast.test.mjs
~~~

## Check the interactive page

Open [the US comparison](cash-forecast.html?market=US&sample=additional&test=extra#en) at a 320 px width. Tab to a different comparison, press Enter and then Space to switch it back. Repeat with the two sample selectors. Focus must stay on the selected button after the redraw. The mean gap is +0.0005 points. Move the slider to 2024. The value should be −0.1515 with 422 pairs. Choose Keep all under Shared 10-K filings and reload. The setting and year must persist and the note should report 2,613 scored observations.
