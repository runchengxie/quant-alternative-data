# When last year's revenue changes

[简体中文](revenue-periods.zh-CN.md) · [Compare the four reading rules](reading.html?compare=000789&pages=annual#en) · [A company example](reading.html?compare=000789#en)

In 37 of 885 readable pairs (4.18%), the FY2025 comparative differed from the FY2024 operating revenue in the original report. A backtest using the newer figure for both dates could change its selections. We have not measured returns or established that a change was a correction.

The archive contains 950 A-share codes. [One has several versions](business-mix.md). Of the 949 remaining pairs, 64 still lack at least one reading. Even if all 885 readings are right, the share of differences across these 949 pairs could be as low as 37/949 (3.90%) or as high as 101/949 (10.64%). Those extremes assume zero or 64 additional differences. Neither estimates a market-wide rate.

## Four ways to read the same files

Each line adds to the previous one. Cells show different amounts / pairs. The last two columns use the original rules for currency, issuer, listing and dated reference figures.

| Rule | Readable | Dated checks | Both download receipts |
|---|---:|---:|---:|
| [First pass](revenue-pairs.md) | 31 / 779 | 12 / 263 | 11 / 251 |
| [Join adjacent pages](revenue-continuations.md) | 36 / 863 | 14 / 286 | 13 / 273 |
| [More explicit year labels](reading.html?compare=000789&pages=explicit#en) | 36 / 873 | 14 / 288 | 13 / 275 |
| [Allow current and prior](reading.html?compare=000789&pages=annual#en) | 37 / 885 | 15 / 297 | 14 / 284 |

[Ignoring later updates](reading.html?compare=000789&pages=annual&record=dated#en) when checking each original restores two more pairs with differences in every row. This gives 17 / 299 after dated checks and 16 / 286 with download receipts on the last line. The readings never change. We still require a separate record for the comparative on the next report's publication date. Download receipts give the time we obtained a copy.

## Where the extra 22 pairs came from

We examined all 86 incomplete pairs from the second pass. The table groups them by the original Java result and counts how many reports in the pair now have a reading.

| Earlier obstacle | Neither | One | Both |
|---|---:|---:|---:|
| No accepted revenue row in either report | 16 | 1 | 2 |
| Year labels unresolved in both | 1 | 0 | 12 |
| At least one split table | 0 | 2 | 8 |
| Other combinations | 24 | 20 | 0 |
| All 86 pairs | 41 | 23 | 22 |

We kept all 29 earlier readings within these pairs. The new reader reproduced 28 and missed one. It supplied 38 of the 143 other readings. Six had both years printed once and six repeated the same headers on consecutive pages. These supplied ten complete pairs. The other 26 readings used “current” and “prior” on the same page as a full annual caption. Twelve additional pairs needed this interpretation, including the only new difference. One report on its own never counts as a completed pair.

[Java](../src/java/src/main/java/filings/cn/RevenuePeriods.java) starts from a consolidated income statement heading. [Python](../src/quant_alternative_data/evaluation/period_columns.py) works back from the two amounts. A total revenue line cannot substitute for operating revenue. A short note number needs a note column. We exclude mixed units, ambiguous years, explicit adjustments within the heading and parent-only statements. Both programs read the saved Poppler layout. Python also reads the corresponding PDFBox window. All 66 candidates agreed on header type, unit, currency evidence, both values and their printed precision. Of these windows, 36 were already available and 30 were newly read.

The work used layouts seen during development. All ten reserved issuers stayed out. Separate readers can share a mistaken interpretation. Issuer continuity, consolidation scope, changes in accounting policy and the availability of each version still need independent review. A missing operating revenue row remains missing.

## Reproduce the 29 December 2026 UTC check offline

Finish the [cross-page comparison](revenue-continuations.md) first. Keep its paths and runtime. Set `RESULTS` to its completed `OUT` directory and `EXTENSION` to a new absolute directory outside Git. Use the current Java 21 audit JAR. The [checksums](../artifacts/studies/revenue-periods.json) pin the design and header rules, earlier results, manifest, new Java output and PDFBox receipts. [Python](../src/quant_alternative_data/evaluation/revenue_periods.py) rejects an altered sample. Leave all individual files in the private archive.

```sh
set -eC
umask 077
mkdir "$EXTENSION"
python -B -m src.quant_alternative_data revenue-periods manifest \
  "$JOB" "$PREVIOUS" "$RESULTS" "$EXTENSION/saved.csv"
java -Xmx620m -jar "$JAR" cn-statements "$EXTENSION/saved.csv" "$SAVED" \
  --revenue-periods > "$EXTENSION/columns.csv"
python -B -m src.quant_alternative_data revenue-periods pages \
  "$JOB" "$PREVIOUS" "$RESULTS" "$EXTENSION/columns.csv" \
  "$ARCHIVE" "$RUNTIME" "$PDFBOX" "$EXTENSION/box"
python -B -m src.quant_alternative_data revenue-periods review \
  "$JOB" "$PREVIOUS" "$RESULTS" "$EXTENSION/columns.csv" \
  "$EXTRA" "$SAVED" "$BOX" "$EXTENSION/box" "$EXTENSION/review" \
  > "$EXTENSION/periods.mjs"
cmp "$EXTENSION/periods.mjs" docs/revenue-periods.mjs
```

For a pause between documents, use `STOP` in the new `box` directory, then follow the [same resume procedure](revenue-continuations.md) with the `pages` command. Without the archive, use `python -B -m unittest tests.test_revenue_periods`, `mvn -B -ntp -f src/java/pom.xml -Dtest=RevenuePeriodsTest test` and `node tests/revenue-sensitivity.test.mjs`.
