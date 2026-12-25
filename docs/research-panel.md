# Annual report coverage and evidence

[简体中文](research-panel.zh-CN.md) · [Coverage chart](coverage.html#en) · [Backlog](todo.md)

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

The [US index](../artifacts/us1/announcements.csv) has six of 20 rows with stated publication time, receipt time and hash (AMD, INTC and MCHP twice each). Four have only publication time, four only receipt plus hash, six neither. Next check receipt delays. Keep the [other four markets](markets.md) separate by fiscal end, units and spending definition. The [map](industry.html#en) searches six reviewed relationships by either party or ticker. No relationship is inferred from word counts.
