# Historical coverage and filing intake

[简体中文](universe.zh-CN.md) · [Markets](markets.md) · [Engineering backlog](engineering-todo.md)

Use all eligible securities to measure coverage and a monthly size-ranked subset to test sensitivity. The default study spans January 2016 through December 2025. A ten-year history gives 120 monthly observations per portfolio. The same issuer can appear repeatedly. No returns are reported.

## Two different checks

1. [Coverage](../src/quant_alternative_data/universe/coverage.py) reconstructs a provisional list from the last available exchange session of each month, using a complete session calendar including the following session. Rank observed securities by unadjusted close times free shares, descending, then security identifier ascending. Compare the first 800 with the 800 highest liquidity scores in a separate monthly pool. These are custom screens. Official index membership requires dated constituent records.
2. [Point-in-time selection](../src/quant_alternative_data/universe/selection.py) takes one market and a complete session sequence. Supply one snapshot per month with an independent expected row count, issuer mapping and eligibility as known before the cutoff. Use exchange-local session timestamps. Execution is the next session. Missing months, late records, duplicate eligible issuers and missing eligible ranks prevent selection. A caller must verify the source and calendar completeness. Do not use retrospective coverage rows as historical availability evidence.

The diagnostic counts missing partitions, missing caps and differences against the current instrument master. It does not filter on current listing status. The upper-bound check uses tradable capitalization only to flag missing ranks that might affect the cutoff. It cannot bound absent rows, stale prices or share revisions. Resolve suspensions, identifier changes, delistings and corporate actions before testing returns. Compare signal coverage, costs and capacity across pools under identical trading assumptions.

## Reproduce locally

```sh
python3 -B -m unittest
uv run --no-project --with duckdb==1.4.3 python -B -m src.quant_alternative_data coverage "$CONTRACT" "$NEW_OUTPUT"
uv run --no-project --with edgartools==6.7.0 python -B -m src.quant_alternative_data us-html "$US1_ARCHIVE"
```

Set CONTRACT to a trusted local JSON contract with assets keyed by trade_cal, instruments, daily, daily_basic, adj_factor and universe_by_date. Each entry has a resolved_path. Use SSE open dates, daily partitions at data/trade_date=YYYYMMDD/part.parquet, a security master with listing bounds and a CSV with trade_date, symbol, liq_metric and selected. NEW_OUTPUT must be a fresh task directory outside Git. The diagnostic writes diagnostic.csv, months.csv and summary.json. Keep memberships and licensed inputs private.

## Filing sources checked on 2026-12-24

- US1_ARCHIVE is the directory containing the seven Intel and AMD HTML sources in the [pilot](../artifacts/us1/pilot.json). The optional EdgarTools check verifies file hashes before parsing. All seven yielded tables and inventory mentions. This tests local parsing only. For broader coverage use [SEC indexes](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) and [EdgarTools local data](https://edgartools.readthedocs.io/en/stable/guides/local-storage/). Retain CIK, accession, form, amendments and original exhibits. Keep acceptance, public release and observed times distinct. [SEC explains the timestamp limitation](https://www.sec.gov/about/webmaster-frequently-asked-questions).
- A shares. The community [CNINFO MCP](https://github.com/youhaozhao/cninfo-mcp) version 3.0.0 returned both archived 2023 variants for each of 002808 and 300152 with list_reports, report_type=annual and include_variants=true. Compare identifiers with the [source registry](../artifacts/studies/cn-expansion-sources.csv). For broader collection preserve original PDFs, query dates, hashes and corrections. Search results alone cannot establish completeness. Check [CNINFO](https://www.cninfo.com.cn/) for primary filings and data terms. No MCP server is enabled by this repository.

## Missing FY2025 originals

Audit a `cn-intake-plan` plan, saved CNINFO index and downloaded registry offline. Keep announcement details in private task storage.

```sh
python -B -m src.quant_alternative_data fy25-gaps "$PLAN" "$INDEX" "$REGISTRY" --partial
```

Compare the initial and expanded samples in the [coverage chart](coverage.html?span=10#en). The [archive counts](research-panel.md) measure PDF coverage independently of the structured FY2016–25 study.

For other archives append `--supplement "$CSV"` once per trusted private manifest with columns `code,year,url,sha256,path`. Verify issuer and fiscal year before use. Supply absolute paths named by announcement ID. The audit checks paths and hashes without rewriting the base snapshot. Three follow-up batches contain 1,456 files. X1 holds KFMI (1225108970), and the recovery of Infogem (1225103586) brings the archive to 11,458 distinct files. The [27 December review](filing-review.md) now flags two more versions. Of 3,638 absent originals from the old plan, 3,637 still pass the title screen. Recheck the plan before any restart. Collection remains paused.

Use partial mode to mark unfinished requests pending. Omit it for the final audit. Of 5,483 planned queries, 5,459 cover FY2025 and 24 cover prior years only. Verify request scope, page hashes, issuer, security and announcement IDs. Keep a unique identifiable original for the same issuer and retain later corrections in order. Review cancellations, multiple originals, different archived versions and ID conflicts. No match means no recognized title. Preserve .pdf or .PDF in the source URL and use .PDF on disk.

The 2026-12-25 preview used an 8,700-file registry. Of 3,893 checked queries, 26 already had originals, 3,812 lacked originals (including 54 lowercase extensions), 29 had unclear titles, 11 had multiple originals, one had marked versions only and 14 had no match. Indexing continues. Recompute against the final registry before fetching anything.

This follow-up allows at most 5,483 additional documents after the initial task successfully collects 10,000 and completes all queries. An isolated job calls `fy25_batch.collect` with a 2.2-second pause before each request. Any error stops the job. Preserve verified receipts without automatic retries. Research only. Public and tradable timestamps require separate evidence.
