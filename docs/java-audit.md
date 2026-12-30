# Check annual reports with Java

[简体中文](java-audit.zh-CN.md) · [Examples](getting-started.md) · [Archive](local-archive.md)

This offline tool verifies CNINFO PDF hashes and extracts US annual facts by original accession. The tests create temporary data. You can start without any filings.

To practise ranking firms and handling missing outcomes, run `mvn -B -ntp -f src/java/pom.xml -Dtest=WindowAuditTest test`. The [exercise](../src/java/src/test/java/filings/rd/WindowAuditTest.java) uses synthetic rows. The [two-market study](rd-markets.md) uses `rd-window` to check group assignments, medians and correlations independently.

## Keep the known side of an incomplete pair

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=ProfitSpreadsTest test`. The [exercise](../src/java/src/test/java/filings/model/ProfitSpreadsTest.java) covers the loss sign before rounding and inclusive thresholds. [ProfitSpreads](../src/java/src/main/java/filings/model/ProfitSpreads.java) uses the original earnings matches. Check the three-by-three counts against the [two US endpoints](profit-spreads.md) before trying the private replay.

## Why can two new results settle only one comparison?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=PairGapsTest,SubmissionLinksTest test`. Trace `oneNewMemberDoesNotNecessarilyGiveANewPair` through [PairGaps](../src/java/src/main/java/filings/us/PairGaps.java). Handle each company's deadline and missing amount separately before counting [US pairs](us-pair-gaps.md). Keep the earlier cash study on its original May window.

## Which two firms belong together?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=ProfitPairsTest test`. Four firms have scores 0, 3, 4 and 7, and the allowed gap is three. Starting with 3 and 4 loses a pair. Step through [the two saved suffixes](../src/java/src/main/java/filings/model/ProfitPairs.java), then change only the cash flows. Compare [the pairing and outcome signatures](profit-pairs.md). Only the latter can change.

## When does a shared filing affect a forecast?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=SubmissionLinksTest,JointReportsTest test` on Java 21. In the [five-company example](../src/java/src/test/java/filings/cash/JointReportsTest.java), one joint filing falls exactly on the outcome cutoff. All five forecasts remain. Only four outcomes qualify so the whole industry drops out of scoring. Compare with [the real filings](sec-joint.md).

## How many amendments would a reviewer find?

