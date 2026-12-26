# Which US annual reports can we compare?

[简体中文](us-vintages.zh-CN.md) · [Change the year](vintages.html#en) · [Markets](international.md) · [Learn the Java module](java-audit.md)

The July 2026 SimFin snapshot loses most old observations once we require a version dated by the following May 31. In FY2020, 160 of the same 185 firms have usable cash and next-year earnings pairs in the latest snapshot. Restricting the first publication date leaves 159. Checking both publication and revision dates leaves zero. Matching facts to original SEC 10-K accessions recovers 114. A late revision date alone cannot tell us whether the figure changed.

## Where the observations go

The larger [SimFin sample](international.md) starts with 2,640 issuers with positive FY2020 revenue. First publication dates leave 2,620. The revision screen leaves 89. Of those, 86 have industry and net income, 29 have positive year-end assets and all 29 report operating cash flow. None also have the next year's profit under its own deadline. This snapshot ends at FY2024 for eligible income statements. The chart uses a dash for unavailable FY2025 outcomes.

We selected 191 US issuers from the local archive before reading the amounts. Five have an unresolved history page. Of the 186 left, one has multiple SimFin identifiers. The comparison fixes the remaining 185 identities and uses the same two-digit SIC codes for both sources. The SEC study retains all 186. In FY2020, 126 firms have cash inputs and 115 survive the outcome and industry checks. This explains the extra observation in the SEC study.

## Selection and timing

- Check receipts and hashes across the 1,574 retained submissions directories. Require exactly one qualifying FY2020 December 31 XBRL 10-K filed by May 31, 2021. Exclude SIC 60–69 and malformed codes. In the five largest two-digit groups (28, 73, 49, 38, 35), sort by SHA-256 of `sec-v1-fy2020-` plus the ten-digit CIK. Take at most 40 per group.
- In each year from FY2015 through FY2025, require a unique original filing with both filing date and New York acceptance date after year-end through the following May 31 inclusive. Record amendments separately. The 2,046 primary issuer-years include 1,873 original filings, 171 without an original and two outside the window. There are 83 in-window amendments.
- The [SEC Companyfacts API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) supplies extracted facts. We did not read every filing document. Require matching CIK, accession, filing date, FY, reporting period, US GAAP and USD. Use January 1 through December 31 for flows and December 31 for assets. [Accepted concepts](../src/java/src/main/java/filings/us/Statements.java) are explicit. Equal amounts collapse. Conflicting values stay missing, including 142 revenue observations. Company-specific tags and noncalendar years can be absent.
- Five archived histories did not meet the directory date check. A separately retained copy agreed on row counts but contained 15 out-of-range entries, all one day late and none annual. Keep all five issuers out of the primary result. A joint filing can cover multiple issuers. Keep CIK in the key and separately remove all three such issuers.

## What the associations measure

Compare within each fiscal year. Require at least five observations per industry and 30 in the year. Rank the inputs and outcome, use average ranks for ties, remove the linear effect of the ranked baseline and industry indicators from both, then correlate the residuals. Average yearly correlations equally.

| Study | Outcome and adjustment | Primary | Add five review cases | Remove joint issuers |
|---|---|---|---:|---:|
| (Operating cash flow − net income) / year-end assets | Next-year net income / assets, holding current profitability and industry fixed | 1,006 pairs in ten years, +0.246 | +0.242 | +0.246 |
| Three-year R&D expense weighted 1, 0.8 and 0.64, newest first, over current revenue | Next-year revenue growth, holding current R&D / revenue and industry fixed | 602 pairs in eight years, −0.101 | −0.094 | −0.101 |

The cash association is negative in nine raw comparisons and positive in all ten adjusted ones. Current profit enters both the cash measure and its control. This result depends on the specification. R&D needs three successive observed expenses. The usable years start in FY2017. All eight adjusted comparisons are negative.

The FY2020 selection and later industry codes leak information about earlier years. Surviving next-year observations may differ from missing ones. These are exploratory operating associations. The receipts establish when we obtained today's files. They cannot establish when a historical investor could access each number. There are no stock returns, portfolio weights or out-of-sample performance claims here.

## Offline reproduction

Use an empty private directory `RUN` outside Git, JDK 21, Maven, zstd and a Python environment with EdgarTools 6.7.0. The independent check used statsmodels 0.15.0, SciPy 1.18.0 and NumPy 2.2.6. Use a licensed July 7, 2026 SimFin USA archive and its external manifest hash as `USA_ARCHIVE` and `USA_SHA256`. Use the project submissions tree as `SUBMISSIONS`. `REVIEW` contains the separate historical files and their .meta receipts. Without it, omit the option and do not compare the sensitivity including those issuers.

Supply the retained [SEC](https://www.sec.gov/about/developer-resources) files in `FACTS` as `CIK##########.json` with `.json.meta` receipts containing the exact source URL (`url`), byte count (`bytes`), lowercase `sha256` and UTC `received_at`. These commands use local inputs. The first build can fetch libraries. Use new output paths after any failure.

~~~sh
set -eu
umask 077
set -C
mvn -B -ntp -f src/java/pom.xml clean verify
jar=src/java/target/filing-audit.jar
vintage() { python -B -m src.quant_alternative_data us-vintages "$@"; }
vintage stage "$USA_ARCHIVE" "$RUN/simfin" --sha256 "$USA_SHA256"
java -jar "$jar" us-snapshot "$RUN/simfin" > "$RUN/steps.csv"
vintage index "$SUBMISSIONS" --review "$REVIEW" > "$RUN/index.csv"
java -Xmx448m -jar "$jar" us-sec "$RUN/index.csv" "$FACTS" > "$RUN/panel.csv"
export EDGAR_NETWORK_MODE=offline
export EDGAR_LOCAL_DATA_DIR="$RUN/edgar-local"
vintage check "$RUN/index.csv" "$FACTS" "$RUN/panel.csv" > "$RUN/agreement.json"
vintage compare "$RUN/panel.csv" "$RUN/agreement.json" "$RUN/simfin" "$RUN/steps.csv" > "$RUN/summary.json"
python -B tests/check_us.py "$RUN/panel.csv" "$RUN/summary.json"
vintage chart "$RUN/summary.json" > "$RUN/vintage-data.mjs"
cmp docs/vintage-data.mjs "$RUN/vintage-data.mjs"
~~~

On December 26, 2026, Java and Python agreed on the 30 SimFin year and filter combinations. [EdgarTools](https://github.com/dgunning/edgartools) parsed the same retained SEC bytes separately. All 10,505 field comparisons across 2,101 issuer-years agreed, including 7,720 populated fields. This checks extraction from one source. SciPy and statsmodels reproduced 54 raw and adjusted correlation pairs within 1e−10. Only reviewed numeric aggregates go to Pages.
