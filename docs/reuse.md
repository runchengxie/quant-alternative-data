# Research reuse log

[简体中文](reuse.zh-CN.md) · [Ten-year study](decade.md)

Check local owners and upstream options at intake, new research stages, significant method changes and benchmark refreshes. Record evidence and alternatives before switching tools. No scheduled network job is needed. Verify data and model rights separately.

## 2 January 2027 · Buffett in China

Keep the site directory, native forms and [event timing](event-study.md). Reviewed [AKShare](https://github.com/akfamily/akshare) (MIT, [release history](https://github.com/akfamily/akshare/releases)). A feed cannot settle restatements or proration. Check the 27 cases against filings and keep two arithmetic examples without dependencies. Recheck maintenance, versions and data rights before scaling.

## 1 January 2027 · Hog cycle

Keep the offline CLI and the separation of dates and receipts in [event-study](event-study.md). Its Desk exports require timestamps that a date-only forecast cannot supply. Use Python's `bisect` and `statistics.linear_regression` (Python 3.11+, PSF) for two explicit timing assumptions and one-factor fits. Reviewed [statsmodels](https://github.com/statsmodels/statsmodels) (BSD-3-Clause, active January 2027) and [QSTrader](https://github.com/mhallsmoore/qstrader) (MIT, last push June 2024 at review). Neither a new inference stack nor a portfolio simulator resolves missing notice times or fills. No new dependency, no claim of trade execution, no data redistribution.

## 30 December 2026

### Alternative data tool choices

Reviewed 30 December 2026 UTC. Month-day entries indicate the last repository push in 2026 unless a full date is given. Tested readers show versions. † means licensing remains unconfirmed. Consult public documentation only for those entries. Check data and model rights separately.

| Project | License and review reference | Decision and next check |
|---|---|---|
| [Research Desk](https://github.com/runchengxie/research-desk) | eaedb4f | Keep the existing event history and review path. Test a correction and a retracted delivery claim before extending it. |
| [Trafilatura](https://github.com/adbar/trafilatura) · [Whisper](https://github.com/openai/whisper) | Apache-2.0 12-29 · MIT 08-31 | Evaluate upstream only where text or captions are missing. Check dates, negation, quantities and timecodes against the originals. |
| [OCDS](https://github.com/open-contracting/standard) | 12-09 † | Borrow distinctions between tender, award, contract and implementation. Require separate evidence of delivery. |
| [EdgarTools](https://github.com/dgunning/edgartools) · [edinet-tools](https://github.com/matthelmer/edinet-tools) | MIT 6.7.0 · MIT 0.9.1 | Keep as independent readers. The US check matched 325,860 field positions. Japan tested 99 packages. Revisit joint filings and corrections before any replacement. |
| [edgar-pit](https://github.com/broiisapro/edgar-pit) · [AsOf](https://github.com/RaghhavMalani/AsOf) | MIT 12-28 · MIT 08-23 | Pilot the first, study the second. Query immediately before and after amendments. Check issuer identity and distinguish acceptance from receipt. |
| [OpenDartReader](https://github.com/FinanceData/OpenDartReader) · [hkex-tools](https://github.com/leofisG/hkex-tools) | MIT 12-29 · 03-03 † | Compare Korean filing types to originals. Study Hong Kong search only until terms are clear. |
| [a-share-financials](https://github.com/alicexl/a-share-financials) · [FinGLM](https://github.com/MetaGLM/FinGLM) | 09-21 † · 2024-05-08 † | Reference only. Compare table layouts, wrong columns and revised reports against reviewed pages. |
| [FinRobot](https://github.com/AI4Finance-Foundation/FinRobot) · [FinanceToolkit](https://github.com/JerBouma/FinanceToolkit) | Apache-2.0 12-24 · MIT 12-30 | Compare evidence citations and ratio definitions. Keep Desk as review owner. Check average versus closing inventory. |
| [Qlib](https://github.com/microsoft/qlib) · [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) | MIT 12-09 · Apache-2.0 12-28 | Try existing backtests and factor diagnostics first. Compare alignment, exclusions and turnover on one frozen sample. |
| [Open Source Asset Pricing](https://github.com/OpenSourceAP/CrossSection) · [JKP](https://github.com/bkelly-lab/jkp-data) | GPL-2.0 10-27 · MIT 12-27 | Benchmark portfolio construction and international replication. Check universe, timing and data access separately. |

Apart from the documented checks, this review covers documentation and maintenance only. No replacements installed. Check upstream coverage against the [roadmap](roadmap.md) before extending downloaders or building another editorial desk or backtester. Retain independent evidence, availability and selection checks.

### Interrupted PDF checks

The full Java audit reads past individual failures so that a normal inventory can list every finding. For [one manual range](java-audit.md#verify-one-range-after-an-interruption), reuse the same registry validation, SHA-256 reader and [Apache Commons CSV 1.14.1](https://commons.apache.org/proper/commons-csv/changes.html) ([Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0), 27 July 2025). This preserves quoted records and path checks with no new runtime dependency. On a synthetic 12,642-record list, two adjoining pieces matched a single 32-file read. A changed file stopped the range without a success line.

[restic 0.20.0](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency) ([BSD-2-Clause](https://github.com/restic/restic)) can verify subsets of backup packs. Keep that function with the backup owner. Research receipts identify documents by their position in an existing CSV. No backup changes, background verifier or additional copy of the archive.

### Profit gaps and accounting losses

Keep the [earnings matches](profit-pairs.md), the Java and Python fixed-unit audit, and the site’s existing player and tables. The [follow-up](profit-spreads.md) uses Java 21 `Math.clamp` and Python’s standard library. [NumPy clip](https://numpy.org/doc/stable/reference/generated/numpy.clip.html) ([BSD-3-Clause](https://github.com/numpy/numpy/blob/main/LICENSE.txt), [2.5.5 on 15 November, 2.6.0 on 28 December](https://github.com/numpy/numpy/releases)) supplies a test-only reference. Use the cached 2.5.5. The [checks](../tests/profit_spread_reference.py) agree on 300 synthetic groups and the published loss gaps and bounds in 36 market-year samples. The full optional panel check remains open.

[SciPy 1.18 winsorize](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mstats.winsorize.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/main/LICENSE.txt), [releases](https://github.com/scipy/scipy/releases)) selects percentiles. The earnings limits are fixed dollar differences per $100 of assets. Keep the current runtime dependencies and reviewed inputs. Reconsider a statistics package if estimating sampling uncertainty across recurring firms.

### Missing US peer results

For the [May and August checks](us-pair-gaps.md) we rechecked the [SEC bulk format](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [EdgarTools](https://github.com/dgunning/edgartools) and [Arelle](https://github.com/Arelle/Arelle). The comparison below still applies. Keep the local Java archive readers and reuse the MIT EdgarTools 6.7.0 Companyfacts parser independently on the same two archives. Both runs for 3,236 company-years agreed on the six annual ledgers. The filing and acceptance dates must be checked separately. Neither parser can identify successor companies or affected securities from notice counts. Reserve Arelle (Apache-2.0, release 2.49.0 dated 17 December) for original filing contexts. No additional download or dependency.

### Close earnings pairs

For [industry peers](profit-pairs.md), keep the existing private profit-rank inputs, sample filters and CSV parser. Reuse the shared audit, playback and table modules. [NetworkX 3.7](https://networkx.org/documentation/stable/release/release_3.7.html) ([BSD-3-Clause](https://github.com/networkx/networkx/blob/main/LICENSE.txt)) supplies a [minimum-weight maximum-cardinality matcher](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.matching.min_weight_matching.html). Use it as an optional [independent reference](../tests/profit_pair_reference.py). All 1,200 synthetic integer graphs gave identical counts and costs. Tie order needs the separate exhaustive test.

[JGraphT](https://github.com/jgrapht/jgrapht) (EPL-2.0 or LGPL-2.1, April 2026 release) also [handles general weighted graphs](https://jgrapht.org/javadoc/org.jgrapht.core/org/jgrapht/alg/matching/blossom/v5/KolmogorovWeightedMatching.html). This problem has one ordered coordinate and a fixed tie rule. Avoid materializing all edges and adding runtime packages. Revisit a general solver before introducing several matching variables or arbitrary forbidden links. The conditional reversal rate has no price input. Factor return packages cannot check it.

### Korean annual labels

The [English batch files](https://engopendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do) can change after corrections. The [API guide](https://engopendart.fss.or.kr/guide/detail.do?apiGrpCd=DE003&apiId=AE00034) distinguishes annual code 11011 from quarterly reports. That code cannot be filled in from a file name. Keep the 29 December client review. [opendart-reader](https://github.com/aaron-jang/opendart-reader) (MIT, 32 commits) targets API calls. [DartLab](https://github.com/eddmpython/dartlab) (Apache-2.0, 7,795 commits at review) aligns accounts and topics across years and markets. Revisit it for broader comparisons.

For [this test](kr-annual.md) we need exact duplicates, the original label token and missing amounts before aligning accounts. Use the pinned exports with Python's ZIP reader and an independent Java 21 ZIP stream. Reuse Jackson, the existing Korean models and common membership digests. Both readers agree on the same 40 files. No new downloads or dependencies.

### Shared US annual filings

[Barth, Cram and Nelson (2001)](https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows) examine a broader set of accruals. Our [comparison](sec-joint.md) changes which companies train and test the same three working capital inputs. The [SEC guide, November 2026, p. 130](https://www.sec.gov/files/edgar/filer-information/specifications/xbrl-guide-2026-11-20.pdf#page=130) describes entity dimensions. The [financial statement data sets](https://www.sec.gov/data/financial-statements/aqfs.pdf#page=6) can truncate the list of additional registrants. Keep the full submissions archive and both dates for each filing. It covers the original study numbers without a new download.

Keep the earlier [EdgarTools](https://github.com/dgunning/edgartools) 6.7.0 comparison of 325,860 field positions (MIT, 4,933 commits at review). [Arelle](https://github.com/Arelle/Arelle) (Apache-2.0, 11,108 commits) could inspect contexts in the originals. A parser cannot recover dimensions omitted from an aggregate. For the directory check, use Python's zipfile and the existing Java ZIP and Jackson readers. Keep the two cash models and compare the lists and errors on identical inputs. No additional dependency.

### Japanese review priorities

[Bryant-Kutcher, Peng and Weber (2013)](https://doi.org/10.1016/j.jaccpubpol.2013.08.003) studied shorter filing deadlines and restatements in the US. Our [Japanese test](jp-reviews.md) measures a change in an issuer's own filing date and counts later amendments, including ones that may only affect text. Keep the existing EDINET ledger, Java window check and [edinet-tools](https://github.com/matthelmer/edinet-tools) 0.9.1 pilot (MIT, 289 commits at review). A document parser cannot resolve two conflicting period starts from the directory alone. Neither ambiguous case enters the test.

We used [scikit-learn](https://github.com/scikit-learn/scikit-learn) (BSD-3-Clause) offline at 1.9.1 to check all 50 [Brier scores](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.brier_score_loss.html). The current documentation covered 1.10.0 at review. Keep this as an independent calculation. The review list needs exact fractional places, date cutoffs and a tie distribution. Existing Python and Java routines can compute these without a new runtime dependency.

### Returning readers

We reproduced a missing directory by serving the previous topic catalog with the new home page. [Vite](https://github.com/vitejs/vite) (MIT, over 10,000 commits at review) supports [hashed production assets](https://vite.dev/guide/assets.html). Pages currently serves the checked-in files directly. Use [browser import maps](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/script/type/importmap) and Node’s built-in digest for the affected [pages](layout.md). Revisit bundling if a build becomes necessary or the modules change across the full site.

### R&D headings and stock selection

We reviewed the design on 29 December UTC before joining the two panels. [Sparkline](https://www.sparklinecapital.com/post/international-intangible-value) (16 April 2024) separates industry composition from differences within industries. [Bryzgalova, Lerner, Lettau and Pelger](https://doi.org/10.1093/rfs/hhae036) (March 2025 issue) study selection and missing financial data. We adapt the question to listing venues. Neither study supplies our weights, observations or results. We leave unreadable and unscored cases visible without imputing data.

[Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) (Apache-2.0, 639 commits at review) has [group binning and a limit on sample loss](https://github.com/stefan-jansen/alphalens-reloaded/blob/main/src/alphalens/utils.py). It aligns returns with signals. Our test needs exact industry and exchange quotas with fractional ties, operating outcomes and the influence of every unscored company on the ranking. Keep [the sales model](sales-control.md), [missing-rank bounds](profit-ranks.md) and [heading records](rd-screen.md). Add the [quota comparison](rd-selection.md) and a separate Java calculation. No new package, source or return attribution engine.

## 29 December 2026

### Rows and scanned pages

For the [follow-up](rd-screen.md), use the PDFium and pdfplumber versions below in a separate offline worker. The original Poppler search cannot verify physical columns. For the six image-only files use the [Tesseract fast Chinese model](https://github.com/tesseract-ocr/tessdata_fast/tree/87416418657359cb625c412a48b6e1d6d41c29bd) (Apache-2.0, 45 commits at review) and its [LSTM engine](https://tesseract-ocr.github.io/tessdoc/Data-Files.html). The small model keeps this CPU test practical. Transcription errors remain possible. [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF) (MPL-2.0, 4,820 commits at review) suits searchable PDF production. Here the deliverable is a receipt per page, including empty output and timeouts. Render from the original and feed Tesseract directly. Reuse the atomic receipt writer, frozen draw and finite-population scorer. Keep weights, PDFs and derived text outside the release.

### R&D project headings and stratified review

The [archive screen](rd-screen.md) needs the original extraction, including misses and page breaks. Retain the previous Poppler layouts, [saved wording](../src/quant_alternative_data/research/cn_rd/review_headers.py) and Java receipt reader. [Financial report RAG](https://github.com/silasxlx/financial-report-rag) (MIT, nine commits at review) retrieves page and cell evidence for questions. It cannot establish the denominator of a negative search. [pdfplumber](https://github.com/jsvine/pdfplumber) (MIT, 820 commits, [0.11.11](https://pypi.org/project/pdfplumber/0.11.11/)) can inspect geometry independently. Keep that check separate. Use [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (BSD-3-Clause or Apache-2.0 with dependency terms, 3,227 commits, [5.16.0](https://pypi.org/project/pypdfium2/5.16.0/)) to distinguish blank extracts from images on the same six files. No models or source data are redistributed.

[SciPy](https://github.com/scipy/scipy) (BSD-3-Clause, 39,056 commits) supports the [hypergeometric tails](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.hypergeom.html). With at most 12 draws per cell the standard library can sum at most 13 exact integer terms with `math.comb`. It avoids a new compiled dependency. Test coverage by enumerating every sample of five from twelve for each possible population success count. Revisit the dependency for larger draws.

### Japan · daily lists and offline XBRL

Used [edinet-tools](https://github.com/matthelmer/edinet-tools) (MIT, 289 commits at review, [0.9.1](https://pypi.org/project/edinet-tools/0.9.1/) on 13 October 2026). With a checksum-pinned wheel and network disabled, it read both generated and inline XBRL from each of the 99 archived packages. Keep it for the [pilot](jp-ledger.md). Reuse the existing Jackson and Java XML APIs for the calendar and an independent check of the generated instance. Both readings agree on all 291 comparable amounts. No new default dependency, API client or download queue. The other Japan projects reviewed below remain options for broader taxonomy coverage. Raw filings stay out of the site.

### Annual captions and two revenue columns

The [new pass](revenue-periods.md) reuses the filing receipts and the Poppler and [PDFBox](https://pdfbox.apache.org/download.html) readers reviewed below. We checked [moqian-fin-lens](https://github.com/zhaoxuejie/moqian-fin-lens) (MIT, 65 commits visible) for page references and [china-a-share-report-extractor](https://github.com/kibovrwa/china-a-share-report-extractor) (MIT, two commits visible) for product breakdowns. Neither documented a comparison of original and later columns at printed precision with frozen version and currency checks. No new runtime dependency. Keep the 863 prior decisions. Recheck agreement on all 66 new and control windows. Beyond this run, prioritize independent review over more exceptions for individual layouts.

### When the two lists overlap

For [profitability ranks](profit-ranks.md) we checked [Open Source Asset Pricing](https://github.com/OpenSourceAP/CrossSection) on 29 December. The repository showed 1,362 commits and a GPL-2.0 license. Its Python and R workflow and data access assumptions suit signal and portfolio replication. Keep it for a later price comparison. This question needs paired selection weights and incomplete operating results on three frozen panels.

We checked [wmwm 1.0.0](https://cran.r-project.org/web/packages/wmwm/wmwm.pdf), published 27 July 2024 under MIT with a license file, and [Zeng, Adams and Bodenham](https://arxiv.org/abs/2403.15327). That two-sample test addresses missing ranks. Our companies can sit on both lists, sharing one outcome and fractional places at tied cutoffs. We need attainable differences in mean rank. Reuse the local cohort readers, fractional ranks, Java QR solver, timeline and chart styles. Add only the paired selection and bounds in both languages. No new runtime dependency or hypothesis test.

### Earnings ranks from Korean annual files

On 29 December we checked the [English DART batch archive](https://engopendart.fss.or.kr/disclosureinfo/fnltt/dwld/main.do), [OpenDartReader](https://github.com/FinanceData/OpenDartReader), [dart-fss](https://github.com/josw123/dart-fss) and [opendart-reader for the JVM](https://github.com/aaron-jang/opendart-reader). The three clients showed MIT licenses and histories of 99, 431 and 32 commits respectively at review. Those counts describe the repositories, not guarantees of ongoing support. The archive was already local. An API client would add network and credential handling without reproducing these receipt-bound files. Use Python’s ZIP reader, the existing [cohort rules](../src/quant_alternative_data/evaluation/decade.py), Commons CSV and the shared Java rank and QR methods. The earlier ledger and the new reader agree on 17,785 triples on identical inputs. Keep [cash evidence](kr-cash.md) separate from original-filing tests. Reconsider the clients if authenticated first-release records become available. Code licenses do not grant redistribution rights to disclosures.

### Testing the same gross profit forecast across companies

The [Chinese filing feasibility review](https://github.com/carrotly-ai/disclosures/blob/main/CN-PDF-FEASIBILITY.md) from 21 August 2026 tested consolidated statement items. The [repository](https://github.com/carrotly-ai/disclosures) has an Apache-2.0 license and showed 103 commits at review. That test leaves open whether four columns in each of three business lines can be reconciled with a separate group statement. Keep [the existing Java layouts](../src/java/src/main/java/filings/cn/BusinessNote.java) and Apache PDFBox. The [paired study](gross-profit.md) reuses 900 income statement readings in the evaluation group and 306 in development. DuckDB independently checks the arithmetic. No new library, vendor feed or download.

We took the question about durable profitability from [Sparkline’s July 2025 paper](https://www.sparklinecapital.com/post/buffetts-intangible-moats) and the gross profit denominator from [Novy-Marx, 2010](https://www.nber.org/papers/w15940). Our test is limited to next-year accounts. Neither paper supplies these forecasts or establishes how a company classified a sale.

### Reading the same reports with two PDF engines

The [continuation check](revenue-continuations.md) used [Apache PDFBox 3.0.8](https://pdfbox.apache.org/download.html) (Apache-2.0, 11 July 2026) to extract text from the original pages in isolation. Keep the Java reader on Poppler 26.12.0 layouts. The second engine reproduced both cells on 1,662 single-page reports and agreed on 93 of 102 split cases. It shares the page selection, so keep the independent review request. No new table library needed. The [official digest](https://downloads.apache.org/pdfbox/3.0.8/pdfbox-app-3.0.8.jar.sha512) is checked before reading. No runtime or JAR ships here.

### Gross profit by business line

Reused the site’s [playback](playback.mjs) and the date boundaries from [paired filings](comparatives.mjs). The [one-company study](business-mix.md) uses [Novy-Marx’s question](https://www.nber.org/papers/w15940) to compare two numerators over the same group assets. Kept Poppler 26.12.0 and used [Apache PDFBox 3.0.8](https://pdfbox.apache.org/download.html) (Apache-2.0, released 11 July 2026) to re-read selected pages from the identical PDFs. Two readers can check amounts but cannot resolve differences in business definitions. No PDF software or original files are redistributed.

### Two versions of revenue for the same fiscal year

Revisited [PDFBox](https://pdfbox.apache.org/3.0/faq.html) (Apache-2.0) and [Tabula](https://github.com/tabulapdf/tabula-java) (MIT) with the maintenance evidence from 28 December below. Switching readers would change the inputs without resolving consolidation scope. The [paired comparison](revenue-pairs.md) retains Poppler 26.12.0 layouts, with a word-coordinate check via its `-bbox` option. Reused the existing precision and announcement-date checks. Both reading paths can share a PDF extraction error.

Used [python-stdnum 2.2](https://pypi.org/project/python-stdnum/2.2/) (LGPL-2.1-or-later, released 4 January 2026) in an isolated environment to validate corporate IDs. A passing format and checksum cannot establish identity. Also check the prefix, both printed names and the listing record. No third-party source or raw records included.

### Filling earlier A-share years

We already held the [1,184 earlier reports](research-panel.md). The [cninf_reports](https://github.com/xfeng2020/cninf_reports) repository (MIT, four commits visible on inspection) downloads summaries along with full reports. It would add a second download path without checking our existing files. Kept the Java PDF checks and reran [DuckDB 1.4.3](https://github.com/duckdb/duckdb/releases/tag/v1.4.3) (MIT, pinned release) and Python sets on the same 12,642 entries. All four run lengths agree by year. Neither file identity nor a run of matching codes establishes that financial statements are comparable.

### US cash forecasts beyond the pilot

The [SEC bulk archives](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) already covered the [additional issuers](sec-cash.md). Reused the 28 December review of [EdgarTools 6.7.0](https://pypi.org/project/edgartools/6.7.0/) (MIT, version installed and rerun offline today) and its Companyfacts parser. No per-issuer requests or second downloader. The independent check expanded to 325,860 positions, including missing tags. All matched Java on the same index and ZIP. Both paths depend on that index and later industry codes. Retain Java for ZIP identity, original filing selection and the existing regression, and keep EdgarTools as a separate check. The study borrows the question from [Barth, Cram and Nelson (2001)](https://www.gsb.stanford.edu/faculty-research/publications/accruals-prediction-future-cash-flows), with a different target and sample. No third-party raw data or code included.

### Checking saved TWSE disclosures

Reuse the [daily normalizer](../src/quant_alternative_data/collection/tw_daily.py) for full event identity and [SQLite read-only mode](https://www.sqlite.org/uri.html) for the index. [Python HTMLParser](https://docs.python.org/3/library/html.parser.html) ships with the supported Python runtime ([PSF license](https://docs.python.org/3/license.html)). It decodes visible cells in the listed-company forms. [Beautiful Soup 4.15.0](https://pypi.org/project/beautifulsoup4/4.15.0/) (MIT, June 7, 2026) adds tree navigation. Neither parser can infer a receipt time. The saved forms only need the standard library and explicit layout checks. Retest if the source changes. No additional data rights follow.

## 28 December 2026

### Scaling from a pilot to multiple markets

For [coverage checks](market-queue.md), use the [SEC bulk pair](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) for broad scans. Keep the bounded downloader for individual gaps. On 102 saved inputs [EdgarTools 6.7.0](https://pypi.org/project/edgartools/6.7.0/) (MIT, [local storage](https://github.com/dgunning/edgartools/blob/main/docs/guides/local-storage.md)) agreed with the Java comparison across 5,610 field slots including blanks, 4,485 populated. This check covers the pilot only. Retain the accession and receipt checks. No new runtime dependency.

Use [curl 8.24.0](https://curl.se/changes.html) ([license](https://curl.se/docs/copyright.html)) for simple file transfers, tested on the English EDINET directory. Set [retry](https://curl.se/docs/manpage.html) to zero because automatic retries can repeat a 429. [edinet-tools](https://github.com/matthelmer/edinet-tools) (MIT, 0.9.0 migration notes) needs an API key for the filing workflow. Use public directories and company archives until access is available. [cninf_reports](https://github.com/xfeng2020/cninf_reports) (MIT, README reviewed, no release confirmed) retains summaries. Keep original-version selection and blind exclusions locally. No third-party data redistribution.

### Annual report evidence

The [handoff](annual-evidence.md) reuses the dated register and inventory reconciliation from `cd6e558`. The [xBRL-JSON recommendation](https://specifications.xbrl.org/release-history-open-information-model-xbrl-json.html) (19 April 2023) keeps reporting periods and units explicit. [Arelle 2.49.0](https://github.com/Arelle/Arelle/releases/tag/2.49.0) (17 December 2026, [Apache-2.0 package](https://github.com/Arelle/Arelle/blob/2.49.0/pyproject.toml)) handles structured filings. The checked figures here refer to specific PDF editions and include a change in disclosure scope. An XBRL processor would require additional inputs and cannot supply missing receipt times. We kept the current page references and the existing Research Desk contract. No new dependency, copied text or right to redistribute reports.

### Inventory notes

The [breakdowns](inventory-mix.md) retain the dated accounts in `c629eb4`. We checked [edinet-tools](https://github.com/matthelmer/edinet-tools) (MIT code, 0.9.0 migration notes on amounts and currency). Standard fields alone cannot explain why orders disappear or reconcile Hong Kong disclosures. We kept the page references and used no third-party code or dataset.

### Inventory and demand

The [inventory cases](inventory.md) reuse the dated register and issuer checks in `2fc3d92`. Compare [FinanceToolkit’s days calculation](https://github.com/JerBouma/FinanceToolkit/blob/main/financetoolkit/ratios/efficiency_model.py) (MIT, [2.4.5 release](https://github.com/JerBouma/FinanceToolkit/releases/tag/v2.4.5)) on identical inputs. For all 33 comparable annual levels, the average of opening and closing inventory divided by current cost times 365 matched the published calculation. We checked the formula, without installing the package. A standard ratio cannot identify a change in revenue recognition. [JKP](https://github.com/bkelly-lab/jkp-data) (MIT code, [December 2025 update](https://github.com/bkelly-lab/jkp-data/discussions/89)) is useful for later broad tests. Its panels cannot replace the selected original filings or issuer notes. No data or code imported.

### From operating forecasts to price differences

For the [private comparison](cash-prices.md) we reviewed [JKP](https://github.com/bkelly-lab/jkp-data) (MIT code, [December 2025 data update](https://github.com/bkelly-lab/jkp-data/discussions/89)) and [Open Source Asset Pricing](https://www.openassetpricing.com/code/) (GPL-2.0 predictor code, [October 2026 release](https://www.openassetpricing.com/data/)). They document how to compare characteristic sorts. Their universes, timing and prices do not reproduce our same-company experiment. We use neither dataset nor any of their code. Their data have separate terms.

Reused the Java rank and forecast code at `44aef97`, the same mainland price observations and four assumed charges. Checked the unpenalized projection with [NumPy least squares](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html) (BSD-3-Clause, [2.4.6](https://pypi.org/project/numpy/2.4.6/)) on identical formation groups. All annual checks passed, including the earlier splits and a byte comparison of the operating study. No new runtime dependency.

### Estimating next year’s operating cash

For the [paired comparison](cash-forecast.md) we kept the existing SEC selectors, the mainland statement reader and the rank and ridge routines in `e351265`. The Java QR calculation is now shared with the R&D study. The two earlier R&D commands reproduced the previous results byte for byte. [EdgarTools 6.7.0](https://pypi.org/project/edgartools/6.7.0/) ([MIT](https://github.com/dgunning/edgartools)) independently read the same offline facts. This checks extraction. Caption scope needs a separate review.

We checked [Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html) (BSD-3-Clause, [1.10.0 release](https://github.com/scikit-learn/scikit-learn/releases/tag/1.10.0)). Replacing an existing solver would still require identical samples and intercept and penalty conventions. Instead, the independent check uses [NumPy SVD](https://numpy.org/doc/stable/reference/generated/numpy.linalg.svd.html) (BSD-3-Clause, [2.4.6 release](https://pypi.org/project/numpy/2.4.6/)). Compared on the same rows, all three calculations agreed within 1e-10. The reference packages remain optional. No data rights transfer with the software.

### Reconciling profit and operating cash

The [cash flow cases](cash-accounts.md) need the original signed rows and note pages. We checked [JKP](https://github.com/bkelly-lab/jkp-data) (MIT code, [16 April 2026 update through December 2025](https://github.com/bkelly-lab/jkp-data/discussions/89), underlying data require separate access) and [Open Source Asset Pricing](https://www.openassetpricing.com/code/) (GPL-2.0 predictor code, [October 2026 release](https://www.openassetpricing.com/data/)). Both can help compare empirical factors. Neither replaces checking what each issuer puts in a line. We imported no code or observations. We kept Commons CSV 1.14.1 and Jackson Core 2.21.2 (Apache-2.0) from `aac9769`, the existing [playback control](playback.mjs) and a Decimal check on the same 24 rows. The comparison with the annual registry caught a filing date off by a day for Nintendo in 2022.

### Reading the pages that resisted extraction

The [follow-up](statement-recovery.md) kept the `bd6d9a0` layouts and isolated Poppler 26.12.0. [pdfplumber](https://github.com/jsvine/pdfplumber) (MIT, [0.11.11, 21 November 2026](https://pypi.org/project/pdfplumber/0.11.11/)) can help inspect character positions in digital PDFs. It cannot establish group scope from a missing label or read a scan with no text layer. We retained [Commons CSV 1.14.1](https://commons.apache.org/proper/commons-csv/changes.html) (Apache-2.0, 27 July 2025) and compared Java and Python decimal conversions on identical receipts. No extractor changed. The [discussion retries](discussion.md) used the same tool with a longer time limit on two files.

### Separating R&D from sales history

For the [sales comparison](sales-control.md) we kept the same observations and rank regression at `71b80eb`. [Open Source Asset Pricing](https://www.openassetpricing.com/) (data update 28 October 2026) supplies a [research ability predictor](https://github.com/OpenSourceAP/CrossSection/blob/master/Signals/pyCode/Predictors/RDAbility.py) under GPL-2.0. It estimates a different relation between past R&D and sales. [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) (Apache-2.0, [0.5.1 on 26 October 2026](https://pypi.org/project/alphalens-reloaded/0.5.1/)) supports quantile and forward return studies. Our outcome is an operating growth rank. We keep companies without that outcome in the original groups.

We used neither project’s code or data. [Java](../src/java/src/main/java/filings/rd/SalesAudit.java) checks the existing Python calculations. An optional [second implementation](../tests/check_rd_sales.py) using pandas 2.3.3 and NumPy 2.4.6 (both BSD-3-Clause) matched all correlations, overlaps and forecast errors on the same file.

### Dated Japanese and Hong Kong annual reports

For the [case comparison](annual-accounts.md), we retained the earlier ledger at `e612623` and checked which year supplied each number. [EDINET Tools](https://github.com/matthelmer/edinet-tools) (MIT, repository push 13 October 2026) and [edinet2dataset](https://github.com/SakanaAI/edinet2dataset) (Apache-2.0, 6 March 2026) help locate filing metadata and structured facts. They cannot establish whether a narrative investment figure includes content or whether an accounting note covers only administration. Keep the report pages for those distinctions.

[hkex-tools](https://github.com/leofisG/hkex-tools) (push 3 March 2026) and [HKEx Annual Report Downloader](https://github.com/fatal-cling/HKEx-Annual-Report-Downloader) (25 March 2025) illustrate title and date searches. Neither had a confirmed reuse license in the repository check. We took no code and launched no download. The [Java exercise](java-audit.md) screens a local index against candidate fiscal ends. Rechecked its decisions on identical input with a separate reader. No license for code confers a right to publish private data.

### Checking management discussions on identical layouts

We kept the Java implementation from `2f26042` and the same isolated Poppler 26.12.0 layouts. The [Python check](../src/quant_alternative_data/evaluation/discussion_text.py) uses character positions, [Unicode 15.0 script ranges](https://www.unicode.org/Public/15.0.0/ucd/Scripts.txt) and string sets. [pdfplumber](https://github.com/jsvine/pdfplumber) (MIT, last pushed 21 November 2026) and [PyMuPDF](https://github.com/pymupdf/PyMuPDF) (AGPL-3.0, 27 December 2026) could check page geometry later. A different decoder would change the input to the [current comparison](discussion.md). We did not add a reader or copy upstream code. Rechecked the three discussion repositories recorded on 27 December. Push dates and licenses were unchanged.

### R&D across markets

[Sparkline’s international study](https://www.sparklinecapital.com/post/international-intangible-value) (16 April 2024) motivates a [separate test of expensed R&D](rd-markets.md). We used no external portfolio, code or weights. This project owns the existing mainland and US samples as of `1b9a51f`. The overseas market project’s price history cannot establish earlier filing vintages. Keep the same original SEC records and mainland rows, including missing outcomes. [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded) (Apache-2.0, push on 23 December) offers quantile diagnostics, but its forward-return cleaning needs a separate check against our fixed membership and missing exits. Keep the paired tests and independent Java calculation. [EdgarTools](https://github.com/dgunning/edgartools) (MIT, 27 December) remains useful for a future filing comparison. Do not refresh the sample here.

For Japan, [edinet2dataset](https://github.com/SakanaAI/edinet2dataset) (Apache-2.0, 6 March) and [dataset-edinet](https://github.com/queria-io/dataset-edinet) (MIT, 27 December) are candidates for a later comparison on identical filings. Check manufacturing and administrative R&D, comparative years and filing dates before adoption. For Hong Kong, [hkex-tools](https://github.com/leofisG/hkex-tools) (3 March) had no identified license. Do not copy it. These are repository push dates in 2026, checked on 28 December. None of the repositories grants rights to all underlying data. Use issuer reports for these eight examples.

### Reading revenue components

Rechecked [tabula-java](https://github.com/tabulapdf/tabula-java) (MIT, repository push 19 March 2025), [PDFBox](https://github.com/apache/pdfbox) (Apache-2.0, 27 December 2026) and [FinGLM](https://github.com/MetaGLM/FinGLM) (8 May 2024, no repository-wide license identified in the metadata reviewed). A push date says little about the reliability of a particular table or rights to training inputs.

Tabula and PDFBox offer alternative cell and position extraction. FinGLM offers examples of working with Chinese financial reports. None establishes which original, column and public date apply to the reference record. The [component comparison](statement-recovery.md) needs the exact existing Poppler layouts. Keep the original Java reader, check a separate component output and compare the same 251 files. No new library, model, data or claim of comparative accuracy.

## 27 December 2026

### Comparing filing dates

[AKShare](https://github.com/akfamily/akshare) (MIT, last push 26 December 2026 UTC) lists [reporting calendars](https://github.com/akfamily/akshare/actions/runs/29806805624). Scheduled dates cannot prove receipt or version. We kept this project's saved index pages and `cn_versions` classifier. [The offline review](filing-review.md) replays `fy25-gaps` on the same 5,459 queries. [DuckDB](https://github.com/duckdb/duckdb) (MIT, last push 24 December 2026 UTC) already supports the local statement and listing joins in the archive study. No new API or dependency.

### Comparing annual discussions

[Lazy Prices](https://www.nber.org/papers/w25084) (September 2018) and [a study of A-share disclosures](https://onlinelibrary.wiley.com/doi/10.1111/acfi.13076) (13 March 2023) motivate a [text comparison](discussion.md). Our headings, trigrams and coverage differ. We do not transfer their estimates. [lazy-prices](https://github.com/iqueipopg/lazy-prices) (MIT, last push 19 September 2026 UTC) uses US filings. Two mainland extraction projects, [Xingyixxxx](https://github.com/Xingyixxxx/Annual-report-to-MDA-txt) and [ayananerv](https://github.com/ayananerv/Annual-report-to-MDA-txt), had pushes on 29 January and 25 March 2026 UTC respectively. No license was detected for either. We imported no code or models. Retain this project's isolated Poppler reader and Java statement layout checks for comparison on the same PDFs. Keep ambiguous pages local for review.

The [inventory review](archive-review.md) keeps Registry and [Commons CSV 1.14.1](https://commons.apache.org/proper/commons-csv/changes.html) (Apache-2.0, released 27 July 2025). Checked each row against Python sets without replacing the parser. [Alphalens](https://github.com/quantopian/alphalens/releases) (Apache-2.0, v0.4.0 release available) provides a reference for [rank correlation](https://github.com/quantopian/alphalens/blob/master/alphalens/performance.py). Its standard rank correlation differs from our residual correlation after industry and financial controls. Kept the existing decade implementation and reconciled annual results. No added dependencies or data licenses.

## 26 December 2026

### Checking the supply map

Rechecked [NetworkX](https://github.com/networkx/networkx) on 26 December 2026. The project was active, last pushed 22 December UTC, and its [license file](https://github.com/networkx/networkx/blob/main/LICENSE.txt) specifies BSD-3-Clause. Keep [MultiDiGraph](https://networkx.org/documentation/stable/reference/classes/multidigraph.html) 3.7 as an independent reconstruction of the same 75 linked reports. The 458 annual observations and 115 pairs agree with the JavaScript projection. The [Java verifier](java-audit.md) uses the existing CSV registry and local Poppler 26.12.0 to check names on 78 cited pages, including three used only for context.

[ChainKnowledgeGraph](https://github.com/liuhuanyong/ChainKnowledgeGraph) (last push 22 December 2025 UTC, no license detected) catalogs companies, products and industries. A product category alone cannot establish an actual customer. [edgar-supply-chain](https://github.com/GerritPro/edgar-supply-chain) (MIT, last push 8 December 2026 UTC) offers a US 10-K comparison. It does not supply the wording in mainland annual reports. Use both for reference only. [Datawrapper tables](https://www.datawrapper.de/tables) informed the design of bars within cells. The page uses native HTML links, numeric text and local CSS. No hosted chart, external graph, report text or data license was imported.

### Counting consecutive reports

Checked [DuckDB](https://github.com/duckdb/duckdb) (MIT, last push 24 December 2026 UTC) and [Apache Commons CSV](https://github.com/apache/commons-csv) (Apache-2.0, last push 25 December 2026 UTC). Retain the existing Java 21 panel audit and its Commons CSV reader for the verified manifest format. Apply [DuckDB window functions](https://duckdb.org/docs/stable/sql/functions/window_functions) after grouping versions by code and year. Consecutive years share the same year minus row number. Recompute all four lengths with Python sets over the same rows.

Read [listing dates](https://tushare.pro/document/2?doc_id=25) only from the platform’s pinned local file for the [five-year cohort](research-panel.md). A current reference file cannot recover every historic code or determine an issuer’s filing obligations. Keep the instrument file and receipts private. The code licenses are separate from permission to use the reports or market data.

### Following a delisted security

Checked [AKShare](https://github.com/akfamily/akshare/tree/6772b8db175e81a6f9071624bb85eecf1ad7d4a4) on December 26, 2026. The repository was active, MIT licensed and pushed that day. Its [exchange lists](https://github.com/akfamily/akshare/blob/6772b8db175e81a6f9071624bb85eecf1ad7d4a4/akshare/stock/issue/stock_info.py) can check membership. The [special quotes module](https://github.com/akfamily/akshare/blob/6772b8db175e81a6f9071624bb85eecf1ad7d4a4/akshare/stock/quote/stock_zh_a_special.py) covers the current board. Neither provides a shareholder’s settlement nor a dated chain of entitlements. The code license does not grant data rights.

Keep the existing platform snapshot and [pair the public documents](exit-evidence.md) with the frozen exit audit. Use the [NEEQ review directory](https://www.neeq.com.cn/disclosure/t_delisted_project_list.html) for leads. The [transfer rules](https://www.neeq.com.cn/class_g/200029178.html) took effect on August 28, 2026, after all scheduled dates in this study. Check the rules and transfer calendar in force on each event date before estimating liquidity.

### Reading hard-to-parse statements

For [251 unresolved files](statement-recovery.md) we retained the document receipts and offline comparison from the first benchmark. Java reads the existing [Poppler 26.12.0](https://archlinux.org/packages/extra/x86_64/poppler/) layout format. The system package lists several licenses including GPL. [Tesseract 5.5.6](https://archlinux.org/packages/extra/x86_64/tesseract/) ([Apache 2.0 code](https://github.com/tesseract-ocr/tesseract)) helped locate scanned tables. We do not redistribute the tools, language data, PDFs or extracted pages.

| Project | License · last push (UTC) | Decision |
|---|---|---|
| [Apache PDFBox](https://pdfbox.apache.org/3.0/faq.html) | Apache 2.0 · Dec 26, 2026 | Keep text ordering and missing glyphs as test cases. A new PDF reader would change the input in this comparison. |
| [Tabula Java](https://github.com/tabulapdf/tabula-java) | MIT · Mar 19, 2025 | Consider for ruling lines and cell coordinates when an embedded text layer is available. It cannot establish reporting scope. |
| [Docling PDF](https://github.com/docling-project/docling-pdf) | MIT · Dec 18, 2026 | Earlier 40-file comparison retained. A [full OCR pipeline](https://docling-project.github.io/docling/reference/pipeline_options/) would require a new validation set. |
| [A-Share Financials](https://github.com/alicexl/a-share-financials) | README says MIT, GitHub undetected · Sep 21, 2026 | Reuse earlier results. Keep a parent-column counterexample. |
| [Moqian Fin Lens](https://github.com/zhaoxuejie/moqian-fin-lens) | MIT · Nov 5, 2026 | Reuse the 70 failed reads to form the second queue. Preserve the first benchmark. |

All five repositories were unarchived when checked. See the [original comparison](parser-benchmark.md) for library versions. No claim of a faster reader.

### Reading layouts

The [Gazeta demo](https://gazeta.xocoweb.workers.dev/) illustrates a lead story and a narrower column of shorter notes. The [commercial theme listing](https://astro.build/themes/details/gazeta/) was available on the review date. No theme, fonts or code were purchased or imported. The [Tufte CSS example](https://edwardtufte.github.io/tufte-css/) puts notes next to the text they qualify. The [FT Visual Vocabulary](https://ft-interactive.github.io/visual-vocabulary/) illustrates comparisons on common scales. The new layout uses locally drawn figures, existing aggregate data and native HTML controls.

| Repository | License · last push (UTC) | Decision |
|---|---|---|
| [Tufte CSS](https://github.com/edwardtufte/tufte-css) | MIT · 2026-06-24 | Keep notes adjacent to figures and reflow them on phones. Use existing typefaces for both scripts. |
| [The Pudding starter](https://github.com/the-pudding/svelte-starter) | MIT · 2026-12-16 | Useful for longer data stories. No Svelte build for nine static pages. |
| [FT Visual Vocabulary](https://github.com/ft-interactive/visual-vocabulary) | License undetected by GitHub · 2021-08-18 | Reference only. Source values, interaction and drawing are local. |
| [OWID Grapher](https://github.com/owid/owid-grapher) | GitHub returned NOASSERTION · 2026-12-25 | Revisit for a larger indicator catalogue after checking individual licenses. |

These four repositories were unarchived. Activity dates describe repository pushes, not releases.

### Research tools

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

### US annual filing comparisons

GitHub showed these repositories unarchived on December 26 UTC. Reused the project SEC submissions archive and the international operating measures. The licensed US financial snapshot remains local.

| Project | License · last push | Decision and next check |
|---|---|---|
| [EdgarTools](https://github.com/dgunning/edgartools) | MIT · Dec 25 | Pinned 6.7.0 to parse the same Companyfacts files offline as Java. Check parser APIs and dates on upgrades. Preserve conflicts and missing observations. |
| [Jackson Core](https://github.com/FasterXML/jackson-core) | Apache-2.0 · Dec 26 | Used 2.21.2 on Java 21 for streaming and duplicate key detection. Check new concepts against original filings. |
| [Apache Commons CSV](https://github.com/apache/commons-csv) | Apache-2.0 · Dec 25 | Reused the Java dependency for headers and delimiters. Reconcile all 30 screening combinations with Python. |

The [check record](us-vintages.md) separates parser agreement and historical availability.

### Scheduled exit evidence

On 26 December 2026 we checked the market platform at e952518 for daily and suspension semantics, quant-backtest-engine at b0f476c for execution simulation and quant-factor-observatory at c6bb4a8 for publication ownership. Reused the local price and event receipts. This project does not implement execution or publish returns.

GitHub showed these repositories unarchived. [Alphalens Reloaded](https://github.com/stefan-jansen/alphalens-reloaded/blob/main/src/alphalens/utils.py) supports forward-return diagnostics. [Qlib](https://github.com/microsoft/qlib/blob/main/qlib/backtest/exchange.py) checks suspensions and directional limits. [Zipline Reloaded](https://github.com/stefan-jansen/zipline-reloaded/blob/main/src/zipline/finance/ledger.py) (Apache-2.0, last push Dec 24 UTC) has separate position closure logic. These cannot supply actual individual settlement receipts. Retain original assignments with [two independent readers](exit-evidence.md). Match dates, entitlements and fill rules before any engine integration.

## 27 December 2026 · R3

Reviewed [exchange_calendars](https://github.com/gerrymanoim/exchange_calendars) (Apache-2.0, repository pushed 1 December UTC) and Research Desk E1 cf6922d. Prefer the original version ledger with explicit supplied opens. A maintained calendar library can help cross-check schedules but cannot certify completeness, trading rights or security-level halts. No library or data imported. The new audit uses synthetic observations and does not replace a benchmark.

### First regular open after a release

On 27 December 2026, retained the [frozen US1 index](../artifacts/us1/announcements.csv) at 83425bd and compared the existing announcements audit with [IR receipt verification](event-study.md) on the same 20 entries. Both returned six complete timestamps by the review date and identical minimum, median and maximum lag to two decimals. The second check also verifies bytes and distinguishes an upcoming session from an elapsed one. Research Desk 8f60558 provided the E1 contract. The NASDAQ market identifier matches global-market-research dddef13.

[exchange_calendars 4.13.2](https://pypi.org/project/exchange_calendars/4.13.2/) (Apache-2.0, released 10 March 2026) resolves XNAS to XNYS. We used it only as an offline comparator. All 251 regular opens agreed with an independent 2026 reconstruction from the [Nasdaq schedule](https://www.nasdaq.com/market-activity/stock-market-holiday-schedule). No package dependency was added. Neither calendar establishes single-security availability, data rights or access to earlier document versions.

### 28 December 2026 · Replay inputs

Reviewed [DVC](https://github.com/treeverse/dvc) (Apache-2.0, pushed 25 December UTC) and its [dvc.lock](https://doc.dvc.org/user-guide/project-structure/dvcyaml-files#dvclock-file) separation of parameters and dependency digests. Local comparisons fit the existing Python audit without a pipeline or remote store. Kept the independently checked 251 opens and Research Desk 0e860d4 history export. [Both commands](event-study.md) reproduced the prior fields on identical inputs. A tool license grants no rights to reports, originals or calendars.
