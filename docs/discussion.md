# How much did the discussion in an annual report change?

[简体中文](discussion.zh-CN.md) · [A7 definition](annual-review.md) · [Archive](archive-review.md) · [Java guide](java-audit.md)

A different number, longer table or new reporting template can change the text even when a company's plans stay the same. A7 compares adjacent years in the development archive. It measures changes in text. It cannot identify a change in strategy or a tradable event on its own.

## Keep the original file and its boundaries

Use the previously screened **development** registry and its matching file audit. Never pass a mixed archive or blind set. Set `REGISTRY` and `AUDIT` to those two CSVs, `EXPECTED` to the independently recorded registry SHA-256, `ROOT` to the PDF root and `OUT` to a new directory on private storage. Use canonical absolute paths. The parent of `OUT` must exist. Build with [Java 21](java-audit.md). Local extraction needs Linux, Bubblewrap and Poppler.

```sh
python -B -m src.quant_alternative_data layout-batch "$REGISTRY" "$AUDIT" "$ROOT" "$OUT" --registry-sha256 "$EXPECTED" --workers 2
java -Xmx2g -jar src/java/target/filing-audit.jar cn-mda "$OUT/layouts.csv" "$OUT/layout" > "$OUT/sections.csv"
```

Use a fresh output file. Discard partial Java output on a nonzero exit. The first command checks each PDF before reading it in an isolated process with no network. One reader is the default. A file named `STOP` in the run directory halts new work between documents. After checking the interruption and removing the marker, add `--resume` to the same Python command. It verifies input identities, receipts and file hashes. A completed run cannot be resumed. Timeouts, reader failures and layouts over 64 MiB remain explicit. The receipt timestamp records local processing. It cannot establish when the filing was first seen.

[Discussion.java](../src/java/src/main/java/filings/cn/Discussion.java) locates full-line headings on physical PDF pages numbered from 1. It accepts section or chapter 3 or 4, followed by the next number in the same unit. The table lists both families.

| Opening heading | Following heading |
|---|---|
| 管理层讨论与分析 | 公司治理 or 公司治理、环境和社会 |
| 经营情况讨论与分析 | 重要事项 |

A matching pair on the same page can be a contents entry. Skip it. The closing heading must start at least two pages later. Keep missing or ambiguous boundaries separate. The last page number locates the **following heading**. Include text before that heading on the same page. Exclude both titles, remove whitespace, retain punctuation and tables. Require 2,000 to 500,000 Unicode characters, at least 500 Han characters and no replacement character. There is no OCR or silent fallback to full text.

[DiscussionAudit.java](../src/java/src/main/java/filings/cn/DiscussionAudit.java) checks the layout digest and page count. Save a row for every input, including failures. Only compare a single filing on each side of consecutive fiscal years with the same code and heading family. Do not select among revisions or bridge a missing year. Check issuer continuity separately. For each body collect distinct overlapping three-character strings. Report one minus intersection size divided by union size. Also replace each run of ASCII or full-width digits with one `#` and recompute. The second measure still contains tables and boilerplate. Missing comparisons have no score.

## Development checks fixed on 27 December 2026 UTC

Before reviewing the full run, freeze the following design for the 11,457-file snapshot. Sort by ascending SHA-256 of the stated UTF-8 string, breaking ties by code. Keep six digits including leading zeros.

1. Revisit the first 125 codes with a single filing in both FY2023 and FY2024, ordered by `a7-20261227-{code}`. They include the [first 100](archive-review.md). Use them only to compare the old and new parsers.
2. Omit those codes in every year. For each ending year from 2020 to 2025, take up to 30 single-version adjacent pairs ordered by `a7-check-v1-{year}-{code}`. This fixes 174 pairs before looking at section matches. Keep failures. Independently reconstruct headings and both distances in Python. Investigate mismatched bounds or absolute differences above 1e-12.
3. Inspect both reports in the first three pairs per ending year, including missing sections. No replacements. Report coverage, length and digit sensitivity by year. This is development work. Independent human review and true historical receipt times remain outstanding. No return test is specified.
