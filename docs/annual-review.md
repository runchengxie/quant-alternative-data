# Annual report review and study register

[简体中文](annual-review.zh-CN.md) · [Backlog](todo.md) · [Annual panel](panel.md)

[27 December 2026 update](filing-review.md) · The broader title check flags possible second versions. It cannot qualify a report for collection. The counts below describe earlier snapshots.

## Coverage check on 2026-12-25

Among 5,373 year-end securities in the FY2024 proxy, 1,879 now have original report candidates. The registry still matches 418 of them. These are title checks only. The archive still contains 1,000 distinct files across years.

| FY2024 status | Previous | Reviewed |
|---|---:|---:|
| No query receipt | 3,456 | 3,456 |
| Code needs review | 6 | 3 |
| No matching report in index | 22 | 15 |
| Version needs review | 386 | 20 |
| Candidate outside registry | 1,085 | 1,461 |
| Candidate in registry | 418 | 418 |

On the same 2,048 page hashes and 2,039 archived queries, 366 version cases, seven title misses and three code cases yielded candidates. Of the remaining 20 version cases, nine have multiple clean titles, eight are ambiguous, two lack a clean title and one has an ordering conflict. Three queries returned another code under the same organization. Keep them separate until dated links are verified.

For authorized offline reproduction, verify page hashes against completion receipts and the requested code, organization and date window against each saved request. Pass decoded pages to [classify_pages](../src/quant_alternative_data/processing/cn_versions.py). Match short names on the same record. A port company's name may contain 港股份有限公司. Keep editions, corrections and conflicting titles distinct. For code discrepancies call `review_codes(pages, code, org_id, year)` per query. Only an exact result clears the code check. Compare candidate announcement IDs with the registry by code and fiscal year. No original or receipt time is inferred from an index match.

Use the 2026-12-02 security master, listed by year-end and not yet delisted, excluding the ten blind codes. The 2011–2025 proxy contains 56,502 security-years including 12,636 in 2011–15. The 2016–25 publication window cannot establish full coverage for those early years or FY2025. These counts do not establish historical eligibility, issuer continuity or filing obligations. Raw inputs stay private. A complete fiscal-year cost study remains open.

## P3 candidate register v1

This is a plan, with no forecast results. First test A1 against next-year revenue growth (next revenue divided by current positive revenue minus one). Compare rolling out-of-sample mean absolute error on identical issuer-years. Use the same prior growth, size, profitability, valuation and momentum controls, then add disclosure count and character length before testing each feature separately. Secondary tests require multiple-testing adjustment.

Use only versions published, received and processed strictly before the cutoff. Keep missing times, incomplete sections, uncertain pairs and zero denominators missing. Changes compare consecutive years with consistent scope. A zero count requires a complete inspected section. Keep the page, units and source version. Match projects by verified identity. Pairs below refer to projects with known stages in both reports.

| ID | Annual feature | Counterexample to inspect |
|---|---|---|
| A1 | Pairs advancing at least one verified stage / pairs | Renaming |
| A2 | Pairs explicitly delayed / pairs | Unchanged wording alone |
| A3 | Pairs with first verified batch delivery / pairs with no prior delivery | Pilot shipments |
| A4 | Explicit terminations / prior active projects with known outcomes | Missing rows |
| A5 | Change in R&D expense / revenue ratio | Capitalization change |
| A6 | Change in R&D staff / total staff ratio | Acquisitions |
| A7 | One minus Jaccard similarity of management discussion character trigrams | Template changes |
| A8 | New distinct risk headings / current distinct risk headings | Reordered headings |
| A9 | Change in top-five customer sales share | Consolidated customers |
| A10 | Change in top-five supplier purchase share | Procurement consolidation |
| A11 | Change in inventory / revenue ratio | Seasonal stocking |
| A12 | Change in operating cash flow / revenue ratio | Payment timing |

Use [processed_snapshot](../src/quant_alternative_data/evaluation/pit_panel.py) for the existing three panel measures with a timezone-aware processed_at. The two-time snapshot is a diagnostic. The twelve candidates still need extraction and testing. Run `python -B -m unittest tests.test_filing_review tests.test_expansion tests.test_pit_panel` from the root. The development set (20 codes, 100 reports), exploration set (30 codes, 90 originals plus three variants) and blind draw (10 codes) share no codes. The first two sets share no URLs or hashes. Tests use no blind labels or PDFs. Historical changes of issuer identity still require separate review.

## R1 registration v1

Start with aggregate workforce disclosures in authorized A-share annual reports. Test whether A6 improves next-year revenue growth forecasts on the fixed exploration cohort. FY2023–25 provides at most one change and subsequent outcome per issuer. Comparable workforce fields and contemporaneous availability have yet to be verified. No job-board data, individual records or restricted text are authorized by this plan.

Use the same baseline and timing rules as P3. Stop at descriptive coverage if permissions or timestamps are missing, if fewer than 24 of 30 firms have comparable paired ratios and an outcome, or if there are fewer than two independent forecast years. The current window therefore cannot support a rolling forecast claim. Do not substitute issuers to pass the threshold.

## Follow-up on the 38 exceptions

The [case register](../artifacts/studies/cn-fy2024-review.csv) records public links separately from the automated counts above. Public document checks found at least one full report for 27 cases. No links were added to the local PDF count. A cover check does not establish the first available version.

- Thirteen full reports and two mapped full reports have a matching issuer and year. Six summary pairs contain both a report and a summary despite similar titles. Compare [Shanghai Electric Power's report](https://static.cninfo.com.cn/finalpage/2025-04-01/1222972839.PDF) with its [summary](https://static.cninfo.com.cn/finalpage/2025-04-01/1222972845.PDF).
- Six cases need version work despite a full report match. Two have before/after update labels. One has two full texts, one has a same-day correction and one has an unchecked second document. The mixed-issuer case links [BBMG](https://static.cninfo.com.cn/finalpage/2025-03-29/1222952393.PDF) and [Jidong Cement](https://static.cninfo.com.cn/finalpage/2025-03-29/1222952374.PDF). Keep the latter out of BBMG's revisions.
- Eleven lack a confirmed full text in this review. Six need an obligation check, two have only statement leads, one has a summary, one has inaccessible links and one has an index match only. Related URLs are comparison evidence, never a fallback version.

The [BSE mapping](https://www.bse.cn/code_mapping/200025792.html) and [effective date](https://www.bse.cn/important_news/200026735.html) support the three recorded code pairs. Use the old code for these FY2024 announcements before October 9, 2025. Preserve the actual code on the document. Do not generalize from the last three digits.

## Offline intake plan

Run `python -B -m src.quant_alternative_data cn-intake-plan "$GAPS" "$STOCKS"` with a CSV containing year, code and status and the saved CNINFO stockList JSON. Keep stdout outside Git. The command makes no requests. It expects the original review status per code for FY2024 and window_incomplete for FY2025. It rejects duplicate years and withholds blind codes and associated organizations, shared IDs, ambiguous records and other categories.

Of 3,456 unqueried FY2024 codes, 3,455 have a unique A-share lookup. The directory lists 689009 as a depositary receipt. Keep it separate pending a scope decision. Of 5,460 FY2025 codes, 5,459 have a lookup. The overlap of 3,440 plus nine additional exception follow-ups leaves 5,483 distinct queries. Use the 2016 start for missing history and 2026 for follow-up. Supply a closed end date at collection time and retain partial-window status until later filings and revisions are checked.
