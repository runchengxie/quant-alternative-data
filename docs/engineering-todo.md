# Engineering backlog

[简体中文](engineering-todo.zh-CN.md) · [Strategy backlog](todo.md) · [Reuse log](reuse.md)

Track code, data quality, ingestion, tests and site maintenance here. Start with archive verification. Link to investment tests in the strategy backlog. These tasks grant no collection or deployment permissions.

## Next steps (30 December 2026 UTC)

- [ ] **Verify the archive.** Check the device and pinned registry before [resuming by range](java-audit.md). The first 6,272 of 12,642 originals passed. Resume the remaining 6,370 at record 6,273 only if the registry and order match. Stop on new errors. P0–P2 still cover historical market completeness.
- [ ] **Obtain one real event history from Research Desk.** Test a complete export with authorized news, video and procurement evidence. Include syndication, corrections and counterevidence. Document missing fields, reproduce the sample as of each observation date and retain reasons for exclusions.
- [ ] **Reduce duplicate development.** Compare tools with existing readers on identical inputs. Record what to keep, replace or stop extending, including rights, maintenance cost and rollback. Require independent replication before moving to returns and costs.

## Market-wide A-share research and daily updates

These are targets. Measure coverage by fiscal year and test signals by availability date. Use the P0 gap report to budget collection and compute.

- [ ] P0 Inventory existing storage, market data and filing archives. Check security histories, calendars, prices, adjustments, filing indexes and originals. List rights, owners, gaps, duplicates, free space and incremental costs by source and year. Estimate total costs from one measured fiscal year.
- [ ] P1 Reconstruct issuers required to file each year. Start with FY2016–2025, add FY2011–2015 for fifteen years and assess FY2010 separately. Use historical listing status and reporting duties, including delisted firms, renamings, code changes and multiple listings. Report expected, acquired, parseable and missing issuer counts and rates by year, exchange and industry. Flag unknown denominators. Use the [two top-800 pools](universe.md) only as comparisons.
- [ ] P2 Archive and parse reports. Keep checksums, pages, corrections and withdrawals by issuer, fiscal year, filing and version. Record publication, first observation and processing completion with time zones. Replay only versions meeting all three conditions before cutoff. Use backfills descriptively or from actual availability onward. Sample across years and layouts, reporting table location, field extraction and year-to-year matching errors separately.

See [strategy](todo.md) for P3 and P4.

- [ ] P5 Validate daily operation. Agree on versions, fields, owners and acceptance commands with market data, factor evaluation, backtest and daily report projects. Trial incremental runs each trading day and log delays, missing records and parsing failures. Test duplicate imports, corrections, recovery and alerts. Reconcile incremental runs with full rebuilds and prevent stale output from appearing current.
- [ ] P6 Expand sources and markets. Add interim and quarterly reports, event filings, earnings calls, investor Q&A and site visits. Follow R1–R7 for patents, hiring, tenders and social media. Verify historical subsidiary links. Under the six-market plan assess 15–20 years for the US and ten each for Hong Kong, Japan and Korea. Continue Taiwan intake. Report actual start dates, rights and gaps per market.

## Which annual reports support a valid comparison?

