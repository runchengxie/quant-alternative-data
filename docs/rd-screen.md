# Who gets through an R&D screen?

[简体中文](rd-screen.zh-CN.md) · [Interactive comparison](rd-screen.html#en) · [100-report pilot](pilot.md) · [Coverage](research-panel.md)

Shenzhen accounts for 5,240 of 5,249 matches in FY2021–25. Filtering first on a heading would largely choose the exchange before a researcher even ranked projects. Treat a missing table as unknown. Test project milestones separately from [spending and future sales](decade.html?study=rd#en).

On a fixed [FY2024 list](rd-selection.html?year=2024#en), requiring a heading changed 110 of 221 picks. [See how we held the scores fixed](rd-selection.md).

## Same question, different headings

The [2021 Chinese reporting standard](https://www.csrc.gov.cn/csrc/c101864/c6df1268b5b294448bdec7e010d880a01/content.shtml) asks firms to discuss the purpose, progress and objectives of major R&D projects. The [2025 revision](https://www.csrc.gov.cn/csrc/c101954/c7547588/content.shtml) retains that subject. These provisions do not tell us which words will sit next to each other in extracted text. We make no finding about compliance or why a company chose a layout.

| FY2021–25 reports outside the pilot issuers | Readable | Expense label | Exact heading | Original rule | Either format |
|---|---:|---:|---:|---:|---:|
| Shenzhen · 00 | 4,329 | 4,221 | 2,674 | 3,670 | 3,670 |
| ChiNext · 30 | 1,644 | 1,644 | 1,135 | 1,570 | 1,570 |
| Shanghai · 60 | 3,159 | 2,929 | 3 | 9 | 9 |
| STAR · 68 | 531 | 531 | 0 | 0 | 70 |

All 531 STAR reports contained the expense label. The second format added 70 possible tables. A table may contain no projects. A company can describe its projects in text. The archive contains only 87 readable Shanghai reports in FY2025 outside pilot issuers, compared with 938 in FY2024. Use the yearly denominators.

* Hold industry and fiscal year fixed. Require at least five reports on each exchange in the same industry and year. Give each of 127 cells equal weight. The original rule found 87.6% in Shenzhen and zero in Shanghai. Searching both formats changes Shanghai to 3.6%. This covers 1,512 and 1,216 reports respectively. Each report needs exactly one active SW2021 level-three assignment on December 31, start inclusive and end exclusive, matched by stock code and exchange. The reconstructed history covers 333 industries. Keep 98 unmatched files out of this comparison only.
* Hold the stock codes fixed. Among 806 Shenzhen codes readable in both FY2020 and FY2021, the original rule went from zero to 682 matches. Among 658 Shanghai codes it went from zero to one. Requiring the same valid corporate registration reduces those cohorts to 61 and 17 codes, with zero to 42 and zero to zero matches. We use the [first 25 pages](../src/quant_alternative_data/evaluation/revenue_rows.py), require that the stock code appears and reject conflicting tickers, invalid numbers and multiple registrations. Only 3,714 of 12,628 readable files provided usable registration evidence. A stock code can survive changes in the underlying business.
* Hold a five-year window fixed. In Shenzhen, 567 of 702 other codes with complete FY2021–25 reports passed the original screen every year. That becomes 39 of 59 with an unchanged registration. In Shanghai none of 87 passed all five years and only one code had full registration evidence. The pilot had 95 hits in 100 reports. An unbroken five-year record is a tougher condition than passing once.

## What the readers checked

We recorded the [rules and fingerprints](../artifacts/studies/rd-coverage.json) on 29 December 2026 UTC. We had seen the pilot and earlier archive studies. This is an exploratory test of selection on a convenience archive. The original [CN1 protocol](cn1.md) and its ten reserved issuers are separate. Verify the reservation before opening any report.

Of 12,642 distinct PDF hashes, three code-year keys had two versions each. Keep all six apart. On the other 12,636 files retain the original hash, announcement, code, fiscal year and collection batch. The 20 pilot codes also supplied 62 reports outside their 100 pilot files. Removing both sets leaves 12,474 reports. Six layouts were blank and two timed out. One readable report under 1,000 non-space characters stays in the sample. All six blank PDFs contained images of at least 500 pixels per side on all 1,259 pages and also yielded no PDFium text. A separate read with a 180-second limit recovered both timeouts. Neither produced a match. The primary screen and draw still use the first pass.

[Java](../src/java/src/main/java/filings/cn/RdHeadings.java) and [Python](../src/quant_alternative_data/evaluation/rd_text.py) agreed on 12,634 extracted layouts including the six empty ones. They share Poppler text. The comparison checks the wording and physical page numbers. It cannot verify extraction quality.

1. Remove whitespace. Count the literal expense label `研发费用` even on a blank line. Look separately for the exact sequence `主要研发项目名称项目目的项目进展`. This historical test may cross page breaks.
2. The original rule also accepts a page with `项目目的` or `研发目的`, with both `主要研发` and `拟达到` inside a window extending 40 characters on each side. The two rules found 73 and 93 of the pilot reports, with 95 distinct hits.
3. Keep those hits and separately test an alternative suggested by [page 47 of a STAR report](https://www.sse.com.cn/disclosure/listedinfo/announcement/c/new/2024-04-27/688271_20240427_OSWY.pdf#page=47). On the same page, look for `技术水平`, `具体应用前景` and either `进展` or `阶段性成果` in the 120 characters following `项目名称`. Count a report once. Across all years, the original screen found 5,249 of 12,466 readable reports and the broader one found 5,329. Excluding the example issuer leaves 5,249 and 5,327 in 12,463. The spending label occurred in 11,723. Even the broader rule missed 6,398 of those reports.

## Review design

Draw up to 12 reports per exchange, period (FY2015–20 or FY2021–25) and original result. Sort by SHA-256 of the ASCII seed `filing-atlas-rd-v1`, one LF and the lowercase PDF hash, taking the lowest values without replacement. All four negative cells contribute 12 each. No earlier reports passed. The later positives contribute 12 from Shenzhen and all nine from Shanghai. The worksheet reorders the selected reports independently of rank and omits screen results. These 69 documents have 15,210 pages. This is a reproducible development sample. It does not replace a blind evaluation.

A reviewer must mark every physical page. Mark `table` with a witness identifying a row that names a specific R&D project and describes its goal or progress. Mark `absent` only after checking the page. Hold illegible or disputed pages for adjudication. Keep the worksheet, original paths and witnesses private. A single qualifying page makes a positive document. Document precision asks what share of selected reports really contain such a table anywhere. Recall asks what share of all reports with such tables the screen selects. This leaves exact page accuracy for a separate review.

Weight an observed count by the cell population divided by its sample size. Sum the estimated true positives and misses separately before taking ratios. [The scorer](../src/quant_alternative_data/evaluation/rd_review.py) inverts the two finite-population hypergeometric tails using integer counts. Each tail gets 0.025 divided by the number of non-census cells. Sum lower and upper totals and use opposite endpoints in the recall ratio. Under random sampling within cells, [Bonferroni’s inequality](https://www.itl.nist.gov/div898/handbook/prc/section4/prc473.htm) gives at least 95% simultaneous coverage for defined ratios, conditional on fixed correct labels. Zero denominators have no point estimate. The result does not address label error or selection into the archive. Human labels are pending.

## Can we see a row on the original page?

A [second program](../src/quant_alternative_data/evaluation/rd_grid.py) found a project row in 11 of the 21 reports the original rule selected and in eight of the 48 it passed over. In each of the 11, at least one row was on a page the heading rule identified. The 18 disagreements need a look at the page. The two programs can also be wrong together.

| Exchange | Fiscal years | Original rule | Drawn | Row found | No row read |
| --- | --- | --- | ---: | ---: | ---: |
| Shenzhen | 2021–25 | Selected | 12 | 7 | 5 |
| Shanghai | 2021–25 | Selected | 9 | 4 | 5 |
| Shenzhen | 2021–25 | Passed over | 12 | 1 | 11 |
| Shanghai | 2021–25 | Passed over | 12 | 4 | 8 |
| Shenzhen | 2015–20 | Passed over | 12 | 2 | 10 |
| Shanghai | 2015–20 | Passed over | 12 | 1 | 11 |

The [plan and result fingerprints](../artifacts/studies/rd-pages.json) refer to a follow-up specified after seeing aggregate coverage, before this second read. The worker received each PDF and its page count. It could see neither the previous results nor the worksheet. It indexed all 15,210 pages using PDFium. Of those, 24 gave no text and 14,896 failed a broad project-word test. Of 290 pages inspected with pdfplumber’s default line-based table extraction, five yielded no grid, 259 failed the row test and 26 showed rows across 19 reports. No worker failed. Among the reports without a row, two in the last group contained at least one blank page.

Require R&D wording on the page, at least three separate header cells and a row below with a project name or description plus a goal or progress entry. Reject totals and common financing headers. A broken rule line, a split table or a narrative description may hide real projects. An unrelated grid on a page mentioning R&D can also pass. Of the four additional Shanghai candidates in FY2021–25, one also had a matching page under the second heading pattern. Keep that pattern separate from the original draw.

The groups have different sampling rates. With the original weights, the grid reader found a row in an estimated 58.3% of reports the heading rule selected (simultaneous 95% range 20.9% to 89.5%). Conversely the heading rule selected an estimated 64.4% of reports with a grid match (19.5% to 94.9%). Both rates describe program output, including unsuccessful searches on partly readable documents. The intervals only address sampling under the assumptions above. They cannot tell us how many real R&D tables either reader missed.

## What did the six scans contain?

On 30 December 2026 UTC the image pass returned text on all 1,259 pages, with no timeouts or engine errors. Eight pages had fewer than 40 non-space characters. Five of the six reports contained the expense label, three the exact heading and four a match under the original combined rule. None matched the additional pattern. These are tentative readings. Even a page with many recognized characters can have the wrong characters or column order. The six stay out of the chart, the 69-report draw and the human scoring sheet.

## Reproduce offline

Use the [sealed archive](research-panel.md), [discussion layouts](discussion.md), [paired readings](revenue-pairs.md) and [industry snapshot](gross-profit.md). The commands expect absolute private directories. Set `ARCHIVE` to the archive root, `BATCH` to its combined registry and audit folder, `SAVED` to the earlier layout batch folder, `LINKED` to the revenue-pair folder and `MISSING` to the sealed 1,186-report recovery folder. Keep `REFERENCE` and the `SNAPSHOTS` manifest from the industry study. Create an empty `OUT` outside Git. Tested with Python 3.14.10, DuckDB 1.4.3, python-stdnum 2.2, Poppler 26.12.0 and Java 21.

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
python -B -m src.quant_alternative_data holdout draw
python -B -m src.quant_alternative_data rd-coverage subset \
  "$ARCHIVE" "$BATCH" "$SAVED" "$LINKED" "$OUT/requests"
python -B -m src.quant_alternative_data rd-coverage manifests \
  "$ARCHIVE" "$BATCH" "$SAVED" "$LINKED" "$MISSING" "$OUT/input"
mkdir "$OUT/java"
for part in saved linked missing
do
  case "$part" in
    saved) dir="$SAVED/layout" ;;
    linked) dir="$LINKED/fresh/layout" ;;
    missing) dir="$MISSING/layout" ;;
  esac
  java -Xmx768m -jar src/java/target/filing-audit.jar cn-statements \
    "$OUT/input/$part.csv" "$dir" --rd-headings > "$OUT/java/$part-read.csv" || exit 1
done
python -B -m src.quant_alternative_data rd-coverage verify \
  "$ARCHIVE" "$BATCH" "$SAVED" "$LINKED" "$MISSING" "$OUT/java" "$OUT/checked"
python -B -m src.quant_alternative_data rd-coverage report \
  "$ARCHIVE" "$BATCH" "$SAVED" "$LINKED" "$MISSING" "$OUT/checked" \
  "$REFERENCE" "$SNAPSHOTS" "$OUT/report"
python -B -m src.quant_alternative_data rd-coverage counts "$OUT/report/counts.json" \
  > "$OUT/chart.mjs"
cmp docs/rd-screen-data.mjs "$OUT/chart.mjs"
```

The three batches contain 11,449, one and 1,186 files. The last includes two prior reader timeouts. The source manifests include execution timestamps. A new extraction with [layout-batch](../src/quant_alternative_data/evaluation/layout_batch.py) on the request files requires its own sealed manifest. Reconcile hashes, pages and failures before using a new vintage. Stop a verification between files by placing `STOP` in its output directory. Keep incomplete output separate and choose a fresh directory for a new verification. Once all pages are adjudicated, run `python -B -m src.quant_alternative_data rd-coverage score "$OUT/report/sample.json" "$ADJUDICATED"`. Empty worksheets fail validation.

### Page checks on the same reports

On Linux verify existing receipts under `CHECK` using the first two commands. To read the PDFs again, prepare a private folder `NEW` outside Git and use the last two commands. The [driver](../src/quant_alternative_data/evaluation/rd_pages.py) rechecks the sample, exclusion list, selected PDF bytes, every page receipt and aggregate digests. A version mismatch stops verification. Keep any differing run for review.

The isolated readers require bubblewrap and a dedicated, trusted Python environment `READER` with pypdfium2 5.16.0, pdfplumber 0.11.11, pdfminer.six 20260107 and Pillow 13.0.0. The [image worker](../src/quant_alternative_data/evaluation/rd_ocr.py) uses the pinned Tesseract 5.5.6 executable and a private copy of [chi_sim.traineddata](https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/87416418657359cb625c412a48b6e1d6d41c29bd/chi_sim.traineddata) as `LANGUAGE_FILE`. The worker sees the PDF via standard input. It cannot reach the archive or the network. Each grayscale page uses up to 200 dpi with the longer side limited to about 3,200 pixels. Use engine 1, segmentation mode 3, one thread and a 55-second timeout per page. Empty pages and failed reads interrupt any phrase spanning two pages.

```sh
python -B -m src.quant_alternative_data rd-pages grids "$ARCHIVE" "$OUT/report" "$CHECK/grids"
python -B -m src.quant_alternative_data rd-pages ocr "$ARCHIVE" "$OUT/report" "$CHECK/ocr"

python -B -m src.quant_alternative_data rd-pages grids "$ARCHIVE" "$OUT/report" "$NEW/grids" \
  --runtime "$READER"
python -B -m src.quant_alternative_data rd-pages ocr "$ARCHIVE" "$OUT/report" "$NEW/ocr" \
  --runtime "$READER" --chinese "$LANGUAGE_FILE"
```

Place `STOP` in the receipt directory or its parent to pause before the next document or batch of up to three image pages. Remove it and add `--resume` to the same generation command to continue. Keep the original inline image run separate from new worker runs. The two workers have distinct code fingerprints. All other receipt fields must reproduce the same digest. The [agreement code](../src/quant_alternative_data/evaluation/rd_grid_counts.py) never writes to the review sheet.
