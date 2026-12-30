# Check coverage before requesting more reports

[简体中文](market-queue.zh-CN.md) · [Tool comparisons](reuse.md) · [Small SEC batches](sec-batch.md)

Use an absolute task directory outside Git on the archive volume. These offline commands never fetch, schedule or publish. Prepare the ZIP receipts for the first command and a separate private queue for the other two. Omit `--language zh` for English.

```sh
python -B -m src.quant_alternative_data sec-bulk "$TASK" "$TASK/pass"
python -B -m src.quant_alternative_data market-queue "$TASK/queue.csv" --language zh > "$TASK/board.zh-CN.html"
python -B -m src.quant_alternative_data market-queue "$TASK/queue.csv" --next cn-pdf --limit 20
```

## US annual assets

Keep both [SEC archives](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) intact. For each of `submissions.zip` and `companyfacts.zip`, save a corresponding `.meta` file (replace the extension) at receipt. JSON fields are `url` (exact SEC daily-index URL under `bulkdata/` or `xbrl/` respectively), `bytes` (integer), `sha256` (lowercase hex) and `received_at` (ISO 8601 with offset). Keep the source modification time separately. Use a new output directory for each pass. A STOP file there interrupts between issuers. Require a completed run with `summary.json` before reading `coverage.csv`.

Start from CompanyFacts filenames and check internal issuer IDs. Search recent and historical submissions for 10-K periods ending in 2016–2025, filed after the period end. Match accession, end and filing date to a single distinct positive USD instant value for us-gaap Assets. Multiple original filings in a closing year require review. Never substitute a 10-K/A. Summary counts include issuer-level exclusions that have no filing row. Joint filings may share an accession. A match establishes one field in a snapshot. Full text, historical availability and research eligibility each require separate evidence. Requiring ten years can exclude recent listings and failed companies.

[Compare the two counts](sec-joint.md). Nine filing numbers matched a positive asset value for two registrants. The cash study found 148 candidates listed on shared filings without requiring a second asset match.

## Private queue

Prepare UTF-8 CSV with header `lane,item,state` in priority order. Use a unique item per lane (1–80 ASCII letters, digits, dots, underscores or hyphens, starting with a letter or digit). Use `cn-pdf` for annual gaps, `us-asset` for filing rows, `hk-title` for title candidates, `jp-directory` for domestic listed entities and `jp-source` for issuer PDFs. Keep evidence separately. Mark verified rows `checked`, unresolved cases `review`, unprocessed items `pending` and access refusals `blocked`. A blocked item stops selection across its lane. Review access before changing that state.

The board aggregates supplied states and shows the CSV modification time in UTC. Avoid summing different units. `--next` prints only pending IDs (default 20, maximum 200), without reserving them or granting download permission.
