# Import archived filing indexes

[简体中文](filings.zh-CN.md)

From the repository root, set RAW to the input directory and OUT to a new task directory outside Git. Supply only archived query pages. The example assumes six-digit CNINFO filenames and one SEC issuer per folder.

```sh
python -m src.quant_alternative_data filings "$OUT/index.sqlite" "$RAW"/cn/[0-9][0-9][0-9][0-9][0-9][0-9].json
python -m src.quant_alternative_data filings "$OUT/index.sqlite" --cik 2488 "$RAW"/sec/2488/*.json
```

CNINFO accepts announcements or our query/items wrapper. SEC accepts submissions JSON (recent and historical) for 10-K, 10-Q, 8-K and their /A amendments. Verify historical file ownership against the issuer's file list before import. Such files may lack an embedded CIK.

Each page commits separately. Correct a conflicting input and rerun the command. The same bytes for the same source are skipped. Join receipts to filings on source and id and to pages on source and digest for security identifiers and SHA-256 provenance. Preserve the raw files. Rebuild into a fresh database after parser changes.

This does not download documents or check pagination completeness. Title hints do not establish amendment chains. Neither source timestamps nor SEC acceptance alone establish tradability.

## Collect a bounded sample

Use `python -m src.quant_alternative_data cn-queue DIAGNOSTIC STOCKS OUTPUT` with a saved CNINFO stockList. The optional `--pilot DIRECTORY` checks completed 2016–2025 pages before excluding their exact code/orgId pairs. Review coverage.csv before passing issuers.txt to cn_collect. The directory is a lookup aid, not historical ownership evidence. Use [classify_pages](annual-review.md) on saved pages to check names and versions. With only parsed rows use `cn_versions.classify` without short-name matching. For one reviewed row, `cn_pdf.fetch(row, absolute_path)` saves or verifies a PDF and receipt. Space requests apart, stop on refusal and retain the originals.

For market data, [US universe](../src/quant_alternative_data/universe/us_universe.py) takes a separate sessions CSV and point-in-time JSONL snapshots. Run `python -m src.quant_alternative_data us-universe --help` for formats. SEC filings alone cannot supply this panel. [Factor probe](../src/quant_alternative_data/evaluation/factor_probe.py) checks one high-minus-low period using complete signals dated before cutoff and supplied total returns. It charges both baskets and splits ties. It cannot establish execution feasibility.

Use an empty task directory OUT outside Git. ISSUERS is a UTF-8 file with one verified stock code and CNINFO orgId per line, separated by a space, no header. DIAGNOSTIC is the [monthly coverage CSV](universe.md). Only run the last command with an authorized contact name and email supplied privately in SEC_IDENTITY.

```sh
python -m src.quant_alternative_data cn-collect --issuers "$ISSUERS" --start 2016-01-01 --end 2025-12-31 --output "$OUT/cn"
python -m src.quant_alternative_data filings "$OUT/cn.sqlite" "$OUT"/cn/*/page-*.json
python -m src.quant_alternative_data match-cn "$OUT/cn.sqlite" "$DIAGNOSTIC" "$OUT/matches.csv"
python -m src.quant_alternative_data sec-collect --cik 2488 --from-year 2016 --to-year 2025 --archive "$OUT/sec"
```

Use one writer. Stop on access restrictions. Resume the same request with the same paths, or choose a fresh directory to refresh. Only import completed runs. SEC keeps entire overlapping index files, including out-of-range dates. Filter filing dates before analysis. No documents or prices are downloaded.

The match counts Chinese annual report titles, including revisions and cancellations, once per code and announcement ID. It compares the code with the first month end strictly after the source day in China. This can use later market data. It measures coverage only. Check for renamed or reused codes, confirm versions and independently date signal availability before using the separate factor probe. Never turn a missing disclosure into a zero.
