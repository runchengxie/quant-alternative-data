# What happened to the 243 revenue gaps?

[简体中文](statement-recovery.zh-CN.md) · [Read three filings](reading.html#en) · [First comparison](parser-benchmark.md) · [Java guide](java-audit.md)

We found **192 matches** on both consolidated operating revenue and actual announcement date. Java found 179. Reading original pages added 13. For 47 more reports only the separate total operating revenue field matched. The remaining four lack an explicit consolidated heading or a matching date. The original 243 stay in the denominator.

## Which figure belongs in a series?

- [Dongfang Electric, FY2024, p. 94](https://static.cninfo.com.cn/finalpage/2025-04-30/1223414665.PDF#page=94) lists CNY 69,695,135,723.47 of total operating revenue and CNY 68,592,735,741.35 of operating revenue. Interest of 1,102,098,612.61 plus fees and commissions of 301,369.51 explain the entire difference. Switching lines between years creates a spurious change.
- [Western Securities, FY2024, p. 141](https://static.cninfo.com.cn/finalpage/2025-04-24/1223244113.PDF#page=141) prints group and parent figures side by side for each year. For the group, read CNY 6,712,047,091.34. The next column is CNY 3,668,634,390.60. The difference cannot be assigned to subsidiaries without checking eliminations.
- [China Eastern Airlines, FY2024, p. 123](https://static.cninfo.com.cn/finalpage/2025-03-29/1222948804.PDF#page=123) prints R&D expense as (343) in millions of yuan. Preserve the deduction before comparing with a positive expense magnitude. R&D expense excludes other kinds of R&D investment.

The [illustrations](reading-model.mjs) transcribe selected public rows in integer fen. The site restores the source precision for presentation. The separate [counts](statement-counts.mjs) contain no private reference amounts.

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

Each row totals 70. The eight R&D sign differences include five automatic readings. There were 36 comparable R&D reference amounts. Missing expenses stay missing. We read selected lines on the income statements only. Other unresolved entries include scan-only tables, unstated units and wrapped rows. The next check requires independent page review, especially of units on continuation pages and standalone statements.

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
python -B -m src.quant_alternative_data statement-recovery compare "$Q" "$R" "$S" "$W" "$W/candidates.csv" --visual "$W/visual-v1.csv" --details > "$W/review.json"
python -B -m src.quant_alternative_data statement-recovery compare "$Q" "$R" "$S" "$W" "$W/candidates.csv" --visual "$W/visual-v1.csv" --page > "$W/statement-counts.mjs"
cmp "$W/statement-counts.mjs" docs/statement-counts.mjs
```

The reviewed run has 251 receipts and 1,757 field outcomes. SHA-256 prefixes are `923d89be39f6` for the re-extracted manifest, `c1a1fb86ec56` for Java output, `a3b3c7e19c9e` for visual receipts and `aeaf1438f3fb` for the public module. Keep source reports, layouts, reference exports, page readings and review lists private. Only publish reviewed counts and linked examples.
