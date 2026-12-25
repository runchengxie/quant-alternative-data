# US1 pilot · Two quarters of earnings disclosures

[Six-market coverage and expansion](markets.md) · [IR CSV](../artifacts/us1/announcements.csv)

Time gaps here concern filing exhibits. The separate press release timestamps cannot date those exhibits.

[简体中文](us1.zh-CN.md) · [Home](../README.md) · [Backlog](todo.md)

This pilot compares Q1 and Q2 2026 disclosures from Intel and AMD. Coverage is two of ten issuers and cannot support a stock selection claim.

## Intel

| Topic | Q1 2026 | Q2 2026 | Source |
|---|---|---|---|
| Orders | Not found | Not found | 8-K exhibit 99.1 and 10-Q |
| Client average selling price, year over year | +16% | +27% | 10-Q |
| Server average selling price, year over year | +27% | +48% | 10-Q |
| Inventory, USD million | 12,426 | 12,492 | 8-K exhibit 99.1 |
| Next-quarter revenue guidance, USD billion | 13.8–14.8 | 15.8–16.8 | 8-K exhibit 99.1 |

The price rows are growth rates. Intel attributes them to a richer product mix as well as pricing, so they do not measure like-for-like price changes. "Not found" for orders means a search for order, backlog and booking terms found no company order disclosure. Management's comments on strong demand were not counted as orders.

Revenue grew 25.4% year over year in Q2. In the following quarter it grew 20.9%. Both are calculated from the two figures in the same release. Intel deconsolidated Altera on September 12, 2025, which affects comparability. These growth rates are seen in hindsight.

## AMD

The [Q1 release](https://ir.amd.com/financial-information/sec-filings/content/0000002488-26-000072/q12026991.htm) and [Q2 release](https://ir.amd.com/financial-information/sec-filings/content/0000002488-26-000121/q22026991.htm) show inventories rising from $8,045 million to $8,468 million. The midpoint of next-quarter revenue guidance moved from $11.2 billion to $13 billion. Both estimates had a ±$300 million range. They refer to different quarters. The pilot stores the midpoints separately from Intel's range metric.

Only revenue, inventories and guidance are coded for AMD. Empty price or order fields indicate no extraction. The next-quarter outcome is still missing. The sample was selected after publication. Exact release times remain unverified, so these records cannot enter a historical replay.

## What is missing

- **Q&A.** No licensed transcript was available, so only the filings-only baseline is reported.
- **Publication times.** The exact release times are unknown. The records keep filing dates and leave `published_at` empty. The point-in-time join therefore returns `undated_release` for Intel.
- **Returns.** No price source was approved, so no 5- or 20-day return is reported. The calculation is tested on synthetic prices only.
- **Other issuers.** The other eight are listed as `not_collected`.
- **Second review.** One pass extracted these records. No independent reviewer has checked them.

The Intel files came from [Intel's own investor site](https://www.intc.com/filings-reports/all-sec-filings), which hosts copies of its SEC filings. SEC.gov refused automated requests from this environment, so the copies were not compared with EDGAR.

The ten names are a researcher-defined semiconductor group. The list was fixed on December 24, 2026, before any returns were examined, but after these Intel results were public. Intel was chosen because its filings could be downloaded. Neither choice is free of selection bias.

## Reproduce

Run from the repository root with Python 3.11+ and its standard library.

```sh
python3 -B -m src.quant_alternative_data us1
python3 -B -m src.quant_alternative_data us1 --ticker AMD
python3 -B -m src.quant_alternative_data us1 --as-of 2026-12-31T00:00:00+00:00
python3 -B -m unittest tests.test_us1
```

The first two commands show hindsight views. The third finds nothing usable because publication times are unknown.

To check the records against the source documents, download the seven files outside Git and verify their hashes and quotes.

[Configure archive paths](local-archive.md)

```sh
root=$(python3 -B -m src.quant_alternative_data archive path) || exit 1
mkdir -p "$root/tasks" || exit 1
run=$(mktemp -d "$root/tasks/us1-XXXXXXXX") || exit 1
python3 -c "import json; print(*[s['url'] for s in json.load(open('artifacts/us1/pilot.json'))['sources']], sep='\n')" |
  (cd "$run" && xargs -n 1 curl -fsSLO)
python3 -B -m src.quant_alternative_data us1 --verify "$run"
```

## Rules for the join

1. A source becomes available at the later of `published_at` and `first_seen_at`. Both need a time zone. If either is missing, the source stays out of replay.
2. Entry is the first closing price after the original earnings release becomes available. The signal uses only sources available before that close. A 10-Q or correction released later cannot change it.
3. Next-quarter growth must first become available after entry and before the cutoff.
4. Returns run from the entry close to the close 5 or 20 sessions later. The industry return is the equal-weighted average of the other nine peers.
5. If any price is missing, the result is empty and names the issuer. Peers are never dropped silently. Unfinished windows are also empty.
6. Analyst questions are counted separately and cannot supply company figures. Management answers never enter the filings-only baseline. Transcripts require a recorded license.

Callers must supply a complete trading calendar and prices adjusted for splits and dividends. The code cannot detect a missing session or an unadjusted price. Statements without a number are not recorded yet.

[Records, quotes and source links](../artifacts/us1/pilot.json). All examples in `tests/test_us1.py` under `SyntheticTests` are fictional.
