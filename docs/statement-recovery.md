# What happened to the 243 revenue gaps?

[简体中文](statement-recovery.zh-CN.md) · [Read the original pages](reading.html#en) · [First comparison](parser-benchmark.md) · [Java guide](java-audit.md)

In **196 of 243 filings**, consolidated operating revenue and the actual announcement date both matched the reference. Java found 179 and direct page readings added 13. Checking the component lines identified four more. Only total operating revenue matched in 43 others. Four still lack an explicit consolidated heading or a matching date.

## Which figure belongs in a series?

- [Dongfang Electric, FY2024, p. 94](https://static.cninfo.com.cn/finalpage/2025-04-30/1223414665.PDF#page=94) lists CNY 69,695,135,723.47 of total operating revenue and CNY 68,592,735,741.35 of operating revenue. Interest of 1,102,098,612.61 plus fees and commissions of 301,369.51 explain the entire difference. Switching lines between years creates a spurious change.
- [Western Securities, FY2024, p. 141](https://static.cninfo.com.cn/finalpage/2025-04-24/1223244113.PDF#page=141) prints group and parent figures side by side for each year. For the group, read CNY 6,712,047,091.34. The next column is CNY 3,668,634,390.60. The difference cannot be assigned to subsidiaries without checking eliminations.
- [China Eastern Airlines, FY2024, p. 123](https://static.cninfo.com.cn/finalpage/2025-03-29/1222948804.PDF#page=123) prints R&D expense as (343) in millions of yuan. Preserve the deduction before comparing with a positive expense magnitude. R&D expense excludes other kinds of R&D investment.

The [illustrations](reading-model.mjs) transcribe selected public rows in integer fen. The site restores the source precision for presentation. The separate [counts](statement-counts.mjs) contain no private reference amounts.

## Which four lines could we verify on 28 December 2026 UTC?

We returned to the same 251 layouts. The seven original Java results per report stayed byte for byte identical. A [second Java pass](../src/java/src/main/java/filings/cn/RevenueParts.java) uses the two year columns on the consolidated total to locate the four lines immediately below it. It requires the printed current-year operating revenue, the expected line labels through fees and commissions, and the next cost heading. The printed components must add up. The reader never solves for a missing value. A separate [Python check](../src/quant_alternative_data/evaluation/revenue_parts.py) reopens the pinned layout, verifies the line positions and signed amounts, then matches both revenue figures on **one** type 1 record with the same actual announcement date.

Across 251 layouts, 64 passed both checks. Only four of the 64 came from the 47 with a previously confirmed total alone. See [002010, FY2023, p. 80](https://static.cninfo.com.cn/finalpage/2024-04-23/1219739992.PDF#page=80), [002489, FY2024, p. 65](https://static.cninfo.com.cn/finalpage/2025-04-22/1223185024.PDF#page=65), [600855, FY2024, p. 86](https://static.cninfo.com.cn/finalpage/2025-04-29/1223364118.PDF#page=86) and [600816, FY2024, p. 72](https://static.cninfo.com.cn/finalpage/2025-02-28/1222663037.PDF#page=72). A note number can precede the amount. The last example gives CNY 4,684,684.68 in operating revenue against a total of CNY 310,333,741.81.

The remaining 43 include 39 other layouts and two page readings without a machine-readable total. [000987, p. 106](https://static.cninfo.com.cn/finalpage/2025-04-03/1222992196.PDF#page=106) identifies main business revenue. [600816, FY2023, p. 77](https://static.cninfo.com.cn/finalpage/2024-04-25/1219800752.PDF#page=77) leaves operating revenue blank. We do not substitute a subtotal, infer zero, or compute growth from a blank base. [Switch financial years](reading.html?code=600816&year=2023#en) to check both originals.

The lack of a group heading needs separate review. [600452, p. 120](https://static.cninfo.com.cn/finalpage/2025-04-18/1223129529.PDF#page=120) marks the subsidiary item inapplicable and [601860, p. 32](https://static.cninfo.com.cn/finalpage/2025-04-25/1223278035.PDF#page=32) reports no controlled subsidiaries. [000001, p. 30](https://static.cninfo.com.cn/finalpage/2016-03-10/1202033390.PDF#page=30) addresses major subsidiaries only. The explicit group-heading rule still excludes all three. No reviewer labels or hidden cases entered this pass.

## What was checked on 26 December 2026 UTC?

The earlier scan retained 1,894 single-version development filings from 1,900. It excluded six multiple-version files and kept blind companies outside development. Of these 1,894, the summary reader returned 879 candidates and two other readers agreed on 772 additional leads. One known lead used the parent amount. A match here does not repair any earlier error. We did not add these counts to the earlier results.

The three-statement reader also failed on 70 reports. Of those, 62 are among the 243 revenue gaps. The union contains 251 files. The [queue builder](../src/quant_alternative_data/evaluation/statement_recovery.py) prioritizes the 62 in both, then 181 revenue-only and eight statement-only failures. It sorts each stratum by original digest. Earlier results must be complete. No reference amount enters the parser.

Java matched 40 of the 62 and 139 of the 181 on operating revenue. Its 45 matches on total revenue alone are counted separately. On 17 filings with unusable or missing text we checked 28 entries directly on rendered pages. The 13 revenue readings and two total revenue readings matched. Ten R&D readings matched and three showed the opposite sign. OCR helped locate pages. No OCR amount was used. The automated, direct and combined results are exploratory, with the rules tuned on these layouts.

The last three income statements without explicit group headings are [600452 p. 56](https://static.cninfo.com.cn/finalpage/2025-04-18/1223129529.PDF#page=56), [601860 p. 82](https://static.cninfo.com.cn/finalpage/2025-04-25/1223278035.PDF#page=82) and [000001 p. 96](https://static.cninfo.com.cn/finalpage/2016-03-10/1202033390.PDF#page=96). [000009 p. 81](https://static.cninfo.com.cn/finalpage/2016-04-29/1202265513.PDF#page=81) matched the amount but the current consolidated reference had a different actual announcement date. The pre-adjustment version cannot satisfy this rule.

### Five other fields on the same 70 earlier failures

| Field | Java matched | Direct match | Opposite sign | No current reference value | Other open |
|---|---:|---:|---:|---:|---:|
| Consolidated net profit | 44 | 0 | 0 | 0 | 26 |
| R&D expense | 13 | 10 | 8 | 34 | 5 |
| Assets | 44 | 0 | 0 | 0 | 26 |
| Liabilities | 46 | 0 | 0 | 0 | 24 |
| Net cash from operations | 42 | 0 | 0 | 0 | 28 |

Each row totals 70. The eight R&D sign differences include five automatic readings. There were 36 comparable R&D reference amounts. Missing expenses stay missing. The first visual review covered only selected income statement lines.

## What did another look at 28 reports settle?

We recorded all 109 open fields with a reference in the five rows above. The queue contained 98 missing headings, seven missing rows and four empty text results. On 28 December 2026 UTC we recorded the printed amounts and page references before seeing the comparison amounts. Of the 109, **75 matched** in both amount and date. The revenue counts did not change.

| Item | Open before | New matches | Unclear scope | Conflicting heading | Open now |
|---|---:|---:|---:|---:|---:|
| Net profit | 26 | 19 | 7 | 0 | 7 |
| R&D expense | 5 | 0 | 5 | 0 | 5 |
| Assets | 26 | 19 | 7 | 0 | 7 |
| Liabilities | 24 | 17 | 7 | 0 | 7 |
| Net cash from operations | 28 | 20 | 7 | 1 | 8 |

For example, [Bank of Beijing, pp. 176–177](https://static.cninfo.com.cn/finalpage/2025-04-15/1223096760.PDF#page=176) shows why we record the page with the units separately. Seven filings leave group scope unclear for 33 entries. In [Tagen Group’s FY2024 report, p. 91](https://static.cninfo.com.cn/finalpage/2025-04-22/1223189112.PDF#page=91), cash inflows less outflows agree with the net amount on [p. 177](https://static.cninfo.com.cn/finalpage/2025-04-22/1223189112.PDF#page=177). Page 91 carries an income statement heading. We [show the calculation](reading.html?code=000090#en) and withhold the match. Two programs checked the same readings. A second reader still needs to verify the pages.

## Matching rules and limits

The Java 21 [heading check](../src/java/src/main/java/filings/cn/Heading.java) looks for consolidated annual tables. The [reader](../src/java/src/main/java/filings/cn/Layout.java) checks group column order, explicit CNY units, signs and note references. The bank subtotal exception requires a revenue section with both net interest and commission lines, immediately followed by operating expenses. Conflicting values or precision within one file stay unresolved. Repeated titles restart the unit check. Absences retain statuses. Every candidate carries the physical page, first row line, heading page, column count, unit exponent, CNY value and displayed increment.

The offline comparator uses the 21 November 2026 structured data exports from the [first run](parser-benchmark.md). A strict match requires the same security, December year end, unambiguous type 1 value in fen and the CNINFO URL date equal to `f_ann_date` on that row. Type 4 comparatives and type 5 pre-adjustment rows never substitute. Different dates, unit rounding, conflicting versions and opposite expense signs stay separate. Agreement neither establishes independent accuracy nor proves the value was investable on the release date.

### Reproduce on a private Linux archive

Use the same `Q`, `R`, `S` and `H` as the first comparison. Choose an unused private directory `W` outside Git on the archive drive. The parent must exist. Use the original static tree with relative paths and no symlinks. Current tools are Poppler 26.12.0, bubblewrap, Temurin 21.0.13.1 and Python 3.14.10. See [reuse decisions](reuse.md). The isolated Poppler process has no network. A `STOP` file in the output directory interrupts preparation between PDFs. Discard partial output on any error.

```sh
set -euC
umask 077
mvn -B -ntp -f src/java/pom.xml clean verify
python -B -m src.quant_alternative_data statement-recovery prepare "$Q" "$R" "$S" "$W" "$H"
python -B -m src.quant_alternative_data statement-recovery prepare "$Q" "$R" "$S" "$W" "$H" --verify
java -jar src/java/target/filing-audit.jar cn-statements "$W/layouts.csv" "$W/layout" > "$W/candidates.csv"
python -B -m src.quant_alternative_data statement-recovery compare "$Q" "$R" "$S" "$W" "$W/candidates.csv" > "$W/java-only.json"
```

For the optional visual pass retain a private UTF-8 CSV with columns `sha256,year,field,page,basis,currency,scale,amount,step`. Use the original PDF digest, fiscal year, supported field, one-based physical page, `consolidated,CNY`, unit exponent (0, 3, 4 or 6), signed yuan and display increment in yuan. Each field is eligible only once, only for its original gap and only after `empty_text` or `no_heading`. Verify a page against the PDF before recording it. The validator checks receipt consistency and cannot judge the transcription.

```sh
java -jar src/java/target/filing-audit.jar cn-statements "$W/layouts.csv" "$W/layout" --revenue-parts > "$W/parts.csv"
```

For the follow-up, freeze a separate private `readings.csv` with header `sha256,year,field,prior,status,heading_page,value_page,unit_page,currency,scale,displayed`. Keep one entry per pending report and field with the original Java status. For `scope`, leave everything after the heading page blank. For `consolidated` and `caption`, give the three physical page numbers, CNY, the power of ten and the signed number **in the printed unit**. Use a decimal point, keep trailing zeros and omit grouping marks. A value may be up to two pages past the heading. A unit may appear from the heading through one page after the value. [Java](../src/java/src/main/java/filings/cn/PageReadings.java) withholds amounts for both unresolved statuses. [Python](../src/quant_alternative_data/evaluation/statement_pages.py) re-creates the exact set of eligible fields and verifies amounts and precision before checking the reference. Only the pinned follow-up inputs can build this public module.

```sh
java -jar src/java/target/filing-audit.jar cn-statements "$W/layouts.csv" "$W/layout" --page-readings "$W/readings.csv" > "$W/page-check.csv"
python -B -m src.quant_alternative_data statement-recovery compare "$Q" "$R" "$S" "$W" "$W/candidates.csv" --visual "$W/visual-v1.csv" --parts "$W/parts.csv" --check-pages "$W/readings.csv" "$W/page-check.csv" --details > "$W/review.json"
python -B -m src.quant_alternative_data statement-recovery compare "$Q" "$R" "$S" "$W" "$W/candidates.csv" --visual "$W/visual-v1.csv" --parts "$W/parts.csv" --check-pages "$W/readings.csv" "$W/page-check.csv" --page > "$W/statement-counts.mjs"
cmp "$W/statement-counts.mjs" docs/statement-counts.mjs
```

The reviewed run has 251 receipts and 1,757 field outcomes. SHA-256 prefixes are `923d89be39f6` for the re-extracted manifest, `c1a1fb86ec56` for Java output, `a3b3c7e19c9e` for the first readings, `769761ef592c` for the components, `6a648c18eb47` for the follow-up, `31ec9d0ef8f6` for its Java check and `2ec456bc17e2` for the public module. Omit `--check-pages` and its arguments to reproduce `c4623b376f15`. Also omit `--parts` and its argument to reproduce `aeaf1438f3fb`. Keep source reports, layouts, reference exports, page readings and review lists private. Only publish reviewed counts and linked examples.
