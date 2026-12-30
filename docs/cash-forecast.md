# Does a cash forecast need all the details?

[简体中文](cash-forecast.zh-CN.md) · [Explore mainland China](cash-forecast.html?market=CN#en) · [Read the US exception](cash-forecast.html?market=US&year=2022#en) · [Other US companies](cash-forecast.html?market=US&sample=additional&test=extra#en) · [Read the accounts](cash-accounts.md)

In **all six mainland tests**, the sum of inventory, receivables and payables adjustments beat using the three amounts separately. Average absolute error in next year’s rank fell from 18.190 percentage points with just profit and operating cash to 17.804 with the sum. The separate items gave 17.963. This is a modest improvement in forecasting operations. It does not establish a return on the stock.

In the US pilot, three tests covered only 113 company-years. Adding three separate amounts made the average error **0.064 points larger** even though two years improved. Omit 2022 and the estimated change reverses, to a 0.209 point reduction. The US pilot depends heavily on that one year.

We repeated the test on 720 other US issuers, with 2,577 company-years across six tests. Separate items cut the average error by 0.0948 points against the starting model. Once the sum was in hand, the gain from using separate items was just 0.0005 points.

## What the numbers mean

The target is next fiscal year’s net operating cash flow divided by that year’s closing total assets. Each firm receives a rank within its market and year, expressed as a fraction. Subtract its industry average. A gap of 0.10 between forecast and outcome counts as ten percentage points of error. We average absolute errors over the same firms within each year and then give each test year equal weight. A company can appear in several years.

The starting model uses current operating cash and consolidated net profit. The sum model adds one signed amount for the three adjustments combined. The detailed model adds the three amounts separately. Divide every input by current year-end assets. Add the signed amounts **before** ranking for the sum model. Both how we rank and how many coefficients we estimate change. This test cannot tell whether the difference comes from estimation noise or ranking.

### Mainland exchange-listed A shares

|Base year|Pairs|Training pairs|Starting error|Sum error|Separate error|Starting − separate|Sum − separate|
|---|---:|---:|---:|---:|---:|---:|---:|
|2019|2827|3896|18.534|18.170|18.306|0.227|-0.136|
|2020|2993|6443|18.926|18.658|18.772|0.154|-0.114|
|2021|3599|9270|17.973|17.578|17.756|0.217|-0.178|
|2022|3954|12263|18.363|17.859|18.100|0.263|-0.240|
|2023|4259|15862|17.610|17.267|17.416|0.194|-0.149|
|2024|4495|19816|17.736|17.292|17.426|0.310|-0.134|
|Equal-year mean|22,127 total| |18.190|17.804|17.963|+0.228|−0.159|

### US pilot, original filings

|Base year|Pairs|Training pairs|Starting error|Sum error|Separate error|Starting − separate|Sum − separate|
|---|---:|---:|---:|---:|---:|---:|---:|
|2022|37|63|12.844|12.757|13.453|-0.609|-0.696|
|2023|38|101|16.264|15.904|16.020|0.244|-0.116|
|2024|38|138|13.877|13.813|13.704|0.173|0.108|
|Equal-year mean|113 total| |14.329|14.158|14.392|−0.064|−0.235|

The last two columns show reductions in error from using separate amounts. Compute differences before rounding. The comparison with the starting model was primary, the one with the sum secondary. The sum also beat the starting model in all nine mainland and US pilot tests. That last comparison follows by subtraction and is descriptive. Do not choose a model by looking at these years and then call them a validation set.

### Other US companies

The table keeps the original company list. [Screen from the first joint filing](sec-joint.md) to see why two more company-years qualify and why a forecast can change even when the test companies stay the same.

In 2019 the separate items beat the sum by 0.2330 percentage points. Both models still did worse than using profit and operating cash alone. [In 2024](cash-forecast.html?market=US&sample=additional&year=2024&test=extra#en) both beat that starting point, with the sum ahead of the separate items.

|Base year|Pairs|Training pairs|Starting error|Sum error|Separate error|Starting − separate|Sum − separate|
|---|---:|---:|---:|---:|---:|---:|---:|
|2019|408|489|11.1026|11.3651|11.1322|-0.0296|0.2330|
|2020|409|878|12.0188|12.0275|12.1170|-0.0982|-0.0894|
|2021|465|1286|10.7862|10.5465|10.5927|0.1935|-0.0462|
|2022|441|1695|11.2871|11.0999|11.1177|0.1694|-0.0178|
|2023|432|2160|11.2504|11.2030|11.1279|0.1226|0.0751|
|2024|422|2601|12.3335|11.9709|12.1224|0.2111|-0.1515|
|Equal-year mean|2,577 total| |11.4631|11.3688|11.3683|+0.0948|+0.0005|

Separate items beat the starting model in four tests and the sum in two. Omit one test at a time and the improvement ranges from +0.0715 to +0.1334 points against the starting model and −0.0460 to +0.0309 against the sum. Omit 2019 and the sum wins. [Restoring 144 candidates with shared filing numbers](cash-forecast.html?market=US&sample=additional&test=extra&exclude=0#en) gives 2,613 scored pairs and a 0.0014 point advantage over the sum.

We wrote a separate plan on 29 December 2026 UTC. We excluded all 191 pilot issuers, kept the original accounting, ranking and training rules, then fitted the models from scratch. The years overlap and we knew the earlier results. This retrospective check leaves the prospective test open. See [selection and reproduction for the additional companies](sec-cash.md).

## Does a single year drive the original results?

Omit one year from the average at a time. Keep each original forecast, including its training history. In mainland China the primary reduction ranged from +0.211 to +0.242 points. The secondary comparison stayed negative (−0.167 to −0.142). In the US pilot the primary result ranged from −0.218 to +0.209. The secondary result ranged from −0.406 to −0.004. These ranges are not confidence intervals. See [the annual calculations](cash-forecast.html?market=US&test=extra#en).

## Selection and timing in mainland China and the US pilot

The project fixed this comparison on 28 December 2026 UTC before computing these results. We had already seen earlier profit, price and R&D studies and individual filings. The question draws on [Barth, Cram and Nelson (2001)](https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows). Our rank target, three adjustments and tests differ from theirs. The [plan fingerprint](../artifacts/studies/cash-fingerprints.json) identifies the private study record. We have no independent timestamp for that record.

Only December 31 base years from 2016 through 2024 enter, with outcomes through 2025. Neither the CN1 blind cases nor the reserved 2026–30 fiscal years enter. The years below include formation and training years as well as tests.

|Screen, company-years|Mainland|US pilot|
|---|---:|---:|
|Original candidates|29,546|1,674|
|Statement dates pass|29,494|1,556|
|Usable profit, assets and cash|29,481|1,181|
|Also have all three signed items|29,136|318|
|At least five firms in the industry|29,084|292|
|Next cash and positive assets observed|28,649|280|
|At least five comparable outcomes in the industry|28,570|280|
|Paired observations in scored years only|22,127|113|

- **Mainland.** Start with membership and industry in the frozen [cash-quality study](decade.md). It required positive sales, other controls and a June entry price. Require a unique group statement of each type after each fiscal close through the next May 31, using both reported dates. All three current statements must have the same actual release date. There were 52 mismatches. Another 13 differed between direct and indirect operating cash to the fen. We used later database snapshots, so date screens cannot establish what was first visible. Next-year cash and assets must have the same actual date. No next income, membership or adjustment data are required.
- **US.** Use the [186 verified issuers](us-vintages.md) and earlier two-digit SIC. Selection depends on 2020 coverage and later classifications. We exclude five unresolved histories. Dropping three issuers that share a filing accession with another member leaves all annual paired counts and errors unchanged. This check covers shared accessions within the cohort only. SEC receipts were obtained later. They do not verify real-time availability.
- **Japan and Hong Kong.** The [original reports](cash.html#en) illustrate scope and timing. They cannot supply a comparable historical universe.

### How to read the adjustments

Keep the signs of the mainland reconciliation. The source field `decr_oper_payable` means a **decrease in operating receivables**, despite its name. The other fields are `decr_inventories` and `incr_oper_payable`. We checked the signs against [six original reports from Tagen](cash-accounts.md). [Jinhe, PDF p. 166](https://static.cninfo.com.cn/finalpage/2024-03-30/1219465099.PDF#page=166), reports −84,336,646.703 yuan for the receivables adjustment and leaves inventory blank. Preserve the third decimal. The missing inventory excludes this observation. All intermediate monetary columns use integer thousandths of local currency.

In the [SEC Companyfacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) data, reverse `IncreaseDecreaseInInventories` and `IncreaseDecreaseInAccountsReceivable`, retain the sign of `IncreaseDecreaseInAccountsPayable`. [Dover’s 2024 10-K](https://www.sec.gov/Archives/edgar/data/29905/000002990525000006/dov-20241231.htm) shows +4,418, −43,894 and +9,076 in USD thousands. The net is −30,400. Use USD, US GAAP, a full calendar year, matching filing date, accession, fiscal year, FY period and 10-K. Filing and New York acceptance dates must both be within the five-month window. Accept repeated identical values. Treat conflict, missing tags and broader captions as unavailable.

In [the US pilot in 2024](cash-forecast.html?market=US&year=2024#en), 166 on-time filings yielded 44 with all three exact tags, including 41 with all starting inputs. Two lacked the required profit concept and one the required cash concept. Three more lacked the next result, leaving 38. A filer may still have disclosed the information under a different caption. For instance [Texas Instruments](cash.html?company=txn&year=2024#en) combines payables and accruals in its statement. We kept that broader line out of the model.

## Ranking and training

Require five firms in each industry after checking all current inputs. Rank predictors over the **full formation set** with average ranks for ties. Center by industry. Later missing outcomes must not change those ranks. Rank outcomes separately within the market-year set with at least five observed outcomes per industry and center on those industry means.

Use a year for training or scoring only with at least 30 comparable observations. Pool eligible training cohorts through base year minus two, with at least two such cohorts. Keep the same rows for all three models. Fit ridge regression with no intercept and penalty `0.001 × number of training pairs` on the sum-of-squares scale. In the US pilot, 2016, 2017 and 2019 had 19, 19 and 28 pairs. The 2022 forecast could train on 2018 and 2020 only. The [interactive view](cash-forecast.html?market=US&year=2022#en) lists all eligible training years.

## Reproduce offline

The [published results](cash-results.mjs) include no company observations or price tests. To recompute, use an authorized copy of the exact [inputs](../artifacts/studies/cash-fingerprints.json). Set `CONTRACT` to the local A-share manifest, `DECADE` to the unchanged directory of annual cohorts and `SEC` to the verified index, panel and agreement directory. Set `FACTS` to the retained Companyfacts folder with receipts. Choose a new `RUN` under the project data root outside Git. Use Java 21, Maven, Python 3.11+, time zones and DuckDB. The SEC check used EdgarTools 6.7.0 and the independent calculation used pandas 2.3.3 and NumPy 2.4.6. Separate Python environments are fine.

~~~sh
mvn -B -ntp -f src/java/pom.xml clean verify
jar=src/java/target/filing-audit.jar
python -B -m unittest tests.test_cash_inputs tests.test_cash_forecast tests.test_us_study
node --test tests/cash-forecast.test.mjs

umask 077
mkdir "$RUN"
export EDGAR_NETWORK_MODE=offline EDGAR_LOCAL_DATA_DIR="$RUN/edgar"
mkdir "$EDGAR_LOCAL_DATA_DIR"
java -jar "$jar" us-sec "$SEC/index.csv" "$FACTS" > "$RUN/base.csv"
cmp "$RUN/base.csv" "$SEC/panel.csv"
java -jar "$jar" us-sec "$SEC/index.csv" "$FACTS" --cash > "$RUN/tags.csv"
python -B -m src.quant_alternative_data cash-forecast sec-check \
  "$SEC/index.csv" "$FACTS" "$RUN/tags.csv" > "$RUN/receipt.json"
python -B -m src.quant_alternative_data cash-forecast prepare \
  "$CONTRACT" "$DECADE" "$SEC" "$RUN/tags.csv" "$RUN/receipt.json" "$RUN/private"
INPUT="$RUN/private/accounts.csv"
python -B -m tests.check_cash_sources "$CONTRACT" "$DECADE" "$INPUT" artifacts/studies/cash-fingerprints.json
java -jar "$jar" cash-forecast "$INPUT" > "$RUN/audit.csv"
python -B tests/check_cash_forecast.py "$INPUT" > "$RUN/reference.csv"
python -B -m src.quant_alternative_data cash-forecast compare \
  "$INPUT" "$RUN/audit.csv" "$RUN/reference.csv" --private "$RUN/stress" > "$RUN/cash-results.mjs"
cmp "$RUN/cash-results.mjs" docs/cash-results.mjs
python -B tests/check_cash_forecast.py "$INPUT" --stress "$RUN/stress/price-check.json" | cmp - "$RUN/reference.csv"
~~~

[Java](../src/java/src/main/java/filings/cash/CashForecast.java) uses QR. [Python](../src/quant_alternative_data/evaluation/cash_forecast.py) solves the normal equations. An [independent calculation](../tests/check_cash_forecast.py) uses a singular value decomposition. Every count and blank must agree and error rates must match within `1e-10`. The [independent mainland join](../tests/check_cash_sources.py) checked 14 fields for all 29,546 candidates. EdgarTools checked 6,303 cells, including 3,374 populated values, across the original 191 histories and all eleven years before study exclusions.

The optional private file checks price sensitivity for the change from the starting model to the detailed model only. It uses the highest and lowest fifths at formation, four assumed charges of 25 basis points, and separate missing-exit stresses. We did not simulate execution or portfolio returns. A [later private check](cash-prices.md) adds the sum and a comparison controlling for current company characteristics.
