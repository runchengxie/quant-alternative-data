# Research reuse log

[简体中文](reuse.zh-CN.md) · [Ten-year study](decade.md)

Check local owners and upstream options at intake, new research stages, significant method changes and benchmark refreshes. Record evidence and alternatives before switching tools. No scheduled network job is needed. Verify data and model rights separately.

## 26 December 2026

GitHub repository metadata showed all four projects unarchived. Last push dates below are UTC activity signals only.

| Project | License · last push | Decision and next check |
|---|---|---|
| [statsmodels](https://github.com/statsmodels/statsmodels) | BSD-3-Clause · Dec 26 | Used OLS 0.15.0 with SciPy 1.18.0 and NumPy 2.2.6 as an independent numerical reference. Recheck rank ties and missing outcomes after changes. |
| [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) | Apache-2.0 · Dec 23 | Candidate for quantile diagnostics. Require identical dates, missing-exit handling and groups before comparing results. |
| [Qlib](https://github.com/microsoft/qlib) | MIT · Dec 9 | Candidate for rolling models. Revisit after a vintage-correct panel exists. Its data examples do not supply our missing timestamps. |
| [Docling](https://github.com/docling-project/docling) | MIT · Dec 26 | See [parser comparison](parser-benchmark.md). Test the 62 overlapping failures on identical pages before replacing the reader. |

Keep calculation and source verification here. The existing quant-factor-observatory owns publication of reviewed aggregate factor evidence. The quant-backtest-engine owns execution simulation. The global-market-research verifier checks retained daily files independently. Neither cross-project data access nor publication implies permission for live execution.

### Home and navigation

On Dec 26 we checked the following unarchived projects. Dates indicate the last GitHub push in UTC. We retained our static Pages site and bilingual links. No templates were copied.

| Reference | License · last push | Decision |
|---|---|---|
| [Observable Framework](https://github.com/observablehq/framework) | ISC · May 15 | Separate data from presentation. One set of disclosures drives both the preview and the full map. No build server needed. |
| [Starlight](https://starlight.astro.build/guides/site-search/) | MIT · Dec 25 | Use keyboard search and global navigation. A small bilingual name and ticker directory needs no full-text index. |
| [Astro Theme Scholars](https://github.com/jxpeng98/astro-theme-scholars) | MIT · Dec 12 | Group research by topic. Prioritize source links and omit personal profiles. |
| [Three.js](https://threejs.org/manual/en/rendering-on-demand.html) | MIT · Dec 24 | Use the project's existing math module. Update SVG on interaction without an extra renderer. |

Run `node tests/home.test.mjs` to compare nodes, disclosures and destinations across industries. The sphere is a background grid. Position and size do not encode transaction amounts.
