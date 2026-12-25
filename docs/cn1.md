# CN1 holdout: unseen companies and blinded review

[简体中文](cn1.zh-CN.md) · [Study protocol](rd.md) · [Development pilot](pilot.md) · [Research backlog](todo.md)

The ten issuers and three fiscal years were fixed before collection. On 2026-12-24 the coordinator retrieved 30 annual reports for 2023–2025 from CNINFO. The local manifest, file hashes and two blank review forms passed validation. Neither reviewer has supplied labels. Retrieval in 2026 does not establish earlier availability.

Frozen repository text and protocol hashes normalize CRLF to LF. Compute each PDF hash from its original bytes.

## What is frozen

[protocol.json](../artifacts/cn1_holdout/protocol.json) records the base commit, parser version, rule files and their hashes. The tools stop if any of those files changes. A change of rules needs a new protocol version and a new unseen sample.

| Choice | Frozen value |
|---|---|
| Universe | 244 companies in class 34, general equipment, in the [second-half 2023 classification](https://capco.org.cn/xhgg/hyfl/hyfljg/202404/20240403/j_2024040315552200017121310425305369.html) published April 3, 2024 |
| Market | Shenzhen codes starting 00 or 30, as in the pilot |
| Excluded | The 20 development issuers. Kinco (688160) is listed separately because one of its shipment figures was read during the evidence search below. |
| Years | FY2023, FY2024 and FY2025 |
| Draw | The ten lowest SHA-256 values of `cn1-holdout-v1:<code>`, without replacement |

[universe.csv](../artifacts/cn1_holdout/universe.csv) was extracted from the PDF whose link and hash are in the protocol. Its codes, names and class were the only holdout information read. An older classification limits the bias from later delistings, but the choice of industry, market and years was made in 2026. This sample cannot support a historical trading claim.

## Run

Use Python 3.11+ from the repository root. Keep manifests in progress, PDFs and completed forms outside Git.

```sh
python3 -m src.quant_alternative_data holdout draw
python3 -m src.quant_alternative_data holdout manifest /path/to/manifest.csv
python3 -m src.quant_alternative_data holdout forms /path/to/manifest.csv /path/to/forms
python3 -m src.quant_alternative_data holdout reviews /path/to/manifest.csv /path/to/forms/review_A.csv /path/to/forms/review_B.csv
python3 -m src.quant_alternative_data holdout differences /path/to/manifest.csv /path/to/forms/review_A.csv /path/to/forms/review_B.csv
```

## Sample manifest

Start from [manifest_template.csv](../artifacts/cn1_holdout/manifest_template.csv). Every company and year needs a row, even when the report is missing. Never replace a company after the draw.

| Field | Meaning |
|---|---|
| code, year | Six-digit code and fiscal year |
| status | `present` or `missing` |
| revision | 1 for the original. Each correction is an added row, numbered in order. |
| url, sha256 | CNINFO filing link and hash of the file |
| public_date | Publication date of this version in China. It must match the date in the link. |
| observed_at | When this project first retrieved the version or confirmed it was missing. Include the time zone. |
| missing_reason | `not_published`, `delisted`, `not_found`, `access_failed` or `unknown` |
| provenance | Query or page used to find the report, or to conclude it is missing |
| protocol_sha256 | Value printed by `draw` |

The check rejects development issuers, filings and hashes, companies outside the draw, absent years, duplicates, broken revision sequences and times that are impossible or lack a zone. It does not open links or PDFs, so it cannot show that a link, hash or stated time is true.

## Two blinded forms

`forms` writes one form per reviewer in different orders. A coordinator keeps the manifest and gives each reviewer the PDFs, renamed to the sample ID. Forms omit the code, link, returns, model output and the other reviewer's labels. The PDF still shows the company name, so this does not blind the issuer.

Reviewers work alone and label only what the report says. Add a row for each project by copying the starter row.

| Field | Allowed values |
|---|---|
| reviewer, reviewed_at | Reviewer's own identifier and actual time with zone, on every row |
| table_found | `yes`, `no`, `unknown`. For the last two, leave project fields blank and explain in note. |
| project_name, item, page | Name as printed, row number if any, and PDF page |
| stage | `plan`, `development`, `validation`, `customer_acceptance`, `pilot_production`, `award`, `batch_delivery`, `terminated`, `unknown` |
| delivery_evidence, delivery_page | `yes`, `no`, `unknown`. Yes means the report states a completed delivery of this project. Plans, samples and awards do not qualify. |
| continuity | Compared with the previous sampled year: `same`, `renamed`, `no_followup`, `unknown`. Use `unknown` for the first year. |
| note | Required for any unknown value |

Use positive integers for numbered items. Leave the item blank when absent. The first available report cannot establish a match to a previous project.

If a project in the previous year has no later row, record `no_followup` on the earlier row. Silence does not establish termination. Validation does not establish customer acceptance.

Forms use the original report. Later corrections stay in the manifest and do not overwrite it. `reviews` reports `pending_review`, `invalid` or `complete_not_adjudicated`. Independence is always `not_verified`, since two different names do not show that people worked separately.

## Public evidence for the three Inovance projects

These are development data and never enter the holdout. [Seven leads](../artifacts/cn1/development/inovance_leads.csv) were retrieved on December 24, 2026. All remain unreviewed.

| Project | Closest public statement | Why it stays unknown |
|---|---|---|
| Frameless motor | [First-half 2026 report, page 25](https://static.cninfo.com.cn/finalpage/2026-08-29/1225524610.PDF#page=25): small-batch use at a humanoid manufacturer. [October 28 record, pages 1 and 3](https://static.cninfo.com.cn/finalpage/2026-10-28/1225635636.PDF#page=3): batch delivery of motors and bionic arms. | Neither names the high power density project |
| Linear actuator | [July 27 record, pages 4–5](https://static.cninfo.com.cn/finalpage/2026-07-27/1225443567.PDF#page=5): product launched | No actuator delivery reported |
| Micro planetary reducer | Only the FY2025 project row, still in development | No commercial statement found |

The October record expects orders and revenue at the ten-million level (千万级) for the year. It combines products and is not recognized revenue.

**Counterexample.** A [September 18 news item](https://www.ijiwei.com/n/1109996) credits Inovance with shipping 113,600 frameless motors, up 422.90%. The same figures appear in [Kinco's first-half report, page 15](https://static.cninfo.com.cn/finalpage/2026-08-26/1225503327.PDF#page=15) and not in Inovance's. Check attribution in filings before using news.

The search covered 22 Inovance investor records from April 7, 2025 to November 30, 2026, the FY2024 and FY2025 annual reports and both first-half reports. Text extraction misses names split across lines, so a missing match does not prove that no statement exists.

## Coordinator comparison

After both submissions, the coordinator runs `holdout differences`. Incomplete or invalid forms yield a null `comparison`. Keep this output away from reviewers.

Check table location first. The count `both_report_no_table` separates shared absences. Different reasons for absence enter the queue. Revisit the source when table labels differ or both are unknown. Pair rows only by sample ID, trimmed project name, item and page. Renames, page differences and one-sided rows require manual resolution. The queue gives CSV record numbers (header is record 1) and flags differences in stage, delivery evidence, delivery page, continuity and notes.

`matched_projects` counts pairs only. Shared unknowns remain unknown. An empty queue establishes neither correctness nor independence. Check the source and record the adjudicator, timestamp, evidence and unresolved questions separately. Preserve both original forms.

## Still open

- Have two people review independently, then compare and resolve their labels.
- Measure table recall, stage accuracy and false delivery claims. Nothing here measures them.
