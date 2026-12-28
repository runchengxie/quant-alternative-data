# Check annual reports with Java

[简体中文](java-audit.zh-CN.md) · [Examples](getting-started.md) · [Archive](local-archive.md)

This offline tool verifies CNINFO PDF hashes and extracts US annual facts by original accession. The tests create temporary data. You can start without any filings.

To practise ranking firms and handling missing outcomes, run `mvn -B -ntp -f src/java/pom.xml -Dtest=WindowAuditTest test`. The [exercise](../src/java/src/test/java/filings/rd/WindowAuditTest.java) uses synthetic rows. The [two-market study](rd-markets.md) uses `rd-window` to check group assignments, medians and correlations independently.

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

## Try another batch

Supply a UTF-8 CSV with a header. Keep six-digit `code`, four-digit `year`, the static CNINFO finalpage `url` ending in a numeric ID and .PDF or .pdf, and lowercase `sha256`. Extra columns are ignored except for `path`. Without it, the checker uses the ID plus .pdf. With it, give every row a relative PDF path using / between components. Each component starts with an ASCII letter, digit, underscore or hyphen and can also contain dots between the first and last characters. IDs and paths must each be unique.

Read [Registry.java](../src/java/src/main/java/filings/Registry.java) for records and CSV validation, then [Audit.java](../src/java/src/main/java/filings/Audit.java) for streaming hashes and sets. In [AuditTest.java](../src/java/src/test/java/filings/AuditTest.java), try changing the second file in the duplicate test and predict which counts will change.

## Trace a missing exit with Java

Read [ExitWindow.java](../src/java/src/main/java/filings/exits/ExitWindow.java) to see why the same quote can imply different risks for a sale and a cover. Run `mvn -B -ntp -f src/java/pom.xml -Dtest=ExitWindowTest,ExitAuditTest test` on synthetic inputs. Put the first new quote on the delisting date. The original must remain missing. After packaging, use `cn-exits` for [offline replay](exit-evidence.md).

[NoticeAudit.java](../src/java/src/main/java/filings/exits/NoticeAudit.java) deduplicates the original assignments by code and target date. Run `mvn -B -ntp -f src/java/pom.xml -Dtest=NoticeAuditTest test` and move the second delisting date across the target in a temporary example. The Java reader must reject the ambiguity before writing any counts. Compare its result with the [Python check](exit-evidence.md).

## Read a consolidated income statement

Follow [StatementAudit.java](../src/java/src/main/java/filings/cn/StatementAudit.java) from the layout digest into [Heading.java](../src/java/src/main/java/filings/cn/Heading.java) and [Layout.java](../src/java/src/main/java/filings/cn/Layout.java). In [LayoutTest.java](../src/java/src/test/java/filings/cn/LayoutTest.java), swap the group and parent labels or blank a current-year column. Predict why the amount must be withheld, then run the tests. The [replay guide](statement-recovery.md) explains the private inputs. The default reader emits seven rows per filing. With `--revenue-parts` it emits one separate result per filing. In [RevenuePartsTest.java](../src/java/src/test/java/filings/cn/RevenuePartsTest.java), move current revenue into the previous year’s column. Trace why [RevenueParts.java](../src/java/src/main/java/filings/cn/RevenueParts.java) rejects it. Discard partial output on any nonzero exit in either mode.

```sh
mvn -B -ntp -f src/java/pom.xml -Dtest=LayoutTest,StatementAuditTest test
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
