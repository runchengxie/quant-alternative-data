# How much does a broken table change the comparison?

[简体中文](revenue-continuations.zh-CN.md) · [Try both choices](reading.html?compare=000789&pages=joined#en) · [Original sample](revenue-pairs.md)

[Annual headers](revenue-periods.md) added another 22 pairs and one difference. The results below describe the preceding pass.

We could compare 84 more pairs of annual reports after joining tables across a page break. Five of the additional pairs showed different FY2024 revenue in the original and in the next year's comparative. The share with different numbers rose from 31 of 779 (3.98%) to 36 of 863 (4.17%). All counts below refer to a selected archive reviewed on 29 December 2026 UTC.

## Two decisions change the sample

The first choice adds a pair only when two ways of reading the same PDF agree. The second limits which external records can disqualify an original figure. The figures in the reports stay fixed.

| Include cross-page tables | Allow later records to disqualify the original | Readable | After dated checks | With both download receipts |
|---|---|---:|---:|---:|
| No | Yes | 31 / 779 | 12 / 263 | 11 / 251 |
| No | No | 31 / 779 | 14 / 265 | 13 / 253 |
| Yes | Yes | 36 / 863 | 14 / 286 | 13 / 273 |
| Yes | No | 36 / 863 | 16 / 288 | 15 / 275 |

Each cell gives differences / pairs left. The [original screens](revenue-pairs.md) for currency, issuer, name and listing apply before the dated checks. The archive favors recent filers. A download receipt records when a copy was obtained. None of these dates prove what a trading system knew then.

Five pairs had conflicting external records for the original FY2024 figure. Four were in the first pass and one was new. In each case, the record on the original publication date matched the original amount. For each of those codes we checked subsequent consolidated records for FY2024 against the comparison column at its printed precision. All five subsequent amounts matched that column. Four records carried the next annual report's date, one an earlier date. Only two pairs had passed the other checks. A later value can therefore remove an earlier, verifiable difference from a retrospective sample.

The date option ignores later type 1 records for the same instrument when checking each original amount. A match on the original release day is still necessary. Earlier or undated conflicts, two different amounts on the same day and mismatched security identifiers still block. The comparative needs its own type 4 record on the later report's date. We cannot infer why a figure changed.

## Files and pairs

- [One issuer with multiple versions](business-mix.md) stays separate. Its three reports never enter the 949 remaining pairs.
- Out of 170 initially unreadable pairs, 94 had at least one split table. Eight had two, giving 102 reports. [Java](../src/java/src/main/java/filings/cn/RevenueColumns.java) first accepted 83. Allowing explicit full-year date lines, RMB unit labels and page numbers brought this to 93. Six had repeated year labels. Three had other intervening text. A readable split could still have an unreadable companion.
- [PDFBox](https://pdfbox.apache.org/download.html) read the original PDF pages for 1,662 same-page candidates and 102 split reports. Both columns, their printed precision, scale and currency evidence matched for all 1,662 and 93 respectively. Three splits were readable by the second method alone. Neither method accepted six. No process errors occurred in the completed run.
- We had inspected five of the 94 pairs before writing the rule. All five were recovered, including one difference. Of the other 89 pairs, 79 were recovered, including four differences. The development work used table layouts in this set. These counts do not estimate accuracy on unseen filings. Of the 86 still unreadable, ten involve split tables.
- The original Java scan for seven line items and its same-page two-column option each reproduced their earlier files byte for byte on all 1,898 layouts. The original 779 pairs and their adjustment boxes remain unchanged. No pair needed a rounding allowance.

The cross-page option requires adjacent physical pages, a consolidated title, one current/prior year label pair in order, a unit and a distinct revenue row. It accepts at most twelve intervening nonblank lines of recognized forms. The Java reader uses the saved Poppler layout. [Python](../src/quant_alternative_data/evaluation/revenue_rows.py) separately searches the PDFBox text in that same page window. This checks transcription within a selected window. It cannot show that the window was the right one or confirm the consolidation perimeter. Independent human review remains open.

## Reproduce offline

Run the [original comparison](revenue-pairs.md) first. Use its `JOB`, `SAVED`, `COLUMNS` and `JAR`. Set `PREVIOUS` to its completed `NEW` directory and `ARCHIVE` to the original PDF root. Use absolute canonical paths to new private directories for `EXTRA`, `BOX` and `OUT`. The three directories must be distinct and outside Git. The [input hashes](../artifacts/studies/revenue-continuations.json) cover the original Java scans, the initial review and sample, new Java output and the manifest of all secondary readings.

Use Linux, Python 3.11+, Java 21, Bubblewrap with unprivileged user namespaces and the official PDFBox 3.0.8 standalone JAR verified against its [SHA-512](https://downloads.apache.org/pdfbox/3.0.8/pdfbox-app-3.0.8.jar.sha512). Set `PDFBOX` to the JAR and `RUNTIME` to a self-contained Java 21 runtime with `java.desktop,java.logging,java.management,jdk.charsets,jdk.unsupported`. The original run used Poppler 26.12.0 and an isolated Java 21 runtime. No reader needs network access.

```sh
set -eC
umask 077
mkdir "$EXTRA"
java -Xmx620m -jar "$JAR" cn-statements "$JOB/saved.csv" "$SAVED" \
  --revenue-continuations > "$EXTRA/extra-saved.csv"
java -Xmx620m -jar "$JAR" cn-statements "$JOB/fresh.csv" "$JOB/fresh/layout" \
  --revenue-continuations > "$EXTRA/extra-fresh.csv"
python -B -m src.quant_alternative_data revenue-pages "$ARCHIVE" "$JOB" "$COLUMNS" \
  "$BOX" "$RUNTIME" "$PDFBOX"
python -B -m src.quant_alternative_data revenue-continuations "$JOB" "$COLUMNS" \
  "$PREVIOUS" "$EXTRA" "$BOX" "$OUT" > "$EXTRA/counts.mjs"
cmp "$EXTRA/counts.mjs" docs/revenue-continuations.mjs
```

The [page reader](../src/quant_alternative_data/evaluation/revenue_pages.py) rechecks the original hash and size, then supplies one file to an isolated process. An early attempt stopped when the temporary copy exceeded an 8 MiB file limit. The completed run started fresh with a per-file limit at least as large as the verified input. To pause between files, create `STOP` in `BOX`. After checking the reason and clearing that marker, append `--resume` to the page command with unchanged inputs and runtime. A completed run cannot resume. The [comparison](../src/quant_alternative_data/evaluation/revenue_continuations.py) rejects an incomplete or changed manifest. Keep all readings private. Only the [fixed counts](revenue-continuations.mjs) go to Pages.

Without the archive run `python -B -m unittest tests.test_revenue_pages tests.test_revenue_pairs tests.test_revenue_continuations`, `mvn -B -ntp -f src/java/pom.xml -Dtest=RevenueColumnsTest,StatementAuditTest test` and `node tests/revenue-sensitivity.test.mjs`.
