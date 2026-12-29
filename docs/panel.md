# Reproduce the annual changes study

[简体中文](panel.zh-CN.md) · [Interactive results](changes.html#en) · [Sources](../artifacts/studies/cn-expansion-sources.csv)

Run `python -m src.quant_alternative_data panel-study "$PDF_DIRECTORY"` with the 93 registered PDFs and Poppler pdftotext (tested with 26.12.0). Filenames must end in .pdf. The study verifies every SHA-256, retains the 90 registered originals, and requires 30 complete issuer pairs per year. It excludes corrections even if the earlier disclosure is now marked cancelled. This describes the original texts only. It is not a reconstruction of what investors could read at the time.

The 2023–24 and 2024–25 comparisons count mentions per 10,000 Chinese characters. See [patterns](../src/quant_alternative_data/processing/cn_text.py) and [similarity](../src/quant_alternative_data/processing/annual_change.py). Digit-only changes are lost in the similarity measure. The study is exploratory, not a holdout.

Use [processed_snapshot](annual-review.md) with processing completion for replay. The two-time check below is diagnostic only.

For a separate timing test, pass verified publication and receipt times to [snapshot](../src/quant_alternative_data/evaluation/pit_panel.py). Both must precede the cutoff. Never infer either one from the fiscal year. The [sizing bridge](../src/quant_alternative_data/evaluation/engine_bridge.py) emits sizing_request.v1 for a synthetic long-only example, without order execution. The [test fixture](../tests/test_engine_bridge.py) produced 99 shares and CNY 9.01 remaining using quant-backtest-engine v0.2.0-alpha.1. No real positions were generated.

## Additional markets

- [TWSE daily disclosures](https://openapi.twse.com.tw/v1/opendata/t187ap04_L) use `python -m src.quant_alternative_data tw-daily "$OUTPUT"`. Each pull stores a source digest and a SQLite event index. Identical content after trimming and time normalization is deduplicated. Changed wording creates a new entry. A missed daily snapshot can leave a gap.
- Check a saved archive offline with `python -B -m src.quant_alternative_data tw-audit "$OUTPUT"`. The [audit](../src/quant_alternative_data/collection/tw_audit.py) verifies raw digests, normalized membership, first receipts and additions in a read-only SQLite transaction. It separates Taipei receipt times, issue dates and announcement dates. An unobserved issue date only describes the local archive.
- Append `--history 2026-12-27 "$SAVED_HTML"` for each saved [MOPS](https://mopsov.twse.com.tw/mops/web/ajax_t05st02) response. The comparison keeps listed-company forms from the requested announcement date. It matches code, time and title after decoding character references and removing whitespace. Inspect both match counts and collisions. A visible match does not verify the full body or when it was received. A successful audit can report gaps. An empty or unreadable listed sample cannot establish coverage. No command in this check fetches data or inserts receipts.
- [Hong Kong title search](https://www1.hkexnews.hk/search/titlesearch.xhtml?lang=en) is a manual cross-check. No licensed feed has been connected.
- [Japan EDINET](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf) and [Korea OpenDART](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001) need API keys for the planned queries. The [Korean comparison](kr-cash.md) uses separately archived English batch files. The [Japanese timing check](jp-ledger.md) uses 3,652 saved daily lists and 99 report pairs.