With Java 21 run `mvn -B -ntp -f src/java/pom.xml -Dtest=JapanReviewsTest test`. In [the tests](../src/java/src/test/java/filings/jp/JapanReviewsTest.java), try moving a correction across June 30. Then check how two equal probability fractions share the last place. Compare your answer with the [2023 example](jp-reviews.html?year=2023#en). The [full calculation](jp-reviews.md) also needs the private filing ledger.

## Which stock gets the last place?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=VenueSelectionTest,SelectionAuditTest test` without filings. Start with [a tied score](../src/java/src/test/java/filings/model/VenueSelectionTest.java), then compare [industry and exchange quotas](../src/java/src/main/java/filings/model/VenueSelection.java). The [full replay](rd-selection.md) uses two private snapshots. Verify identical memberships and arithmetic before publishing annual aggregates.

## Which words survive a page break?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=RdHeadingsTest,StatementAuditTest test`. In [RdHeadings](../src/java/src/main/java/filings/cn/RdHeadings.java), follow an exact match across a page boundary and a local match at a 40-character boundary. A single non-BMP character takes two Java `char` values. The [archive check](rd-screen.md) compares results with Python on every layout.

## Can a filing make the close?

Try [the Japanese filing test](jp-ledger.md) with `mvn -B -ntp -f src/java/pom.xml -Dtest=JapanWindowTest,JapanStatementsTest test`. [JapanWindow](../src/java/src/main/java/filings/jp/JapanWindow.java) streams the daily lists with Jackson, matches corrections by parent and compares calendar arithmetic. [JapanStatements](../src/java/src/main/java/filings/jp/JapanStatements.java) reads the sealed pilot ZIPs with Java XML APIs. Try a repeat submission, a change of fiscal year-end and two different amounts for one fact.

## Can a firm on neither list change the answer?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=ProfitRanksTest test`. Start at [the tied cutoff and missing outcomes](../src/java/src/test/java/filings/model/ProfitRanksTest.java). In [ProfitRanks](../src/java/src/main/java/filings/model/ProfitRanks.java), follow the fractional weights, then the two choices at each step in `extreme`. Compare the dynamic program with [the pairwise calculation](profit-ranks.md) on the same rankings.

## Which line establishes an annual amount?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=KoreaAnnualTest test`. Compare the [fourth-quarter package](../src/java/src/main/java/filings/kr/DartArchive.java) with the [row reader](../src/java/src/main/java/filings/kr/DartRows.java) and [issuer-year checks](../src/java/src/main/java/filings/kr/DartYear.java). In the [example](../src/java/src/test/java/filings/kr/KoreaAnnualTest.java) one repeated value agrees, another conflicts. Filter before combining amounts and keep an eligible profit outcome even when cash is missing. [Archive procedure](kr-annual.md).

## Would a later change of name alter a forecast?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=KoreaCashTest test`. Start with the [synthetic annual panel](../src/java/src/test/java/filings/kr/KoreaCashTest.java) and follow [KoreaCash](../src/java/src/main/java/filings/kr/KoreaCash.java) through peer selection, tied ranks and a rolling fit. One exercise changes the next company name. The current membership stays fixed, but the exact-name rule scores 39 companies and the code-only rule scores 40. Another makes all earlier profits identical. The last rank correlation reaches one while the earlier training pairs offer no way to learn that relationship. For a local archive follow [the paired offline procedure](kr-cash.md).

## Which cost belongs with the sales figure?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=BusinessNoteTest,StatementAuditTest test`. In [the fixture](../src/java/src/test/java/filings/cn/BusinessNoteTest.java) the line labelled 营业总成本 includes more than the cost of sales. Follow [BusinessNote](../src/java/src/main/java/filings/cn/BusinessNote.java) from the group heading to the four amounts in each row. Change one digit of the prior cost in a local copy of the fixture and check where the reading stops. The [paired study](gross-profit.md) shows how to use `cn-statements … --business-note` and check the same originals with PDFBox.

## From the SEC archive to six annual tests

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=BulkFactsTest,CashForecastTest test`. Follow [BulkFacts](../src/java/src/main/java/filings/us/BulkFacts.java) through the ZIP receipt check, then find where [SecPanel](../src/java/src/main/java/filings/us/SecPanel.java) keeps a row for a missing report. Why does one synthetic issuer give ten rows but no test score? Compare `us-sec … --bulk-cash` and `cash-forecast … --us-only` in the [reproduction guide](sec-cash.md).

## Can one accounting change disrupt two comparisons?

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=InventoryAuditTest test`. In [InventoryAudit](../src/java/src/main/java/filings/inventory/InventoryAudit.java), follow the previous and next reports around a change. Why is one more year needed for average inventory? [Check all 40 reports](inventory.md) independently with Python.

## Freeze membership before reading an exit quote

Read [CashPricesTest](../src/java/src/test/java/filings/cash/CashPricesTest.java). In one test all exits are missing. Both groups must keep six firms. What should the observed mean show? Run `mvn -B -ntp -f src/java/pom.xml -Dtest=CashPricesTest,CashForecastTest test`, then try [the independent synthetic checks](cash-prices.md).

## Trace a forecast from the report to the error

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=CashForecastTest,SecPanelTest test`. Follow [CashEntry](../src/java/src/main/java/filings/cash/CashEntry.java) for amounts, [CashForecast](../src/java/src/main/java/filings/cash/CashForecast.java) for which rows were available and [RankRidge](../src/java/src/main/java/filings/model/RankRidge.java) for the math. Compare 29 and 30 pairs. Removing one next-year outcome must leave this year’s input ranks unchanged. [Reproduce the independent tests](cash-forecast.md).

## Follow a payment through two statements

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=CashAccountsTest test`. The [test](../src/java/src/test/java/filings/cash/CashAccountsTest.java) covers negative steps, changes between consecutive reports and unsafe intermediate totals. Follow [CashAccounts](../src/java/src/main/java/filings/cash/CashAccounts.java) from decimal input to an integer number of fen. Compare the result of `java -jar src/java/target/filing-audit.jar cash-accounts artifacts/studies/cash-accounts.csv` with [the published data](cash-accounts.mjs). [See the six years of statements](cash-accounts.md).

## Check what the forecast could use

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=SalesAuditTest test`. Follow the [test](../src/java/src/test/java/filings/rd/SalesAuditTest.java) from the current observations to the [training years](../src/java/src/main/java/filings/rd/LagForecast.java). For a 2024 forecast, 2022 is the last training cohort. Change a 2023 outcome in the synthetic input and check whether the 2024 prediction changes. See [the full calculation](sales-control.md) for the historical comparison.

## Recalculate a ratio and screen a local report index

Follow the [eight-company example](annual-accounts.md) for an exercise with real public filings. In [AnnualAudit](../src/java/src/main/java/filings/rd/AnnualAudit.java), use the exact midpoint to check which component explains more than half the rise in the R&D ratio. A 50/50 split is unresolved. The [unit tests](../src/java/src/test/java/filings/rd/AnnualAuditTest.java) include products that overflow a Java `long`. Try `mvn -B -ntp -f src/java/pom.xml -Dtest=AnnualAuditTest,ReportWindowTest test`.

The separate `hk-report-window` command reads an existing UTF-8 file of candidate announcements. It never opens an announcement. Use one JSON array of five strings per line. The following record is synthetic.

```json
["00123","2024-03-31","2024-06-28","示例(00123) - [年報] 二零二三╱二零二四年報","https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0628/2024062800123_c.pdf"]
```

```sh
java -jar src/java/target/filing-audit.jar hk-report-window "$ANNOUNCEMENTS"
```

Supply the five-digit code, candidate fiscal close, publication day, title including a parenthesised code and Chinese PDF identifier. Prepare one unique month-end candidate per announcement, keeping every rival entry for that code and period. Remove exact duplicate index rows before running. The candidate window ends at the close of the fifth following calendar month. The [offline reader](../src/java/src/main/java/filings/hk/ReportWindow.java) checks both path dates, title year, scope warnings and multiplicity. It accepts historical HTTP identifiers only as data. The output names the line, period, reason and whether the code has candidates for the same closing month in years t−2, t−1, t and t+1. The example is a candidate without a complete window.

Use the [synthetic tests](../src/java/src/test/java/filings/hk/ReportWindowTest.java) for fiscal ranges, Chinese numerals, split documents, corrections and ambiguous dates. A pass cannot verify the issuer, content, filing vintage, reporting perimeter or trading eligibility. Keep restricted index inputs and outputs private.

## Learn Java with two years of filings

Start with records and time zones in [Filing.java](../src/java/src/main/java/filings/us/Filing.java). Move the acceptance time one second past 03:59:59 UTC in the cutoff test and check the New York date. Follow the Jackson stream in [CompanyFacts.java](../src/java/src/main/java/filings/us/CompanyFacts.java) into the BigDecimal comparisons in [Statements.java](../src/java/src/main/java/filings/us/Statements.java). In [SnapshotTest.java](../src/java/src/test/java/filings/us/SnapshotTest.java), next-year profit is zero. Move the revision date back one day and predict how many pairs survive.

```sh
mvn -B -ntp -f src/java/pom.xml -Dtest=FilingTest,SecPanelTest,SnapshotTest test
```

After packaging, use `us-snapshot` to count survivors at each step and `us-sec` to extract original 10-K observations. See the [US reproduction guide](us-vintages.md). The remaining examples cover CNINFO PDFs.

## Run from the repository root

Use JDK 21 and Maven 3.9. The first build downloads dependencies. The archive hash check needs only Java 21 after packaging. The optional page check also uses Poppler.

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar --help
```

For the [100 development reports](../artifacts/studies/filings.csv), set `PDF_ROOT` to the directory containing files such as `1212667588.pdf`. Set `RESULTS` to a separate, empty directory outside Git.

```sh
java -jar src/java/target/filing-audit.jar artifacts/studies/filings.csv "$PDF_ROOT" > "$RESULTS/audit.csv"
```

Use a trusted, static directory on a case-sensitive Linux filesystem. Concurrent directory replacement is outside the safety model. The checker rejects symlinks below the root and only reads listed files. It never downloads, repairs or deletes files. Keep blind review data separate.

## Read the results

Each output row gives the stock code, fiscal year, announcement ID, status and actual hash when available. Exit 0 means all rows match. Exit 1 means at least one file is missing, changed (`mismatch`), unsafe or unreadable. Exit 2 signals invalid input or a failed run. Discard partial output on exit 2.

The terminal summary counts distinct hashes and company-year pairs among matches only. Two versions can yield two hashes for one company-year. A matching hash alone tells you nothing about page readability, original publication time or sample representativeness.

## Verify one range after an interruption

Use [panel-range](../src/java/src/main/java/filings/PanelRange.java) when the archive is stable again and you know which records have already passed. Check the intended volume and watch the host for new errors. Keep downloads and other writers idle. This command reads files. It cannot diagnose the disk or detect a transport retry that the operating system recovered.

Use absolute canonical paths for a trusted, unchanged CSV (`REGISTRY`), its document directory (`PDF_ROOT`) and a stop marker (`STOP`) in an existing directory. Take the lowercase `REGISTRY_SHA256` from an approved record made before the interruption. For the exact research inventory, see the `registry` field in the [recorded fingerprints](../artifacts/studies/rd-coverage.json). A different batch needs its own fingerprint. If you only have a new hash, it cannot establish that the list is unchanged.

```sh
java -jar src/java/target/filing-audit.jar panel-range \
  "$REGISTRY" "$REGISTRY_SHA256" "$PDF_ROOT" 21 30 "$STOP"
```

This example checks records 21 through 30 inclusive. Count parsed CSV records, starting at 1 after the header, even if a field contains a line break. The entire registry must pass the hash and format checks first (limit 20,000,000 bytes). Only the selected documents are opened. A stop marker at the supplied path or a file named `STOP` in either the registry directory or the document root interrupts the check between files. No output files, background process or automatic retries are created.

- Accept only exit 0 and one complete summary. Match the registry digest, full row count, first and last record, successful count and bytes. A success covers only the specified range. Keep the original audit unchanged.
- Exit 1 stops at the first missing, unsafe, unreadable or mismatched document. Exit 2 covers an interruption, bad input, failed output or other check error. With any interruption or new device error, set the whole current range aside. Investigate before reading further.
- Only join nonoverlapping, gap-free ranges against the same pinned registry, archive and unchanged files. Check total bytes and rows against the original inventory. A series of range summaries cannot replace the per-file CSV required by research jobs.

Run `mvn -B -ntp -f src/java/pom.xml -Dtest=AuditTest,PanelRangeTest test` on the [synthetic cases](../src/java/src/test/java/filings/PanelRangeTest.java). The earlier full audit continues after a file finding and keeps its existing CSV format.

## Try another batch

Supply a UTF-8 CSV with a header. Keep six-digit `code`, four-digit `year`, the static CNINFO finalpage `url` ending in a numeric ID and .PDF or .pdf, and lowercase `sha256`. Extra columns are ignored except for `path`. Without it, the checker uses the ID plus .pdf. With it, give every row a relative PDF path using / between components. Each component starts with an ASCII letter, digit, underscore or hyphen and can also contain dots between the first and last characters. IDs and paths must each be unique.

Read [Registry.java](../src/java/src/main/java/filings/Registry.java) for records and CSV validation, then [Audit.java](../src/java/src/main/java/filings/Audit.java) for streaming hashes and sets. In [AuditTest.java](../src/java/src/test/java/filings/AuditTest.java), try changing the second file in the duplicate test and predict which counts will change.

## Trace a missing exit with Java

Read [ExitWindow.java](../src/java/src/main/java/filings/exits/ExitWindow.java) to see why the same quote can imply different risks for a sale and a cover. Run `mvn -B -ntp -f src/java/pom.xml -Dtest=ExitWindowTest,ExitAuditTest test` on synthetic inputs. Put the first new quote on the delisting date. The original must remain missing. After packaging, use `cn-exits` for [offline replay](exit-evidence.md).

[NoticeAudit.java](../src/java/src/main/java/filings/exits/NoticeAudit.java) deduplicates the original assignments by code and target date. Run `mvn -B -ntp -f src/java/pom.xml -Dtest=NoticeAuditTest test` and move the second delisting date across the target in a temporary example. The Java reader must reject the ambiguity before writing any counts. Compare its result with the [Python check](exit-evidence.md).

## Read a consolidated income statement

Use `cn-statements MANIFEST LAYOUTS --revenue-columns` to read both fiscal columns on one page with their printed precision and evidence. See the [paired report audit](revenue-pairs.md). Use `--revenue-continuations` instead for [the adjacent-page check](revenue-continuations.md). It adds the physical page of the title and year labels. Omit both options to read seven line items, one output row per item.

Run `cn-statements MANIFEST LAYOUTS --revenue-periods` only on the [fixed extension](revenue-periods.md). [RevenuePeriods](../src/java/src/main/java/filings/cn/RevenuePeriods.java) distinguishes absolute years, repeated labels and a relative year under a full annual caption. The ordinary commands keep their original output.

Follow [StatementAudit.java](../src/java/src/main/java/filings/cn/StatementAudit.java) from the layout digest into [Heading.java](../src/java/src/main/java/filings/cn/Heading.java) and [Layout.java](../src/java/src/main/java/filings/cn/Layout.java). In [LayoutTest.java](../src/java/src/test/java/filings/cn/LayoutTest.java), swap the group and parent labels or blank a current-year column. Predict why the amount must be withheld, then run the tests. The [replay guide](statement-recovery.md) explains the private inputs. The default reader emits seven rows per filing. With `--revenue-parts` it emits one separate result per filing. In [RevenuePartsTest.java](../src/java/src/test/java/filings/cn/RevenuePartsTest.java), move current revenue into the previous year’s column. Trace why [RevenueParts.java](../src/java/src/main/java/filings/cn/RevenueParts.java) rejects it. With `--page-readings`, [PageReadings.java](../src/java/src/main/java/filings/cn/PageReadings.java) validates a second reading of fields still missing. Try changing the page with the currency unit in [PageReadingsTest.java](../src/java/src/test/java/filings/cn/PageReadingsTest.java). Why does Java accept the facing page and reject a third page in a two-page report? Discard partial output on any nonzero exit.

```sh
mvn -B -ntp -f src/java/pom.xml -Dtest=LayoutTest,StatementAuditTest,RevenuePartsTest,PageReadingsTest test
java -jar src/java/target/filing-audit.jar cn-statements --help
```

## Compare two discussions

Use [the A7 walkthrough](discussion.md) to trace section headings, physical pages and adjacent years. Run `mvn -B -ntp -f src/java/pom.xml -Dtest=DiscussionTest,DiscussionAuditTest test`. Change just one year in the fixture and compare the two text distances.

## Check supply relationships against cited pages

Start with `mvn -B -ntp -f src/java/pom.xml -Dtest=LinkAuditTest test`. Follow the CSV match in [LinkAudit.java](../src/java/src/main/java/filings/LinkAudit.java) and the mocked page reader in [LinkAuditTest.java](../src/java/src/test/java/filings/LinkAuditTest.java). Try replacing a full-width letter with a different letter. The reader normalizes width and spacing. A missing label still fails the check.

To reproduce the [industry table](x1.md), use Node.js and Poppler’s `pdftotext` on the archive host. Set `VERIFIED` to the directory containing the [rechecked development registry](research-panel.md), `ROOT` to that registry’s PDF root and `NEW` to a fresh private output directory. Run after packaging. Nothing is downloaded.

```sh
node tests/network-citations.mjs > "$NEW/links.csv"
java -jar src/java/target/filing-audit.jar cn-links "$VERIFIED/registry.csv" "$ROOT" "$NEW/links.csv"
```

[The export](../tests/network-citations.mjs) includes one row per filing. The verifier checks the code, fiscal year, URL, SHA-256 and file bytes before reading the specified one-based PDF page. Each row must have a unique code-year and digest. Only the cited files are opened. This snapshot gives `files=78 links=458 context=6 missing=0`. The six background strings come from three pages. A substring match does not validate meaning, direction or legal identity. Exit 1 reports missing names by index. Exit 2 means an input, extraction or output error. Discard incomplete results. Page text stays local.
