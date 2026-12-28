# How much did the discussion in an annual report change?

[简体中文](discussion.zh-CN.md) · [A7 definition](annual-review.md) · [Archive](archive-review.md) · [Java guide](java-audit.md)

A different number, longer table or new reporting template can change the text even when a company's plans stay the same. A7 compares adjacent years in the development archive. It measures changes in text. It cannot identify a change in strategy or a tradable event on its own.

## How far did masking the digits move the rankings?

[Annual results and 36 source filings](discussion.html#en) · 28 December 2026 UTC

Of 174 pairs selected in advance, 135 were comparable. Ranking them by the change in management commentary gave a correlation of 0.995 between the original and masked scores. Masking lowered 40 scores and raised 95. It can merge distinct sequences, changing both the intersection and the union. Tables, page headers and boilerplate remain. A high score cannot tell us how far management changed its strategy.

| Later FY | Comparable / selected | Median characters in later year | With digits | Masked | Rank correlation |
|---|---:|---:|---:|---:|---:|
| 2020 | 22 / 24 | 17,870 | 0.652 | 0.670 | 0.991 |
| 2021 | 0 / 30 | — | — | — | — |
| 2022 | 29 / 30 | 23,031 | 0.616 | 0.622 | 0.989 |
| 2023 | 27 / 30 | 26,988 | 0.618 | 0.620 | 0.994 |
| 2024 | 27 / 30 | 27,470 | 0.643 | 0.658 | 0.981 |
| 2025 | 30 / 30 | 27,359 | 0.662 | 0.680 | 0.996 |
| Pooled | 135 / 174 | 25,322 | 0.632 | 0.639 | 0.995 |

The score columns show medians over comparable pairs. Rank correlations use those same pairs with average ranks for ties. The pooled row counts each pair once. A firm can recur. In FY2021, the heading family changed for 28 of the 30 selected pairs. Two more lacked a complete match. Other years contributed nine more incomplete matches. A dash means there was no comparison.

### Why can two readable reports still fail to match?

We checked both headings on the PDF pages for the 18 pairs selected in advance. All 33 machine matches out of 36 reports agreed with the pages. Three more had visible headings but retained missing machine results. Fourteen pairs could be compared, two changed template and two missed at least one report. The page check was part of development. A second reader remains necessary. Matching a title cannot establish that every character or table was extracted correctly.

- [China CITIC Bank](discussion.html?code=601998#en) starts both FY2020 and FY2021 discussions on physical page 23. The later discussion moved to Chapter 2, outside the specified Chapters 3 and 4.
- [Sungrow](discussion.html?code=300274#en) and [Jiangsu Nonghua](discussion.html?code=000816#en) have both sets of headings. In FY2020 material matters followed the discussion. Governance followed a year later. The sections may differ in scope.
- [Guosen Securities](discussion.html?code=002736#en) has visible titles on pages 27 and 55 in FY2022, but the text extraction is garbled. In FY2023 the design separates the section number from the heading on pages 32 and 63. Neither year receives an imputed score.
- In all three FY2025 examples, including [Chengzhi](discussion.html?code=000990#en), the following heading adds environment and society. We can locate the section, though the required disclosures inside may have changed.

### Replaying the archive

Keep the frozen 11,457 development files separate from later additions. We located 10,992 candidates. Another 417 had incomplete boundaries, 46 were ambiguous and two timed out. Removing 3,331 with no prior year and eight involving repeated versions left 8,118 adjacent pairs. Of those, 6,311 were comparable, 1,402 changed template and 405 lacked at least one section. The selected pairs are included. The 3,331 without a prior report include all 56 filings before FY2020 (three per year in FY2015–18 and 44 in FY2019). The chart starts with FY2020 as the later year. The two median scores were 0.607 and 0.612 with rank correlation 0.997. The matched firms cannot stand in for the market.

On 28 December 2026 UTC we retried the two FY2020 timeouts separately with the same offline reader. We extended its limit from 55 to 240 seconds for this check alone. [YTO Express, pp. 23 and 57](https://static.cninfo.com.cn/finalpage/2021-04-28/1209841391.PDF#page=23) separates the section number and title. [Huatai Securities, pp. 37 and 77](https://static.cninfo.com.cn/finalpage/2021-03-24/1209437940.PDF#page=37) uses a different heading for management discussion. Both files produced text. Neither passed the original boundary rule in Java or Python. We kept the frozen counts and left the resulting year pairs unscored.

The earlier 100 pairs yielded 93 matches. An earlier second pass over the seven gaps and 25 more pairs added 27 matches. This replay reproduced the boundaries, character counts and raw changes for those 120 pairs. Five remain unmatched. Python uses character offsets and sets of strings. Java uses sets of integers. We extended the independent calculation from the fixed check to all files. Both calculations start with the same layouts and can share PDF conversion errors.

Set `RUN` to the original private directory containing `precheck.json`, `precheck.csv` and `checked/`. Set `OLD` to the directory containing the two pilot files. `SECTIONS` is the Java output for these layouts. The command checks the fingerprints for this specific run. Synthetic tests need no private inputs. The site excerpt contains only aggregate values.

```sh
python -B -m unittest tests.test_discussion_replay
python -B -m src.quant_alternative_data discussion-replay "$RUN" "$OLD" "$SECTIONS"
python -B -m src.quant_alternative_data discussion-replay "$RUN" "$OLD" "$SECTIONS" --all-files --pages | cmp - docs/discussion-data.mjs
```

Review the missing and changed templates first. Keep these results if the rule changes and validate any new method on unseen documents. The [earlier word-frequency exercise](changes.html#en) used whole reports and five Han characters at a time, a different scope and calculation.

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
