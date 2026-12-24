# US1 pilot · Two quarters of earnings disclosures

[简体中文](README.zh-CN.md) · [Home](../README.md) · [Backlog](../docs/todo.md)

Did a company's own statements about orders, prices, inventory and guidance change between two quarters, and what followed? This pilot compares Intel's Q1 and Q2 2026 filings. It covers **one of ten planned issuers**, so it tests the process and says nothing about stock selection.

## What the filings show

| Topic | Q1 2026 | Q2 2026 | Source |
|---|---|---|---|
| Orders | Not found | Not found | 8-K exhibit 99.1 and 10-Q |
| Client average selling price, year over year | +16% | +27% | 10-Q |
| Server average selling price, year over year | +27% | +48% | 10-Q |
| Inventory, USD million | 12,426 | 12,492 | 8-K exhibit 99.1 |
| Next-quarter revenue guidance, USD billion | 13.8–14.8 | 15.8–16.8 | 8-K exhibit 99.1 |

The price rows are growth rates. Intel attributes them to a richer product mix as well as pricing, so they do not measure like-for-like price changes. "Not found" for orders means a search for order, backlog and booking terms found no company order disclosure. Management's comments on strong demand were not counted as orders.

Revenue grew 25.4% year over year in Q2. In the following quarter it grew 20.9%. Both are calculated from the two figures in the same release. Intel deconsolidated Altera on September 12, 2025, which affects comparability. These growth rates are seen in hindsight.

## What is missing

- **Q&A.** No licensed transcript was available, so only the filings-only baseline is reported.
- **Publication times.** The exact release times are unknown. The records keep filing dates and leave `published_at` empty. The point-in-time join therefore returns `undated_release` for Intel.
- **Returns.** No price source was approved, so no 5- or 20-day return is reported. The calculation is tested on synthetic prices only.
- **Other issuers.** The other nine are listed as `not_collected`.
- **Second review.** One pass extracted these records. No independent reviewer has checked them.

The files came from [Intel's own investor site](https://www.intc.com/filings-reports/all-sec-filings), which hosts copies of its SEC filings. SEC.gov refused automated requests from this environment, so the copies were not compared with EDGAR.

The ten names are a researcher-defined semiconductor group. The list was fixed on December 24, 2026, before any returns were examined, but after these Intel results were public. Intel was chosen because its filings could be downloaded. Neither choice is free of selection bias.

## Reproduce

Run from the repository root with Python 3.11+ and its standard library.

```sh
python3 -B -m us1.pilot
python3 -B -m us1.pilot --as-of 2026-12-31T00:00:00+00:00
python3 -B -m unittest test_us1
```

The first command is a hindsight view. The second finds nothing usable because publication times are unknown.

To check the records against the source documents, download the five files outside Git and verify their hashes and quotes.

```sh
mkdir -p outputs/us1
python3 -c "import json; print(*[s['url'] for s in json.load(open('us1/pilot.json'))['sources']], sep='\n')" |
  (cd outputs/us1 && xargs -n 1 curl -fsSLO)
python3 -B -m us1.pilot --verify outputs/us1
```

## Rules for the join

1. A source becomes available at the later of `published_at` and `first_seen_at`. Both need a time zone. If either is missing, the source stays out of replay.
2. Entry is the first closing price after the original earnings release becomes available. The signal uses only sources available before that close. A 10-Q or correction released later cannot change it.
3. Next-quarter growth must first become available after entry and before the cutoff.
4. Returns run from the entry close to the close 5 or 20 sessions later. The industry return is the equal-weighted average of the other nine peers.
5. If any price is missing, the result is empty and names the issuer. Peers are never dropped silently. Unfinished windows are also empty.
6. Analyst questions are counted separately and cannot supply company figures. Management answers never enter the filings-only baseline. Transcripts require a recorded license.

Callers must supply a complete trading calendar and prices adjusted for splits and dividends. The code cannot detect a missing session or an unadjusted price. Statements without a number are not recorded yet.

[Records, quotes and source links](pilot.json). All examples in `test_us1.py` under `SyntheticTests` are fictional.
