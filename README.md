# Quantitative alternative data

[简体中文](README.zh-CN.md)

[Local archive and offline verification](docs/local-archive.md)

[Import CNINFO and SEC filing indexes](docs/filings.md)

[US and A-share research backlog](docs/todo.md)

[Review of 27 missed filings](docs/exceptions.md)

[Interactive study](https://runchengxie.github.io/quant-alternative-data/)

[Coverage across 100 real filings](docs/pilot.md) · [Nine research directions and data sources](docs/directions.md)

## Synthetic example


Can public disclosures distinguish a prototype from a product that customers actually receive? This first study builds a dated record of R&D milestones for Chinese equity research. It uses **nine fictional disclosures covering four projects at three issuers**. No stock returns or predictive results are reported.

## Reconstruct a morning snapshot

Run from the repository root with Python 3.11+ and its standard library.

```sh
python3 milestones.py examples/disclosures.csv --as-of 2024-07-09
python3 milestones.py examples/disclosures.csv --as-of 2024-07-21
python3 -m unittest
```

Look for the Sensor project. One disclosure arrived late and was subsequently corrected.

| Before the open | Last known stage | Evidence available |
|---|---|---|
| July 8 | Customer validation | The July 3 announcement was first recorded on July 8. |
| July 9 | Batch delivery | The original claim is now visible. |
| July 21 | Pilot production | The July 20 correction is now visible. |

Dates are calendar cutoffs in China. Neither a market calendar nor a trading rule is implied. The CSV output preserves the original event date and the source of its visible revision.

[Study protocol and input schema](docs/rd.md) · [Synthetic disclosures](examples/disclosures.csv)

The next question is whether project progress improves revenue forecasts after controlling for disclosure volume. Hiring, patents, contract awards and social media are candidate evidence sources. Their coverage and historical availability still need testing.
