# Import archived filing indexes

[简体中文](filings.zh-CN.md)

From the repository root, set RAW to the input directory and OUT to a new task directory outside Git. Supply only archived query pages. The example assumes six-digit CNINFO filenames and one SEC issuer per folder.

```sh
python -m src.quant_alternative_data.filings "$OUT/index.sqlite" "$RAW"/cn/[0-9][0-9][0-9][0-9][0-9][0-9].json
python -m src.quant_alternative_data.filings "$OUT/index.sqlite" --cik 2488 "$RAW"/sec/2488/*.json
```

CNINFO accepts announcements or our query/items wrapper. SEC accepts submissions JSON (recent and historical) for 10-K, 10-Q, 8-K and their /A amendments. Verify historical file ownership against the issuer's file list before import. Such files may lack an embedded CIK.

Each page commits separately. Correct a conflicting input and rerun the command. The same bytes for the same source are skipped. Join receipts to filings on source and id and to pages on source and digest for security identifiers and SHA-256 provenance. Preserve the raw files. Rebuild into a fresh database after parser changes.

This does not download documents or check pagination completeness. Title hints do not establish amendment chains. Neither source timestamps nor SEC acceptance alone establish tradability.