- [x] [Test the R&D screen](rd-screen.md) on the 12,642-file inventory after verifying exclusions and filing versions. Count coverage and failures by exchange, industry and year. [Switch headings](rd-screen.html#en). Among 5,249 matches in FY2021–25 outside the pilot issuers, only nine came from Shanghai. Keep registration checks separate from stock codes.
- [x] Freeze the 69-report draw of hits and misses (15,210 pages), keep the 100 pilot reports separate and test the weighted scorer on synthetic labels.
- [x] [Read the same 69 PDFs by grid position](rd-screen.md). Eleven of 21 selected reports and eight of 48 others produced a project row. Check all 1,259 image pages from six separate blank layouts. Keep both diagnostics out of the review sheet.
- [ ] Adjudicate every sampled page. Report weighted document precision and recall with simultaneous intervals. Check page locations and transcriptions against the images. Confirm legal identity where registration evidence is incomplete.
- [x] [Review 950 A-share codes](revenue-pairs.md). One code had multiple versions and 170 pairs lacked a joint reading. Of 779 numeric pairs, 31 changed. Twelve differences remained in 263 pairs after reference and other checks. [Replay Wannianqing](reading.html?compare=000789#en).
- [x] [Re-read 1,764 reports](revenue-continuations.md) with a second PDF engine. Join 93 of 102 split tables. Recover 84 pairs, including five differences. [Switch samples and reference dates](reading.html?compare=000789&pages=joined&record=dated#en). Keep the first pass unchanged.
- [x] [Recheck the remaining 86 pairs](revenue-periods.md). Recover 2 of 19 with two missing rows, 12 of 13 with unconfirmed years and 8 of 10 involving page breaks. [Compare 873 explicit pairs with all 885](reading.html?compare=000789&pages=annual#en).
- [ ] Of the 64 remaining pairs, 23 have one reading and 41 have none. Have another reader examine accepted and blocked samples. Confirm issuer continuity, consolidation scope, restatement notes and timing before comparing growth.
- [ ] Repeat one market at a time for Hong Kong, the US, Japan and Korea after checking access rights and local filing definitions. Track eligible issuer-years, revisions and missing receipts by market across the planned ten years before extending to fifteen. Reconcile resumed runs against uninterrupted manifests. Keep unobserved filings out of historical tests.

### 29 Dec 2026 UTC

- [x] Check all [3,652 EDINET lists](jp-ledger.md) against their receipts. Compare [two decision times](jp-ledger.html#en) on the 1,279 June 30 filings. Reconcile 30,694 timing records and the 99 archived packages.
- [x] Trace the two ambiguous links to conflicting period starts on originals outside the sample. [Rank reports for review](jp-reviews.md). Over 2021–25, history helped. Adding a week of slippage showed little benefit.
- [ ] For Japan, check earnings announcements and actual availability separately. Compare original and corrected amounts. Check whether the [review list](jp-reviews.html#en) also helps find numerical changes using a new independent sample. The pilot only covers early 2017 filings. Revisit rights, historical directory coverage and bulk tools before expanding it.
- [x] [Verify the earlier years](research-panel.md) against the 27 Dec archive. The 1,184 additional PDFs complete FY2016–25 histories for 299 stock codes.

### 28 Dec 2026 UTC

- [x] Reconcile daily TWSE archive digests, members and receipt times by Taipei date with the [offline check](panel.md). Keep the missing December 28 issue date visible. A later historical match cannot replace a missing daily receipt. [Synthetic cases](../tests/test_tw_audit.py) include equal counts with different members and encoded titles.
- [ ] A diagnostic replay of the mainland annual filing audit completed. Review ambiguous versions, unmapped filings and empty responses separately against originals. Preserve exclusions and require both version and availability time for point-in-time use. See the [market queue](market-queue.md).

- [x] Check annual assets from paired SEC snapshots and separate [private queues by evidence type](market-queue.md).
- [ ] Review remaining A-share versions and confirm issuer links for Hong Kong and Japan before expanding the study.

- [x] Add a [bounded SEC CompanyFacts downloader and local alerts](sec-batch.md). Keep denials and rate limits out of automatic retries.
- [ ] Check accession, reporting period and unit coverage before admitting additional ten-year samples to research.

- [x] [Replayed all 11,457 discussion records](discussion.md). Reproduced 120 existing matches in 125 pilot pairs. Checked 174 other pairs (135 comparable) and both headings in the [first 18 pairs](discussion.html?code=002736#en). Keep 2021 missing under the original rule.
- [x] Reopened the [two FY2020 timeouts](discussion.md) with the original section rule. Both titles fall outside it. No change to the 6,311 comparable pairs.
- [ ] Obtain a second reading of the 18 pairs. Review digit masking, changed section scope and ambiguous boundaries. Require fresh validation before changing the rule.

- [x] Verified the [four original schedules](exit-evidence.md) and distinguished [Yihua’s two dates](exits.html?notice=600978#en). Three of six announced starts came after the original observation.

- [x] Replayed the 251 filings and rechecked all 47 where only the total matched. [Four more operating revenue lines matched](statement-recovery.md), bringing the total to 196 of 243. Compare [two annual originals](reading.html?code=600816#en) and [three pairs of reporting vintages](reading.html?compare=002567#en).
- [x] [Checked all 109 open entries](reading.html?code=000090#en) in 28 reports. Another 75 matched on amount and date. An unclear scope still affects 33 and a heading conflicts with the content in one.
- [ ] Verify those page readings independently. Check the 43 total-only filings, three unlabelled revenue scopes and one date conflict independently. The reason for the presentation change at 002567 and the eliminations at 000785 remain open.

### 27 Dec 2026 UTC

- [x] [Checked filing dates](filing-review.md) for 5,383 original candidates, traced seven transfer codes and recovered one incomplete file. Replayed 5,459 queries and 2,787 earlier gaps. Compare the [quarterly correction](coverage.html?code=000926#en).
- [x] [Reconcile filings and study samples](archive-review.md). Rechecked 5,096 announcements and 2,783 early gaps. Matched 53 suspension days by prior code. Added Java inventory checks and Python missing-exit stress tests.
- [x] [Freeze 174 pairs for the A7 check](discussion.md). Added resumable local extraction, Java section checks and a second calculation with digits masked.
- [ ] Resolve the 78 version or issuer reviews, including one archived file. Separate transfer-board obligations by date. Verify bulk access terms before restarting.
- [x] Compared the 125 pilot pairs and replayed the 174 selected pairs. [Results and failure reasons](discussion.md) include all 18 page checks.

- [x] [Audited the timing](event-study.md) of 20 releases by ten US semiconductor companies. Six releases have complete times and verified originals. None was usable from this archive by the first open after publication.
- [x] Article contents preserve the language. Printing pauses the industry timeline and keeps method links.

### 26 Dec 2026 UTC

- [x] The [issue](issue.html#en) shares the front-page US sample. Added method notes to articles. See [layout and checks](layout.md).
- [x] [Research home](index.html#en) supports search by company, ticker, industry and topic. The 3D preview and [network](galaxy.html#en) use the same annual disclosures. The [R&D pilot](projects.html#en) remains available separately.
- [x] [The front page](index.html#en) compares the same 185 issuers by fiscal year. The [directory](index.html?view=library#en) lists all topics. [Project search](projects.html?project=actuator#en) opens the selected project. See [layout checks](layout.md) and [design sources](reuse.md).
- [x] [US filing dates](us-vintages.md) checked with Java and EdgarTools for 191 issuers, with 186 in the primary study and 185 in the matched comparison. Independently reproduced 54 correlation pairs. [Change the year](vintages.html#en).
- [x] [Missing exits](exit-evidence.md) replayed 18,326 original assignments. All 176 distinct gaps have dated evidence. [Explore dates](exits.html#en).
- [x] The [notice directory](exits.html?notice=600747#en) covers 61 companies. Java and Python agree on dates and coverage. Seven main documents appeared later than the relevant exit. The 55 board codes only identify securities.
- [ ] Seek the first schedules for the other 49 board codes. Verify actual distributions, successor shares, historical trading calendars, eligibility and liquidity. Keep the conflicting Huaye dates.
- [ ] Check original documents and historical US membership and industries. Build a historical HK universe with peers. Freeze market-specific holdouts and stop rules before further tests. No signal or portfolio release.
- [x] Completed 10,000 distinct originals, 5,483 index queries and [coverage counts](research-panel.md). Of 5,459 FY2025 queries, 287 were held, 5,096 eligible and 76 unresolved. Follow-up paused at 1,456 of 5,096 after three incomplete HTTP 200 transfers.
- [x] Rechecked [11,457 originals](research-panel.md) with the Java auditor at 7cd6fd2. DuckDB and Python agreed on all four run lengths. FY2021–25 coverage rose from 263 to 811 codes. No code spans a [full decade](coverage.html?span=10#en).
- [ ] Verify 659 earlier listings against the original documents and code changes. Review the 63 cases without any matching actual date. Include past delistings separately and retain unknowns.
- [ ] Keep bulk collection paused. Of 3,638 absent originals from the initial plan, 3,637 pass the new screen. Reuse verified files, throttle one worker and stop on refusal.
- [x] Finished 1,894 [statement checks](parser-benchmark.md) at `6da5090`.
- [x] Checked both filings for seven revenue differences. Added playback and year scrubbing.
- [x] Reconciled the two bases for 002567 and quantified the residual for 000785. Highlight annual graph changes and link prior sources.
- [x] [Rechecked 251 reports](statement-recovery.md) in groups of 62, 181 and eight on the 045a9a6 baseline. Of 243 revenue gaps, 179 matched via Java, 13 more on direct inspection. [Compare three original pages](reading.html#en). No backfill.
- [x] [Industry reports](x1.md) extend the 4c5b78d baseline to FY2020–25. Of 78 verified pages, 75 support 458 annual observations and three give context. NetworkX reproduced all 115 directed pairs. [Java and Poppler](java-audit.md) found all selected labels. Manual selection preserves coverage gaps.
- [ ] Independently review passages and aliases. FY2025 covers five of 16 issuers. Check sources and access terms before filling the other 11 gaps.

Inventory A-share annual reports first. Continue earnings Q&A and R&D milestones as auditable pilots. Pick one market, source and target per experiment. Follow the [CN1 strategy checklist](todo.md) for independent validation of A-share R&D extraction. The original 100 filings remain development data.

[Six-market coverage and expansion](markets.md) · [Ten-year universe and filing intake](universe.md)

See the [expanded scan](research-panel.md). The 450-receipt plan is active. The 1,900-file snapshot produced 879 revenue candidates. The 300503 discrepancy matches the correction table. Review outstanding layouts and new relationships next.

## Task tracking and status on 2026-12-25
[Coverage and evidence](research-panel.md) · The 1,300-file checkpoint adds a replayable registry comparison and a development-only forecast diagnostic. Keep timing and independent validation open.

Reproduced the fixed-budget simulation, fiscal-year queries, code exclusion and US receipt gaps. Review five version cases and two misses excluded from the queue. Map source-year filtering is available. Independent review remains open.

Reconcile the filing universe and missing versions first. The early checkpoint had 1,000 distinct hashes across 468 security codes and 997 issuer-years. Of 388 new pairs, 387 yielded text directly in both years. One report received a separate OCR pass for search and still needs error checking. See [screening notes](x1.md). Complete the 2026 publication window for FY2025 and reconcile missing filings, revisions and costs. The historical pool cannot serve as a market denominator.

[Review of 38 cases](annual-review.md) found full texts for 27, including six with unresolved versions. Eleven lack verified full texts. Three code changes have exchange evidence. The combined plan contains 5,483 queries, excluding a depositary receipt. Receipts, filing obligations and full-year costs remain open.
