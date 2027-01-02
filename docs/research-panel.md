# Annual report coverage and evidence

[简体中文](research-panel.zh-CN.md) · [Coverage chart](coverage.html#en) · [Engineering backlog](engineering-todo.md)

[Which stocks pass a project screen?](rd-screen.html#en) After separating all versions of three ambiguous years and the original pilot issuers, 12,474 reports remain. The [coverage test](rd-screen.md) tracks eight reader failures separately.

## Which stocks have every report from FY2016 to FY2025?

As of 29 December 2026 UTC, [299 stock codes](coverage.html?span=10#en) have all ten years on file. On 27 December none did. We checked 1,184 older PDFs already held for stocks with FY2021–25 coverage. This adds 6.55 GiB and no new codes.

| Fiscal year | 2016 | 2017 | 2018 | 2019 |
|---|---:|---:|---:|---:|
| Stock codes on 27 Dec | 3 | 3 | 3 | 44 |
| Added | 298 | 296 | 298 | 292 |
| Stock codes on 29 Dec | 301 | 299 | 301 | 336 |

The archive now holds 12,642 distinct PDFs (58,675,035,198 bytes) for 2,987 codes and 12,639 code-years. Three code-years have two files each. Counting each once leaves 950 two-year runs and 812 five-year runs ending in FY2025, unchanged. Two codes cover FY2015–24. A code can qualify at both ten-year endpoints, so do not add the rows.

[The first comparison](revenue-pairs.md) found 31 differences in 779 readable pairs from 950 codes. [Reviewing page breaks and annual headers](revenue-periods.md) brought this to 37 of 885. [Try all four rules](reading.html?compare=000789&pages=annual#en).

Starting from recent filers favors firms still disclosing in 2025. The table counts the entire archive. The earlier listing screen below uses a smaller set. Neither measures total market coverage. The file check cannot resolve a change of issuer, a corrected version or the first public release date. Review those before using a number in a forecast. The original revenue scan still covers only the first 10,000 PDFs.

### Reproduce the 29 December inventory

Use the original private 27 December registry as `PREVIOUS`. Set `HISTORY` to the new directory with the extended registry and the matching [Java PDF audit](java-audit.md). The command checks [three file digests](../artifacts/studies/annual-backfill.json), requires every old row to remain in place, excludes the reserved codes and accepts only new FY2016–19 gaps for stocks with five recent years. DuckDB and Python must agree on every annual count. The public file contains only counts and byte totals by year.

```sh
set -eC
umask 077
uv run --offline --no-project --with duckdb==1.4.3 python -B -m src.quant_alternative_data \
  archive-growth backfill "$HISTORY" "$PREVIOUS" > "$HISTORY/years.js"
cmp "$HISTORY/years.js" docs/coverage-history.js
```

## What did 1,458 more reports add?

On 27 December 2026 UTC we checked the [expanded archive](coverage.html?asof=2026-12-27&span=5#en) against the initial 10,000. It includes 1,457 FY2025 downloads, including [Infogem’s recovered filing](filing-review.md), and KFMI’s existing report from the [industry study](x1.md). Every PDF matched its recorded hash. This verifies file identity only. Three code-years have two different files each. A code change can break a run.

| Measure | Initial | Expanded | Increase |
|---|---:|---:|---:|
| Distinct PDFs | 10,000 | 11,458 | 1,458 |
| File contents (GiB) | 43.89 | 48.10 | 4.21 |
| Stock codes | 2,226 | 2,987 | 761 |
| Code-years | 9,997 | 11,455 | 1,458 |
| FY2025 codes | 287 | 1,745 | 1,458 |
| FY2024–25 pairs | 287 | 950 | 663 |
| FY2021–25 runs | 263 | 812 | 549 |
| FY2016–25 runs | 0 | 0 | 0 |

Of the additions, 761 were new stock codes in this archive, 34 had earlier records but no FY2024, 114 now run for two to four years, and 549 now cover at least five. The first 10,000 remain the denominator for the revenue scan. [FY2025 intake](universe.md) is still paused. File sizes count PDF bytes only. Task outputs and storage overhead are excluded.

### Which years were missing on 27 December?

Keep the same 812 codes. In the 2 December 2026 [security master](https://tushare.pro/document/2?doc_id=25) local snapshot, all matched once. Of these, 153 listed after 2016. The other 659 were already listed by 31 December 2016, with no delisting recorded through 31 December 2025. Together they lack 2,787 earlier code-years. Of the 659, 18 lack three, 472 lack four, and 169 lack all five. [Inspect the gaps](coverage.html?span=10#en).

| Fiscal year | 2016 | 2017 | 2018 | 2019 | 2020 |
|---|---:|---:|---:|---:|---:|
| On file | 1 | 3 | 3 | 12 | 489 |
| Missing | 658 | 656 | 656 | 647 | 170 |

The screen starts with recent files, so it can miss former listings. A missing code-year is a gap in this inventory. Verify identifiers, coverage obligations, corrections and access terms separately. Missing or ambiguous instrument matches, unusable dates and exits through FY2025 stay unknown. The [ten-year study](decade.md) uses structured statements. It does not require a full set of scanned reports.

### Reproduce the comparison offline

Use the checked-out code, Java 21 and the built [audit JAR](java-audit.md). Choose a **new** private directory NEW outside Git, with an existing parent. Set ROOT to the canonical archive root. Use only two approved, pre-screened manifests BASE (relative paths) and SUPPLEMENT (absolute paths named by announcement ID), and a canonical local Parquet file MASTER with listing dates. Pin their SHA-256 digests from the approved records before use. Never substitute a directory scan. The command does not independently select or exclude issuers.

```sh
umask 077
set -eC
python -B -m src.quant_alternative_data archive-growth prepare "$ROOT" "$BASE" "$SUPPLEMENT" "$NEW" \
  --base-sha256 "$BASE_SUM" --supplement-sha256 "$SUPPLEMENT_SUM"
java -Xmx240m -jar "$JAR" --panel "$NEW/registry.csv" "$ROOT" > "$NEW/audit.csv"
uv --offline run --no-project --with duckdb==1.4.3 python -B -m src.quant_alternative_data archive-growth \
  compare "$NEW" --instruments "$MASTER" --instrument-sha256 "$MASTER_SUM" > "$NEW/counts.js"
cmp "$NEW/counts.js" docs/coverage-data.js
```

The first step writes only the normalized registry and input receipt. Java checks the files. The comparison requires a complete matching audit, groups versions by stock code and year, and checks DuckDB consecutive counts against Python sets. The chart shows a dash before enough calendar years have elapsed. Counts begin at zero once a full window fits. No dates of first availability, prices or issuer rows are published here. See the [tool choices](reuse.md).

## First 10,000 PDFs (26 Dec 2026 UTC)

The initial sample uses 10,000 distinct originals before the follow-up, spanning 2,226 security codes and 9,997 distinct code-years. For each code require the ending year and the preceding four years. 1,263 codes qualify through FY2024 and 263 through FY2025. Different samples prevent inference about delistings.

At `6da5090`, `revenue-scan` and `revenue-query --summary` produced 4,677 candidates and 2,434 consecutive pairs. Seven pairs disagree on prior revenue. 5,317 need review and six files have multiple versions. Two years of figures for each of the five network issuers were separately checked against PDF pages. NSIG was converted from ten thousands of yuan. The 1,300-file study below is historical.

The 25 December 2026 snapshot has 1,300 distinct verified PDFs for 764 codes and 1,297 code-years. Three code-years have multiple files. There are 528 consecutive pairs but only 20 codes span FY2021–25. This is a fixed checkpoint, with no adjustment for code changes or estimate of market share.

## Which gap matters?

The [annual review](annual-review.md) needs the FY2025 disclosure window. Adding the first 9,000 entries of a frozen 13,598-candidate list to the first 1,000 files yields 1,263 complete FY2020–24 codes but only 24 for FY2021–25 **if all succeed**. The first 300 additions matched that prefix. Failures, duplicates and later index changes can change the outcome. The two windows measure different cohorts.

At 1,300, 529 incomplete codes with some FY2020–24 history could be filled with 1,768 candidates in that list. Eighteen need one each, 294 need three and 217 need four. This overlaps the queue. Do not enqueue it again.

## Local reproduction

Use Java 21, Maven, Python 3.11+, DuckDB (tested with 1.4.3) and, for text, pdftotext. Set WORK to a private task directory outside Git, ROOT to the archive root and JAR to the built filing-audit.jar. Use immutable registry copies and a fresh output directory.

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
JAR=src/java/target/filing-audit.jar
java -jar "$JAR" --panel "$WORK/registry.csv" "$ROOT" > "$WORK/audit.csv"
python -m src.quant_alternative_data research-panel diff "$WORK/previous.csv" "$WORK/registry.csv"
python -m src.quant_alternative_data research-panel build "$WORK/registry.csv" "$WORK/audit.csv" "$WORK/pool.json" "$WORK/run" --root "$ROOT" --finance "$WORK/finance.csv"
python -m src.quant_alternative_data research-panel lookup "$WORK/run/panel.duckdb" 002249 2024
```

Use registry fields code, year, url, sha256 and relative path. The pool is a JSON array with code (string), year and announcement_id. Keep only single-version candidates and apply study exclusions before generating the pool. Review nonzero Java exits and resolve missing or mismatched files before financial extraction. The optional Java mode adds expected_sha256 and bytes. Keep the default CSV for older consumers.

The metadata diff compares announcement IDs, code, year, hash and URL. Review changed or removed records and new IDs for existing code-years manually. From 1,000 to 1,300 there were 300 additions and no other flags. Replaying the same registry yielded no differences. It never schedules work or updates a checkpoint.

The output includes panel.duckdb, filings.parquet (filings only), summary.json and priority.json. Omit both optional arguments for inventory only. For development use the existing financial parser experiment’s CSV with one row per [development filing](../artifacts/studies/filings.csv) and fields id, code, year, result, unit, version, versions, page, revenue, previous_revenue, profit, adjusted. Only parsed, single candidate versions in yuan qualify. Page numbers are one-based. The CSV is a separate input and the command does not run a model.

## What the pilot tested

All 100 development originals passed text checks, yielding 80 consecutive wording changes and 82 eligible financial profiles. Inspect wording, changes, metrics and evidence locally. The lookup returns amounts, URL, page and hash for a unique eligible record or insufficient_evidence. Four amounts matched [002249, FY2024, page 12](https://static.cninfo.com.cn/finalpage/2025-04-26/1223322208.PDF#page=12) in a spot check. Other pages need review.

For 38 eligible rows, next year's comparative revenue equalled current revenue and both growth rates had positive denominators. Predict next growth using current growth plus the training mean change. Add one linear term at a time for the annual change in mentions per 10,000 Chinese characters. Train only when the outcome fiscal year precedes the test fiscal year. Only FY2024 had a usable split (11 FY2022 training rows, 16 test rows). Mean absolute errors in percentage points were 15.3663 baseline, 18.6171 R&D, 16.3495 inventory and 15.2708 supplier concentration. This is retrospective with possible issuer overlap and multiple comparisons. It cannot establish historical availability or investment value.

The [US index](../artifacts/us1/announcements.csv) has six of 20 rows with stated publication time, receipt time and hash (AMD, INTC and MCHP twice each). Four have only publication time, four only receipt plus hash, six neither. Keep the [other four markets](markets.md) separate by fiscal end, units and spending definition. The [map](industry.html#en) searches nine cases pending independent review by either party or ticker. No relationship is inferred from word counts.

## Follow-up checks on 25 December 2026

Set INDEX to the CNINFO index directory and INITIAL to the initial verified 1,000-row registry. Sort by receipt completion time and code, checking page hashes and identities. The simulation uses the first 9,000 pool entries with the first 2,000 locked. It never writes to the queue.

```sh
python -m src.quant_alternative_data annual-windows "$INDEX" "$INITIAL" "$WORK/pool.json" --limit 320 --locked 2000
python -m src.quant_alternative_data research-panel ask "$WORK/run/panel.duckdb" '002249 2021至2025年营收是多少？'
python -m src.quant_alternative_data research-panel exclude-self "$WORK/run/panel.duckdb"
python -m src.quant_alternative_data announcements --as-of 2026-12-25T00:00:00Z --delays
```

Of 320 receipts, 313 had a single FY2025 candidate, five needed review and two had no match. All 309 new keys lacked the preceding four years in the plan. The same receipts yielded 978 additional prior-year candidates. Fill the shortest gaps first, dropping tail entries only when all codes and existing complete windows survive. Replacing 864 entries increased codes from 1,989 to 2,161, retained 1,263 FY2020–24 sets and raised FY2021–25 sets from 24 to 198. This assumes successful retrieval and distinct hashes. Sector bias remains unchecked.

The five review cases involved an update, a revision, a correction, an upload label and two identical titles. Both unmatched queries contained titles ending in 合并报告 (combined report). This does not establish absence or eligibility. All seven remain excluded.

The Chinese query accepts a six-digit code, one to five consecutive explicit fiscal years, and revenue, revenue growth, net profit, adjusted net profit or financials. The example returned five page citations. Gaps stay explicit. Only retrospective development queries are supported. The map filters documents by fiscal or event year while keeping all-year commentary.

Removing the predicted code from each training fold left 10–11 training rows per prediction. Across 16 test rows, mean absolute errors in percentage points were 15.568 baseline, 19.348 R&D, 16.532 inventory and 15.694 supplier concentration. The small supplier improvement disappeared. Both sets still come from development data.

The six US records with both timestamps and hashes had release-to-receipt gaps of 3,356.35 to 5,876.69 hours, median 4,616.52. These retrospective gaps cannot measure live collection latency. Processing completion times remain missing.

## Larger scan and queue transition · 25 December 2026

The active plan uses 450 completed receipts, locks the first 2,000 candidates after the initial 1,000 and replaces 1,189 entries, retaining displaced entries in reserve. If all first 9,000 downloads succeed with distinct hashes, expect 2,226 codes, 1,263 FY2020–24 sets and 263 FY2021–25 sets. The earlier 320-receipt simulation is for comparison.

Export only writes to stdout. The plan requires exact downloader paths and skips multi-code receipts. The operator separately verified exclusion lists, input hashes, downloaded prefix and single-process lock. Collection stopped gracefully at 1,992 files. After replay the 2,000-file checkpoint retained every existing row unchanged. The cap and rate limit remain unchanged. Never overwrite a running queue.

Set SNAPSHOT to the frozen 1,900-row registry and use a fresh WORK directory. Install pdftotext first. Keep PDFs and outputs private.

```sh
python -m src.quant_alternative_data annual-windows "$INDEX" "$INITIAL" "$WORK/pool.json" --limit 450 --locked 2000 --proposal > "$WORK/proposal.json"
python -m src.quant_alternative_data revenue-scan "$SNAPSHOT" "$ROOT" > "$WORK/scan.tmp" && mv "$WORK/scan.tmp" "$WORK/scan.jsonl"
python -m src.quant_alternative_data revenue-query "$WORK/scan.jsonl" --summary --finance "$WORK/finance.csv"
python -m src.quant_alternative_data revenue-query "$WORK/scan.jsonl" '002249 2021至2025年营收如何变化？'
python -m src.quant_alternative_data revenue-query "$WORK/scan.jsonl" '300503 2021至2022年营收是多少？'
```

Scan only the first 20 PDF pages for annual accounting summary tables. Require adjacent year headers, two decimal places, known units, a positive prior amount and a matching growth rate. A percent sign may occur in the header. Missing matches do not imply missing disclosures. Queries support Chinese revenue questions for one code over one to five consecutive fiscal years, retrospectively only.

All 790 first-pass candidates survived. The expanded parser returned 879 candidates across 681 codes, left 1,015 for review and skipped six files sharing code-years. All 83 common parsed yuan profiles matched on both amounts and page. This is parser agreement only. Of 179 adjacent pairs, 178 reconciled. For 300503, [FY2021 page 10](https://static.cninfo.com.cn/finalpage/2022-04-22/1213019939.PDF#page=10) and [FY2022 page 9](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=9) differ by CNY 306,058.75 on FY2021 revenue. The [correction table on page 178](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=178) reconciles both values as a prior-period error correction. Queries retain both citations and suppress the comparison.

[Additional map records](../artifacts/x1/map-unreviewed.json) distinguish buyers and suppliers for NSIG–TSMC, KFMI–SMIC and SmartSens–Samsung Electronics. These include a domestic relationship and remain outside scoring pending independent review.
