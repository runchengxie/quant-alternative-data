# Where to put code and data

[简体中文](layout.zh-CN.md) · [Run an example](getting-started.md) · [Home](../README.md) · [Java audit](java-audit.md)

Run `python3 -m src.quant_alternative_data --help` from the checkout root. For a specific command, use e.g. `python3 -m src.quant_alternative_data x1 --help`.

## Code

Add Python implementations under [src/quant_alternative_data](../src/quant_alternative_data/) and tests under [tests](../tests/).
The [Java checker](java-audit.md) is an independent Maven module in [src/java](../src/java/).

| Package | Responsibility |
|---|---|
| [collection](../src/quant_alternative_data/collection/) | Archive validation, CNINFO and SEC requests, Taiwan daily files |
| [processing](../src/quant_alternative_data/processing/) | Parse indexes, identify report versions and compare text |
| [universe](../src/quant_alternative_data/universe/) | Select securities, sample issuers and check monthly coverage |
| [research](../src/quant_alternative_data/research/) | CN1 in cn_rd, US1 in us_earnings and X1 in cross_market |
| [market_baselines](../src/quant_alternative_data/market_baselines/) | M1 and M2 market comparisons |
| [evaluation](../src/quant_alternative_data/evaluation/) | Time filters, factor checks and backtest inputs |

The checkout still accepts earlier commands such as `python3 cn1.py` and `python3 -m market_baselines`. Root launchers and `_compat` forward to the same implementations. Update direct file readers to the paths below. The milestones and X1 commands also recognize their original bundled example arguments from the checkout root when those files are absent.

## Inputs

[artifacts](../artifacts/) holds small versioned inputs. The examples folder contains the fictional disclosures. The cn1 folder holds development leads, us1 holds releases and exhibits, and x1 separates public cases from synthetic records. The studies folder holds the expansion plan and source list. Keep PDFs, review forms and generated results in the [external archive](local-archive.md).

The [blind review protocol](../cn1_holdout/protocol.json) pins paths and hashes. Keep the two audit scripts at the root, the [development registry](../studies/filings.csv) and [missed reports](../studies/exceptions.csv) in studies, and the [issuer list](../cn1_holdout/universe.csv) with the protocol. The draw command verifies them before selection. Leave the independent sample out of parser development.

## Financial report evidence

For a local report reader, use [cn_pdf.locate and verify](../src/quant_alternative_data/collection/cn_pdf.py) on an existing CNINFO archive. Given a parsed announcement and an absolute archive root, `number, url, folder = locate(record, root)` and `receipt = verify(number, url, folder)` check the saved file offline. Join on announcement ID and SHA-256. Preserve issuer, fiscal year and revision separately. The receipt's retrieved_at records acquisition only. Keep publication and processing times separate. A later download cannot establish historical availability.

A reader returning an amount should retain page, currency, original unit, metric and comparison period. Flag restatements separately. This is an integration boundary for a future reader. No agent is invoked by the commands above.
