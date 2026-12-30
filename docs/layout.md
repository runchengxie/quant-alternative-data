# Where to put code and data

[简体中文](layout.zh-CN.md) · [Run an example](getting-started.md) · [Home](../README.md) · [Java audit](java-audit.md)

The [front page](index.html#en) uses a newspaper layout. On the [issue cover](issue.html?year=2020#en), each line counts one issuer. Orange counts those with a cash measure and next-year earnings from SEC originals. Line order carries no issuer identity. Only the lead story follows the selected year. The three companion pieces retain their own dates. [Research articles](vintages.html?year=2020#en) place sample and method notes beside the text or immediately below on narrow screens. All three share navigation, appearance and bilingual catalogs. Run `node tests/edition.test.mjs` for data and link checks.

Run `python3 -m src.quant_alternative_data --help` from the checkout root. For a specific command, use e.g. `python3 -m src.quant_alternative_data x1 --help`.

## Site navigation

[Home](index.html#en) links to the research and industry views. The [R&D tracker](projects.html#en) retains the original 100-report development sample. Press `/` or `Ctrl/⌘ + K` to look up an English or Chinese name or a ticker. Network links retain the sector, selected name and fiscal year. Use the arrow keys to rotate the preview. The full network lists every node in a menu. Search covers indexed topics and names only. It does not scan report text.

The [inventory cover](index.html?story=inventory#en) opens the [inventory study](inventory.html?company=advantest&year=2023#en). Switch company and metric, inspect an excluded year and compare the same cases on two bases. Check [the source rows and generated module](inventory.md) and run `node tests/inventory.test.mjs`. Follow the [breakdown](inventory-mix.html#en) and check each screen with `node tests/inventory-mix.test.mjs`. The [previous edition](index.html?story=growth#en) also opens from links with a market parameter.

Choose a market and a fiscal year on the [R&D cover](index.html?story=growth#en) with a click, the arrow keys, Home or End. The chart opens the corresponding [sales comparison](growth.html?market=US&year=2022#en). Select a calculation to compare the two samples. The [company accounts](spending.html?company=capcom&year=2022#en) show [both attribution orders](annual-accounts.md). Check the [missing pre-listing year](spending.html?company=netease&year=2019#en) and [historical comparison](spending.html?company=netease&year=2019&view=history#en). The [US dates feature](issue.html?year=2020#en) and [exit review](exits.html#en) are under data checks. The [US dates comparison](vintages.html?year=2020#en) uses 185 of the 186 SEC issuers. The snapshot can contain later revisions. A dash means unavailable. On the [library page](index.html?view=library#en) the directory comes first. Search accepts project names such as [linear actuator](projects.html?project=actuator#en).

On the [coverage page](coverage.html?span=5#en), choose [ten years](coverage.html?span=10#en) and compare the [27 December counts](coverage.html?asof=2026-12-27&span=10#en). Inspect the [revenue scan](coverage.html?span=revenue#en) or open the [300503 correction](coverage.html?code=300503#en). Search [000926](coverage.html?code=000926#en) to compare the quarterly cash flows in the two reports. [Reproduce](research-panel.md) the [historical totals](coverage-history.js) and [first scan](coverage-data.js) without publishing any input records.

On the [R&D screen](rd-screen.html?rule=extended&year=2024#en), switch from both formats to the original rule. Shanghai should drop from 24 to two reports, with Shenzhen unchanged at 970. Choose FY2016. Shanghai has no denominator. Shenzhen has a measured zero. [How the counts were checked](rd-screen.md).

On the [Japanese filing clock](jp-ledger.html?year=2023&clock=close#en), move from June 2023 to June 2025. A weekend separates the 15:00 and 15:30 closes. The [ledger](jp-ledger.md) counts entries, distinct reports and archived files separately.

[Revenue across reports](reading.html?compare=000789&pages=annual#en) opens at the comparison. Pick a reading rule and change the date filter separately. The [methods](revenue-periods.md) explain the 64 pairs still missing and why their possible range uses 949 as the denominator.

Open [Wannianqing on 12 February](reading.html?compare=000789&at=2026-02-12#en). Only the original amounts should be visible. Switch to 27 March, move the gross margin threshold and check the [paired sample and reading rules](revenue-pairs.md). [Include page breaks](reading.html?compare=000789&pages=joined#en), toggle the original date rule and check the [second reading](revenue-continuations.md). Run `node tests/comparatives.test.mjs` and `node tests/revenue-sensitivity.test.mjs`.

In the [US cash study](cash-forecast.html?market=US&sample=additional&joint=dated&test=extra&year=2024#en), check 11 additional training records and no extra scores. Select 2019 and check eight and two. Switch to the pilot, then back. Test the [old link](cash-forecast.html?market=US&sample=additional&exclude=0#en) and [the method link](sec-joint.md). Run `node tests/sec-joint.test.mjs`.

Open the [Japanese review list](jp-reviews.html?year=2023#en). Check the 201 places among 272 reports and the distribution of possible draws. Change the last training year and compare [the five rules](jp-reviews.md).

For the home page, paired earnings, the cash forecast, Korean earnings, both R&D selection pages and both Japanese studies, keep the catalog and related modules on the same release. After edits run `node tests/page-assets.test.mjs --write` from the root and review the HTML diff. Run `node tests/page-assets.test.mjs` without the flag for a read-only check. Each import map precedes the first module. Version page scripts and their stylesheets separately. The home page also reads the Korean forecast modules. A browser can still use an old HTML page until it reloads. Check that a fresh page with old unversioned modules in cache shows the directory, method links and related pages.

On the [loss-rate cover](index.html?lossYear=2024#en) open the [US comparison](profit-spreads.html?market=US&year=2024#en). Check 65 of 85, change the starting sample and reload. Jump to China A FY2024. The raw mean should be −1.51. Check both [sets of denominators](profit-spreads.md) with `node tests/profit-spreads.test.mjs`.

Check the [US cutoff table](profit-pairs.html?market=US&year=2022#en) for 234 and 240 known pairs. Switch to all years, check 257 of 358 missing results with a notice and open [the filing rules](us-pair-gaps.md). Switch markets and use the US shortcut to bring focus back to that heading.

The [previous cover](index.html?pairYear=2024#en) opens [earnings pairs](profit-pairs.html#en) for each market. Select the US, change the assumed win rate and reload. Check the annual and six-year denominators with `node tests/profit-pairs.test.mjs`. See [matching and bounds](profit-pairs.md).

The [headings cover](index.html?listYear=2024&listRule=original#en) illustrates [how headings affect the list](rd-selection.html#en). Check the exchange counts, switches, [earlier earnings cover](index.html?story=ranks#en), language and year controls. Use `node tests/rd-selection.test.mjs` for the [fixed sales forecasts](rd-selection.md).

The [earnings cover](index.html?rankMarket=CN&rankYear=2024#en) links to the [earnings selection test](profit-ranks.html#en). Check yearly and mean links, ties and the missing-outcome scenario with `node --test --test-isolation=none tests/profit-ranks.test.mjs`. The [gross profit cover](index.html?story=gross#en) keeps its test and sample controls. See the [replay](profit-ranks.md).

Use the keyboard to [change the annual rule](kr-cash.html?view=labels&year=2022#en). Press Space on the last choice. Focus stays there and the six-year count becomes 8,610. Return to the middle choice and confirm 1,609 eligible firms and zero scores in 2022. Missing errors show a dash. Run `node tests/kr-annual.test.mjs` for the [annual label comparison](kr-annual.md).

Open [Korean earnings](kr-cash.html#en), play the years and switch between name and code matching. See [the archive check](kr-cash.md). Run `node tests/kr-cash.test.mjs` for the aggregate fingerprint, matched totals and missing-outcome limits.

For the [gross profit study](gross-profit.html#en), switch the target and sample separately. The [reproduction guide](gross-profit.md) explains the fixed development and evaluation groups. Use `node tests/gross-profit.test.mjs` to check the aggregate fingerprints.

Play the fiscal years at [Xiong’an New Power](business-mix.html#en), switch publication dates and check [gross profit to assets](business-mix.html?at=2025-04-29&year=2024&basis=assets#en). The original filing should show two years only. Compare the [three source documents](business-mix.md) and run `node tests/business-mix.test.mjs`.

The edition uses [verified summaries](rd-results.mjs), [original annual reports](rd-annual.mjs), [retrospective comparisons](rd-cases.mjs) and [forecast summaries](decade-data.js). [Reproduce the R&D checks](rd-markets.md) and run `node --test tests/rd-markets.test.mjs tests/rd-annual.test.mjs`. Check the wording in [edition.mjs](edition.mjs), coverage and masthead date when changing the feature. The actuator drawing illustrates the category without reproducing a company design. Pages provide system, light and dark modes. They [request that Dark Reader skip recolouring](https://github.com/darkreader/darkreader/blob/main/CONTRIBUTING.md#disabling-dark-reader-on-your-site) because a second pass can obscure chart labels.

From the [US comparison for 2024](growth.html?market=US&year=2024#en), open [sales history](sales.html?market=US&year=2024#en). Changing the calculation keeps the year and market. Select an earlier year to see why there is no forecast yet. [Reproduce the results](sales-control.md) and run `node --test tests/rd-sales.test.mjs`.

Switch between the sample and the archive in [management discussions](discussion.html?code=601998#en). Search by stock code to check the start and end of each discussion in both filings. [Recalculate the aggregates](discussion.md) and run `node --test tests/discussion.test.mjs`.

Open [Reading a filing](reading.html#en) or search for [Dongfang Electric](reading.html?code=600875#en). Verify each [reported line](reading-model.mjs) against the linked page and reproduce the [counts](statement-counts.mjs) via the [second comparison](statement-recovery.md). The [paired filings](reading.html?compare=002567#en) use [public comparative rows](comparatives.mjs). Check both filing dates and the selected reporting period. Open [Tagen Group](reading.html?code=000090#en), compare pages 91 and 177, switch between checks and change the language. The five rows still cover 70 filings each. Open items fall from 109 to 34.

Search for [Dalian Dafu](exits.html?notice=600747#en) by either 600747 or 400078. The [notice directory](exit-notices.mjs) comes from reviewed public documents alone. Generate it with [the offline commands](exit-evidence.md). Keep the date chart independent from the notice filters.

Maintain the page directory in [library.mjs](library.mjs). Add both translations, check links and run `node --test tests/*.test.mjs`. Private reports remain standalone without site search.

Start at [Lenovo in 2023](cash.html?company=lenovo&year=2023#en). Switch to [Tagen’s annual change](cash.html?company=tagen&year=2024&view=change#en), expand the table and compare the precision to the [source rows](../artifacts/studies/cash-accounts.csv). Follow the [reproduction steps](cash-accounts.md) whenever the transcription changes.

On [the cash forecast page](cash-forecast.html?market=US&year=2022&test=extra&exclude=1#en), switch years, comparisons and filing exclusions. Check the shared URL restores all three. Only [aggregated operating errors and counts](cash-results.mjs) go to Pages. The [offline checks](cash-forecast.md) require private inputs.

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

## Migrate old commands

Run the right-hand command from the repository root and append the same arguments. Use `python3 -m src.quant_alternative_data --help` for the full list.

| Removed launcher | Replacement |
|---|---|
| `python3 audit_filings.py` | `python3 -m src.quant_alternative_data audit-filings` |
| `python3 review_headers.py` | `python3 -m src.quant_alternative_data review-headers` |
| `python3 cn1.py` | `python3 -m src.quant_alternative_data cn1` |
| `python3 commercial.py` | `python3 -m src.quant_alternative_data commercial` |
| `python3 milestones.py` | `python3 -m src.quant_alternative_data milestones` |
| `python3 -m cn1_holdout.holdout` | `python3 -m src.quant_alternative_data holdout` |
| `python3 -m us1.pilot` | `python3 -m src.quant_alternative_data us1` |
| `python3 x1/compare.py` | `python3 -m src.quant_alternative_data x1` |
| `python3 -m market_baselines` | `python3 -m src.quant_alternative_data baselines` |
| `python3 -m market_baselines.synthetic` | `python3 -m src.quant_alternative_data synthetic` |

Update imports from the removed launchers too. Under `src.quant_alternative_data`, use `research.cn_rd` for R&D, holdout and evidence tools, `research.us_earnings` for US earnings and `research.cross_market` for cross-market comparisons. Import market baselines from `src.quant_alternative_data.market_baselines`. Use the artifacts paths below for examples.

## Inputs

[artifacts](../artifacts/) holds small versioned inputs. The examples folder contains the fictional disclosures. The cn1 folder holds development leads, us1 holds releases and exhibits, and x1 separates public cases from synthetic records. The studies folder holds the expansion plan and source list. Keep PDFs, review forms and generated results in the [external archive](local-archive.md).

The [protocol](../artifacts/cn1_holdout/protocol.json) uses original paths as stable identifiers. The draw checks the frozen script snapshots, [registry](../artifacts/studies/filings.csv), [missed reports](../artifacts/studies/exceptions.csv) and issuer list. Only the two package imports may differ in the live scripts. Keep the blind sample out of development.

## Financial report evidence

For a local report reader, use [cn_pdf.locate and verify](../src/quant_alternative_data/collection/cn_pdf.py) on an existing CNINFO archive. Given a parsed announcement and an absolute archive root, `number, url, folder = locate(record, root)` and `receipt = verify(number, url, folder)` check the saved file offline. Join on announcement ID and SHA-256. Preserve issuer, fiscal year and revision separately. The receipt's retrieved_at records acquisition only. Keep publication and processing times separate. A later download cannot establish historical availability.

A reader returning an amount should retain page, currency, original unit, metric and comparison period. Flag restatements separately. This is an integration boundary for a future reader. No agent is invoked by the commands above.

## Industry galaxy

The [network](galaxy.html#en) and [annual table](network-ledger.mjs) share [the industry directory](library.mjs). The [semiconductor sources](galaxy-model.mjs), [other sectors](sector-reports.mjs), [earlier and later reports](sector-history.mjs) and [background pages](network-notes.mjs) keep the PDF URL, file hash, observation time and page together. Use the [Java cross-check](java-audit.md) before adding records. A fiscal year alone cannot date a disclosure.

Play skips gaps. Dragging, the arrow keys and [direct links](galaxy.html?sector=medicine&company=688202&year=2021#en) preserve empty years. The company menu remains available when a label cannot fit. Three.js computes rotation, SVG draws the map and the star field is optional. Run `node tests/galaxy.test.mjs` for the table, timing, play controls, labels and direction. From the repository root, rebuild the math module in a temporary folder as follows. Retain the [MIT license](vendor/three-LICENSE.txt).

```sh
out="$PWD/docs/vendor"
build=$(mktemp -d)
(
  cd "$build" || exit 1
  npm install --ignore-scripts --no-audit --no-fund three@0.188.0
  cp node_modules/three/LICENSE "$out/three-LICENSE.txt"
  printf '%s\n' 'export { Vector3 } from "three/src/math/Vector3.js";' 'export { Euler } from "three/src/math/Euler.js";' > math.js
  npm exec --yes --package=esbuild@0.28.2 -- esbuild math.js --bundle --minify --format=esm --outfile="$out/three-math.js"
)
```
