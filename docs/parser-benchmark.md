# Which annual report parser should we reuse?

[简体中文](parser-benchmark.zh-CN.md) · [Research panel](research-panel.md) · [Engineering backlog](engineering-todo.md)

[Second pass on 251 filings](statement-recovery.md) · [Compare the original rows](reading.html#en). Of the original 243 gaps, 196 matched on operating revenue and date, including four found in a second check of components. Only total operating revenue matched for 43. Four remain open. The counts below preserve the original benchmark.

## Completed statement checks (26 Dec 2026 UTC)

The fixed 1,894 reports completed at `6da5090`. Amount and actual announcement date agreed for 1,660 net profits, 1,563 R&D expenses, 1,721 assets, 1,721 liabilities and 1,720 operating cash flows. Each denominator includes 70 reader failures. Agreement does not constitute independent audit. In the separate first 10,000 files, 4,616 of 4,677 revenue candidates matched on amount and actual announcement date.

## Seven comparative revenue differences

We verified both original hashes in the 10,000-file snapshot. Amounts link to the source pages. Differences in CNY equal the later comparative less the original. Two comparative tables display units of CNY 10,000 to two decimals, a precision of CNY 100. Keep both versions and never backfill later comparatives into earlier observations.

| Code | FY | Original | Later comparative | Difference | Review |
|---|---|---:|---:|---:|---|
| 002196 | 2020 | [1,142,570,026.69](https://static.cninfo.com.cn/finalpage/2021-04-30/1209869410.PDF#page=6) | [1,142,656,149.74](https://static.cninfo.com.cn/finalpage/2022-04-15/1212924995.PDF#page=7) | +86,123.05 | [Common control. Difference matches the acquired entity’s comparative revenue](https://static.cninfo.com.cn/finalpage/2022-04-15/1212924995.PDF#page=221) |
| 300503 | 2021 | [1,139,981,967.55](https://static.cninfo.com.cn/finalpage/2022-04-22/1213019939.PDF#page=10) | [1,140,288,026.30](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=9) | +306,058.75 | [Exact correction in the prior-period error table](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=96) |
| 300442 | 2021 | [691,645,162.55](https://static.cninfo.com.cn/finalpage/2022-04-27/1213138841.PDF#page=11) | [2,047,187,400.62](https://static.cninfo.com.cn/finalpage/2023-04-22/1216525921.PDF#page=8) | +1,355,542,238.07 | [Reverse acquisition. Consolidation basis changed](https://static.cninfo.com.cn/finalpage/2023-04-22/1216525921.PDF#page=165) |
| 000785 | 2020 | [8,992,909,458.68](https://static.cninfo.com.cn/finalpage/2021-04-29/1209855196.PDF#page=7) | [9,021,862,071.20](https://static.cninfo.com.cn/finalpage/2022-04-22/1213028572.PDF#page=9) | +28,952,612.52 | [Common-control transactions. Reconcile eliminations](https://static.cninfo.com.cn/finalpage/2022-04-22/1213028572.PDF#page=211) |
| 002567 | 2020 | [18,513,676,056.52](https://static.cninfo.com.cn/finalpage/2021-04-02/1209626148.PDF#page=9) | [18,526,853,339.68](https://static.cninfo.com.cn/finalpage/2022-04-29/1213212330.PDF#page=7) | +13,177,283.16 | Later comparative matches original total operating revenue |
| 688180 | 2020 | [1,594,896,563.71](https://static.cninfo.com.cn/finalpage/2021-03-31/1209496730.PDF#page=8) | [1,594,896,600.00](https://static.cninfo.com.cn/finalpage/2022-04-01/1212767061.PDF#page=8) | +36.29 | Consistent with rounding to CNY 100 |
| 300750 | 2020 | [50,319,487,697.20](https://static.cninfo.com.cn/finalpage/2021-04-28/1209834834.PDF#page=6) | [50,319,487,700.00](https://static.cninfo.com.cn/finalpage/2022-04-22/1213027750.PDF#page=8) | +2.80 | Consistent with rounding to CNY 100 |

For 002567, [original page 122](https://static.cninfo.com.cn/finalpage/2021-04-02/1209626148.PDF#page=122) separates total operating revenue and operating revenue by CNY 13,177,283.16. Both comparatives on [next year’s page 143](https://static.cninfo.com.cn/finalpage/2022-04-29/1213212330.PDF#page=143) match the original total. [Original page 216](https://static.cninfo.com.cn/finalpage/2021-04-02/1209626148.PDF#page=216) and [next year’s page 243](https://static.cninfo.com.cn/finalpage/2022-04-29/1213212330.PDF#page=243) locate the entire difference in main operations. Other operations agree. The difference equals the original premiums earned. The two cost notes also differ by CNY 11,294,540.32, entirely in main operations. The FY2020 income statement already showed CNY 16,046,487,758.78 in operating costs, but its note showed CNY 16,035,193,218.46. The later comparative note agrees with the original income statement. We cannot attribute the cost difference to insurance from this evidence.

[Compare the first nine months of 2021](reading.html?compare=002567-9m#en). [2021 Q3, p. 14](https://static.cninfo.com.cn/finalpage/2021-10-28/1211401758.PDF#page=14) shows CNY 16,255,337,388.56 of operating revenue plus CNY 9,043,989.22 of premiums earned. [2022 Q3, p. 6](https://static.cninfo.com.cn/finalpage/2022-10-31/1214963678.PDF#page=6) reports CNY 16,264,381,377.78 for both the total and operating revenue for those same nine months. The premium cell is blank. [The annual comparison](reading.html?compare=002567#en) shows the same pattern. The reason remains unconfirmed.

[Compare Easyhome’s FY2020 revenue](reading.html?compare=000785#en) in the [original note, p. 168](https://static.cninfo.com.cn/finalpage/2021-04-29/1209855196.PDF#page=168) and [later note, pp. 197–199](https://static.cninfo.com.cn/finalpage/2022-04-22/1213028572.PDF#page=197). Leasing and management rose by CNY 20,920,282.45 and the other activities line by CNY 8,032,330.07. The corresponding cost changes were CNY 3,052,549.97 and CNY 7,426,820.99. They sum to the full difference in costs, CNY 10,479,370.96.

For 000785, page 211 lists two comparative revenues totaling CNY 38,815,199.57 and one blank. The sum exceeds the comparative increase by CNY 9,862,587.05. The [acquisition disclosure, pp. 10–12](https://static.cninfo.com.cn/finalpage/2021-10-23/1211363365.PDF#page=10) gives the same two revenues rounded to the nearest CNY 100. Its related-party disclosures for the two companies explicitly exclude Easyhome. They cannot establish the eliminations.

Matching the fixed sample by hash gives 251 distinct cases. We reviewed the 62 shared by the 70 statement failures and 243 unresolved revenue cases first, then the 181 revenue-only cases and eight statement failures with local revenue candidates.

25 December 2026. Keep the fast local summary check. Test two independent statement readers on the unresolved files and review their agreements against the consolidated statement. Keep the original document, version and observation time. No external result replaces a reported value automatically.

## Forty checked reports

We compared current-year revenue, in CNY, to the printed annual figures at their displayed precision. This is an exploratory check after seeing outputs, not a blinded evaluation. The fixed sample contains four FY2021–22 examples from 002249 and 300503 and the first 18 remaining SHA-256 values in each of two groups (local candidate and unresolved). Six multiple-file records were excluded before sampling from 1,900. The 40 intentionally overrepresent failure cases.

| Reader | Returned | Matched | Cited a page | Median seconds per file | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Local summary | 22 | 22 | 22 | 0.060 | 42 |
| Docling Parse with local rules | 22 | 22 | 22 | 1.176 | 464 |
| A-Share Financials | 40 | 39 | 0 | 0.600 | 185 |
| Moqian Fin Lens | 33 | 31 | 33 | 2.839 | 329 |

A page number is not proof that an amount or a unit is correct. We found revenue rows on all 33 cited Moqian pages, which differ from summary pages. Three other filings failed statement location and four returned no value. A-Share Financials supplies no page through this API. Its 40 results cannot be accepted unattended.

For misses only, require both external values to agree exactly, a positive amount, a Moqian page and the revenue field rather than a total-revenue fallback. This produces 11 leads on the 40, all matching the displayed amounts, with seven unresolved. The rule was chosen on these same examples. Report later batches separately. A match between engines alone cannot establish accuracy.

In the next 50, the local rule returned 30 and the combination added 16 leads. All 16 reconciled to the printed current-year amounts and units. Four remain unresolved. Review was not blinded.

## What broke

- [002673 FY2024 p. 20](https://static.cninfo.com.cn/finalpage/2025-04-24/1223244113.PDF#page=20) gives both consolidated and parent figures. A-Share Financials selected the parent value.
- [300503 FY2022 p. 138](https://static.cninfo.com.cn/finalpage/2023-04-28/1216659965.PDF#page=138) states yuan. The tested Moqian adapter returned 10,000 times the displayed value. [002958 FY2024 p. 129](https://static.cninfo.com.cn/finalpage/2025-04-25/1223278983.PDF#page=129) states thousands of yuan. Its result was 1,000 times too small.
- [688538 FY2024 p. 7](https://static.cninfo.com.cn/finalpage/2025-03-29/1222950423.PDF#page=7) uses ten-thousand yuan with two decimals. Compare at CNY 100 precision. Avoid treating rounding as a revision.
- [AKShare](https://github.com/akfamily/akshare) 1.20.95 was a separate, rate-limited research check of Eastmoney annual profit statements, two public codes and five fiscal years each. All five 002249 revenues reconciled. For 300503, later figures differ from original reports. [FY2023 pp. 9–10](https://static.cninfo.com.cn/finalpage/2024-04-29/1219872804.PDF#page=9) shows the revised comparisons. Keep retrieval times and check source terms before any further use.

## Boundaries and reproduction

Use [the adapters](../src/quant_alternative_data/evaluation/benchmarks) on Linux. Tested with Python 3.14.10 and Poppler 26.12.0. The [A-share checkout](https://github.com/alicexl/a-share-financials/tree/d4b8e083957d1d4c0ee27ed0fdae650f9bb60784) describes MIT in its README. Verify terms including PyMuPDF 2.3 before integration. [Moqian](https://github.com/zhaoxuejie/moqian-fin-lens/tree/fb65c0ca2934401c9ba45205c18f21da43646d2b) is MIT, tested with pypdfium2 5.16.0 and pdfplumber 0.11.11. [Docling Parse](https://github.com/docling-project/docling-parse) 7.29.1 groups fragments within two coordinate units before applying the project rules. Feeding raw fragments returned only one candidate. Neither the full neural table model nor OCR was tested.

Different work is timed. Local and Docling read the first 20 pages. A-Share Financials parses the full filing. Moqian builds the dashboard filing. Three fresh-worker runs of the first four PDFs took 0.26/0.23/0.25, 10.14/7.44/7.12, 5.46/3.49/3.56 and 19.99/17.57/18.31 seconds in table order. Times include lazy imports but exclude staging and archive reads. Peak is the larger worker or child high-water RSS. Four low-priority jobs shared four CPUs with collection. These measurements are workload-specific.

Use a new private experiment folder R on the archive disk. Set H to the archive, Q to the frozen registry and extended scan folder, and PYTHONPATH to the source checkout. Export all four. Copy the benchmark scripts into R. Put the pinned checkouts there under their repository names, with dependencies in env (system Python venv) and the local revenue function and its standard imports in local_rules.py. The sandbox needs bubblewrap and the tested Linux /usr layout. It sees only the runtime, adapter and candidate source, with network isolated and one verified PDF streamed at a time. Do not run a third-party server. Run bash batch.sh separately for local, ashare, moqian and docling from R. STOP in R stops at a batch boundary.

Record the manually checked pilot in R/checked.txt in sample order, one line per file with space-separated code, year, PDF page, CNY amount and optional CNY precision (default 0.01). Run from the checkout:

```sh
python -m src.quant_alternative_data parser-benchmark "$Q" "$R"
```

Only completed chunks count. The common prefix must match file hashes in order. The remaining 1,854 have no manual reference. Their exact-cent differences against the local scan include rounding. The private status file can be refreshed by the bounded finish.sh helper. No automatic publication.

## Cross-check current revenue with Tushare

Validate the private observation with quant-market-data-platform's `verify_observation` (2026-11-21 snapshot, platform e952518). Filter all nonempty income shards by six-digit sample code and December 31 fiscal year end. Keep every version and exchange suffix. Export ts_code, ann_date, f_ann_date, end_date, report_type, update_flag, revenue and total_revenue from the [income statement](https://tushare.pro/document/2?doc_id=33) unchanged to private CSV. Retain the snapshot reference and export time outside Git.

```sh
python -m src.quant_alternative_data income-check "$Q" "$R" "$R/income.csv" --precision "$R/precision.csv"
```

Omit the optional argument initially. After checking the summary pages, record sha256,page,step in CSV. For two decimals in thousands or ten thousands, use 10 or 100 CNY respectively. Rounding flags apply only to local summaries. Six of 1,900 files with multiple versions stay excluded. candidates covers the fixed scan. common_tools and leads cover chunks finished by all four tools.

Compare CNY to cents. type1 and type5 mean a match on the consolidated or pre-adjustment statement alone, both means both support the value, and comparative_only matches only a later comparative. Flags can overlap. Check PDF URL dates against announcement and actual announcement dates on matching rows, update flags and conflicting consolidated amounts separately. Dates do not establish tradable timestamps. Ambiguous exchange suffixes block comparison. rounded and total_only remain in different.

Of 879 local candidates, 863 matched on amount and actual announcement date and another 15 matched at displayed precision. [Livzon page 13](https://static.cninfo.com.cn/finalpage/2022-03-29/1212709566.PDF#page=13) uses thousands. The remaining [Aisidi summary on page 8](https://static.cninfo.com.cn/finalpage/2025-04-22/1223187822.PDF#page=8) explicitly uses [total operating revenue on page 84](https://static.cninfo.com.cn/finalpage/2025-04-22/1223187822.PDF#page=84). Preserve that definition without substitution. These results measure agreement only.

In the first 290 reports, 116 of 117 additional leads agreed on amount and actual announcement date. In the remaining case, the consolidated amount wraps on [Guolian page 94](https://static.cninfo.com.cn/finalpage/2024-04-29/1219891507.PDF#page=94). Both readers returned the [parent amount on page 96](https://static.cninfo.com.cn/finalpage/2024-04-29/1219891507.PDF#page=96). Check the [summary on page 11](https://static.cninfo.com.cn/finalpage/2024-04-29/1219891507.PDF#page=11). review_leads lists amount or actual date discrepancies, conflicting consolidated amounts and pre-adjustment matches. Verify reader page hints. Keep the output private and review even unflagged leads before use.

## All 1,894 filings and the three statements

On 2026-12-25 both checksum lists passed for the completed run checked with `5c26d74`. Beyond the 879 local candidates, 772 leads surfaced and 243 reports still need parsing or review. Of the leads, 770 matched on amount and actual announcement date. Guolian had the wrong amount. [Create Century FY2021](https://static.cninfo.com.cn/finalpage/2022-03-07/1212522867.PDF#page=110) matched on amount but its URL date of 2022-03-07 differs from the original disclosure record dated 2022-02-19. Review the revision chain before inferring availability. Even matching records can have multiple versions.

Reuse the same filings and Moqian environment in a separate private folder S. Run `bash batch.sh statements` with the same Q, H and PYTHONPATH. Export three CSVs as above, keeping the first six identity and revision fields. Add n_income (including minority interests) and rd_exp (R&D expense) to income.csv, total_assets and total_liab to balancesheet.csv and n_cashflow_act to cashflow.csv. Separate missing values from zero. R&D expense alone cannot measure total R&D investment.

```sh
python -m src.quant_alternative_data statement-check "$Q" "$S"
```

In the first 40 filings, 31 net profit, 31 R&D expense, 34 asset, 34 liability and 35 operating cash flow amounts matched at the actual announcement date. Of 200 fields, 8 differed and 12 were missing. Three statement location failures affected 15 fields. The review list also includes missing pages, conflicting consolidated values and pre-adjustment matches. Count only complete batches. Keep output and review lists private.
