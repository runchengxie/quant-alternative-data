# When can a backtest use a Japanese annual report?

[简体中文](jp-ledger.zh-CN.md) · [Try June 30 at the open](jp-ledger.html?year=2023#en) · [At the close](jp-ledger.html?year=2023&clock=close#en) · [Cross-market work](international.md)

Among 18,265 reports for March 31 year-ends in 2017–25, 1,279 arrived on June 30. None had been submitted before the Tokyo open that day. At least 248 (19.4% of the 1,279) were also too late to use for decisions ahead of the close. The companies may have announced earnings earlier. The test concerns submission of the annual reports.

## What changes when we wait one more day?

Starting from March 31, day 90 ends June 29. Three calendar months end June 30. We counted the submission minute in Japan time. Same-minute submissions cannot establish availability before a cutoff. An earlier submission still needs evidence of publication, download and processing. This test does not model a real order or determine statutory filing deadlines.

| Year ended | March 31 reports | By June 29 | By June 30 | June 30 only | At or after the close |
|---|---:|---:|---:|---:|---:|
| 2017 | 1,931 | 1,678 | 1,927 | 249 | 24 |
| 2018 | 1,961 | 1,954 | 1,954 | 0 | Weekend |
| 2019 | 1,976 | 1,965 | 1,965 | 0 | Weekend |
| 2020 | 1,987 | 1,757 | 1,856 | 99 | 38 |
| 2021 | 2,017 | 1,749 | 2,014 | 265 | 51 |
| 2022 | 2,055 | 1,795 | 2,046 | 251 | 46 |
| 2023 | 2,091 | 1,801 | 2,084 | 283 | 54 |
| 2024 | 2,111 | 2,094 | 2,094 | 0 | Weekend |
| 2025 | 2,136 | 2,000 | 2,132 | 132 | 35 |
| Total | 18,265 | 16,793 | 18,072 | 1,279 | 248 |

We used 09:00 and the normal close as reference points. JPX [announced the change](https://www.jpx.co.jp/english/news/1030/20230920-01.html) in 2023 and [extended the session](https://www.jpx.co.jp/english/corporate/news/news-releases/1030/20241105-01.html) by 30 minutes on 5 November 2024. We use 15:00 before that date and [15:30 afterwards](https://www.jpx.co.jp/english/equities/trading/domestic/01.html). Weekends have no comparison. No holiday adjustments, exchange membership filter or returns enter this test. June 2016 is outside the archive.

The direction can reverse for other year-ends. For 31 January 2023, day 90 fell on 1 May. The three-month cutoff was 30 April. Add three months and clamp to the last valid day of the target month. Both cutoffs include the named day. Of 30,464 reports across all year-ends, 27,455 meet both rules, 126 meet only 90 days, 2,237 meet only three months and 646 meet neither.

## Counting originals and corrections

We checked all 3,652 daily lists from 29 December 2016 through 28 December 2026 in Japan time. The archive was retrieved on 29 December 2026 UTC. List entries record filings and later changes. The [EDINET API specification](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf#page=50) describes the time field, [updates](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf#page=69) and [filing types](https://disclosure2dl.edinet-fsa.go.jp/guide/static/disclosure/download/ESE140206.pdf#page=93).

- The 891,912 entries contain 75,510 original annual entries (type 120) with 75,460 distinct document IDs. Of the annual entries, 97 carried a metadata-edit flag. No annual entry showed a withdrawal or access restriction in these copies. These counts do not prove that every historical filing remains visible.
- Of 7,100 correction entries (type 130), 7,099 have distinct IDs. We matched 7,097 corrections to 6,208 originals by direct parent ID, filer and submission order. The security code differed in 28 links. For two corrections, the original IDs each have different nonempty period starts in separate entries. Neither is in the eligible sample. See the [follow-up](jp-reviews.md). A missing period end on a correction cannot identify an original.
- The collection used a later directory of 3,812 issuers. For each original, require matching EDINET and security codes, ordinance `010`, form `030000`, period end in 2016–25, submission date matching list date, both PDF and XBRL available and clear edit, withdrawal and disclosure flags. The 30,694 eligible records cover 3,730 issuers, 30,694 issuer and end-date combinations and 30,625 issuer-years. Only 395 issuers have a record in all ten years. A company can change its fiscal year-end.
- The timing comparison removes 138 reports from 69 issuer-years with two period ends, plus two with repeated original IDs. Restricting the rest to periods of 350–380 days inclusive with submission on or after closing leaves 30,464. The later directory and flags make this a retrospective subset. We cannot reconstruct an investable universe from it.

Among these 30,464 reports, 4,614 had a linked correction by the end of the archive. For a consistent horizon we could follow 29,801 reports for 365 days. Of those, 3,110 (10.4%) had at least one correction by that day. The other 663 have too little follow-up. Corrections may affect wording alone. Dropping all later-corrected filings from a historical forecast would introduce information from the future.

## The 99 archived reports

The collection saved both a PDF and a structured ZIP for the first 99 eligible reports in list order. Its separate check case was already among them. These 99 issuers filed from 16 January to 21 March 2017 for periods ending in 2016. The archive has 806,295,196 daily list bytes and 94,817,088 report bytes, before receipts and working files. The 30,694 eligible index rows do not represent 30,694 downloaded reports.

[Java](../src/java/src/main/java/filings/jp/JapanStatements.java) reads the generated XBRL instance. [Python](../src/quant_alternative_data/evaluation/jp_statements.py) uses [edinet-tools 0.9.1](https://pypi.org/project/edinet-tools/0.9.1/) to read both that instance and the inline report. We checked the reporting dates, identity, currency, consolidation setting, dimensions and reported precision. The PDF check covers identity, size, signature and hash. It does not verify the printed figures.

All three readings agreed on 291 current-period JPY values for 97 Japan GAAP filings. For 79 we used consolidated accounts. The other 18 required the explicit standalone context. We checked assets at period end, profit including non-controlling interests, and operating cash flow. Repeated identical disclosures count once. Conflicting values stop the audit. One IFRS and one US GAAP filer were outside the three-item comparison. All methods read the same submissions. This early slice cannot establish performance on later taxonomies.

## Offline reproduction

Use [Java 21](java-audit.md) and Python 3.11+ in an isolated environment with the reviewed [reader](https://github.com/matthelmer/edinet-tools) installed. Verify its wheel against the [input digests](../artifacts/studies/japan-ledger.json). The source plans predate the final scan. We chose the clock comparison after seeing preliminary date counts including the 283 June 2023 filings. This is exploratory work.

Set `JP` to the frozen private archive with `index`, `reports` and `status.json`, `DIRECTORY` to the frozen issuer CSV and `JAR` to the current audit JAR. Give `CHECK` a new absolute path outside Git and the archive. Use canonical paths. The [ledger](../src/quant_alternative_data/evaluation/jp_ledger.py) checks payloads, receipts and completion before accepting the [Java calendar](../src/java/src/main/java/filings/jp/JapanWindow.java). A mismatch in any of the 30,694 decisions, annual counts or pilot readings stops publication.

```sh
set -eC
umask 077
mkdir "$CHECK"
python -B -m src.quant_alternative_data jp-ledger "$JP" "$DIRECTORY" "$CHECK/pilot.csv"
java -Xmx512m -jar "$JAR" jp-window "$DIRECTORY" "$JP/index" > "$CHECK/windows.csv"
java -Xmx512m -jar "$JAR" jp-statements "$CHECK/pilot.csv" "$JP/reports" > "$CHECK/facts.csv"
python -B -m src.quant_alternative_data jp-ledger "$JP" "$DIRECTORY" "$CHECK/review.json" \
  --windows "$CHECK/windows.csv" --statements "$CHECK/facts.csv" --counts > "$CHECK/counts.mjs"
cmp "$CHECK/counts.mjs" docs/jp-evidence.mjs
```

Keep the CSVs, file lists and raw data private. Without the archive run `python -B -m unittest tests.test_jp_ledger tests.test_jp_statements`, `mvn -B -ntp -f src/java/pom.xml -Dtest=JapanWindowTest,JapanStatementsTest test` and `node tests/jp-ledger.test.mjs`.

Data from [EDINET, Financial Services Agency of Japan](https://disclosure2.edinet-fsa.go.jp/). Filing Atlas independently processed the lists and calculated the results. See the [site terms](https://disclosure2dl.edinet-fsa.go.jp/guide/static/submit/WZEK0030.html) as updated 11 December 2026.
