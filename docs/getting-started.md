# Run your first example

[简体中文](getting-started.zh-CN.md) · [Home](../README.md) · [Java audit](java-audit.md)

Use Python 3.11 or later from the checkout root. The examples below use the standard library and require no accounts or filing downloads.

## How does a correction change the answer?

The [fictional sample](../artifacts/examples/disclosures.csv) contains nine disclosures for four projects at three companies. Compare the Sensor project across two dates.

```sh
python3 -B -m src.quant_alternative_data milestones artifacts/examples/disclosures.csv --as-of 2024-07-09
python3 -B -m src.quant_alternative_data milestones artifacts/examples/disclosures.csv --as-of 2024-07-21
```

| Start of day in China | Visible stage | Reason |
|---|---|---|
| July 8 | Customer validation | The July 3 announcement arrived on July 8 and was still unavailable at the cutoff. |
| July 9 | Batch delivery | The original announcement is visible. |
| July 21 | Pilot production | The July 20 correction is visible. |

The output preserves the event date and the version known at the cutoff. This example uses calendar days and makes no assumption about market hours. See the [schema and timing rules](rd.md).

## Run another study

```sh
python3 -B -m src.quant_alternative_data --help
python3 -B -m src.quant_alternative_data cn1
python3 -B -m src.quant_alternative_data commercial
python3 -B -m src.quant_alternative_data holdout draw
python3 -B -m src.quant_alternative_data us1 --ticker AMD
python3 -B -m src.quant_alternative_data x1 artifacts/x1/public.json --as-of 2026-12-25T09:00:00+08:00
```

| Study | Question | Guide |
|---|---|---|
| CN1 | What evidence connects R&D to delivery or acceptance? | [Inovance](pilot.md) · [Blind review](cn1.md) |
| US1 | What followed US earnings disclosures? | [Intel and AMD](us1.md) |
| X1 | How might overseas events affect A-share companies? | [Cross-market supply links](x1.md) |
| M1, M2 | How much can market prices alone predict? | [Overseas stocks and copper futures](market-baselines.md) |

These codes identify studies. The [repository guide](layout.md) covers file locations, command migration and the financial report interface.

## Data and tests

Before working with real data, read the [local archive guide](local-archive.md) and [filing index guide](filings.md). Announcement dates differ from fiscal years. A search ending in December 2025 misses FY2025 filings published in 2026. Collection commands use the network. Market tests need IANA time zone data. The full coverage test uses DuckDB 1.4.3. Use a temporary directory outside Git checkouts.

```sh
python3 -B -m unittest
uv run --no-project --with duckdb==1.4.3 python -B -m unittest
node --test tests/*.test.mjs
```

[Trading calendars and universes](universe.md) · [Six markets](markets.md) · [Yearly comparisons](panel.md) · [Research topics](directions.md)
