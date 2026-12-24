# Can R&D milestones be tracked across 100 filings?

[简体中文](pilot.zh-CN.md) · [Research directions](directions.md) · [Source index](../studies/filings.csv)

[Review of 27 missed filings](exceptions.md)

An exact header located candidate tables in 73 filings. Requiring five uninterrupted matches retained only 8 of 20 issuers. A complete-case sample would favor consistent formatting. The follow-up review linked above examines these misses.

## Three manual matches

Compare Inovance's [FY2024 report, page 34, rows 64–66](https://static.cninfo.com.cn/finalpage/2025-04-29/1223371383.PDF#page=34) with [FY2025, pages 35–36, rows 57–59](https://static.cninfo.com.cn/finalpage/2026-04-28/1225208488.PDF#page=35), published April 29, 2025 and April 28, 2026. Names and objectives matched even though row numbers changed.

| Project | FY2024 | FY2025 | Interpretation |
|---|---|---|---|
| Linear actuator | Development | Validation | Reported stage advanced |
| High power density frameless motor | Planning | Validation | Advancement, timing unknown |
| Micro planetary reducer | Development | Development | Unchanged label, no proof of delay |

Two selected projects reached validation. This cannot estimate a company-wide transition rate. Validation does not establish customer acceptance, batch deliveries or sales. Do not encode it as customer_validation without supporting evidence.

## Replay the CN1 development example

Run `python3 cn1.py` from the repository root. The JSON retains the [indexed](../studies/filings.csv) URLs and hashes, publication dates and the page and row ranges above. The ranges cover the three projects together. The review records objective agreement without publishing individual objectives or precise row locations. G1–G3 encode those manual judgments. They need independent review.

Each pair points to zero-based positions in the two project lists. A shared name or objective identifies candidates. Only a unique match in both directions with both fields equal counts. Review `ambiguous` for competing candidates or conflicting or incomplete fields, `possible_rename` for a changed name with the same objective, `possible_split` for multiple distinct successors and `missing_before` or `missing_after` for unmatched rows. These flags describe the selected rows only.

Orders, shipment, customer acceptance and recognized revenue each remain `unknown` for every project. Segment sales cannot substantiate a project claim. Reviewer, counterevidence and first observation are unrecorded. Revision 1 identifies the indexed baseline. With `--as-of YYYY-MM-DD`, the [snapshot rules](rd.md) select a complete version of each report before pairing. The result is `null` until both reports are visible. Neither has a documented first observation, so only synthetic tests exercise dated comparisons.

## Selection and measurement

On December 22, 2026, we queried [CNINFO](https://www.cninfo.com.cn/) by code and annual report category for announcements from January 1, 2022 through December 1, 2026. The convenience sample includes 20 Shenzhen-listed automation, motor, component and related equipment companies selected retrospectively. Of 109 candidates we excluded explicitly cancelled versions and selected the earliest remaining filing per issuer and year, breaking ties by ascending file path. This fixes a text sample only. It cannot establish a historical investment universe or point-in-time availability.

| FY | Reports | R&D spending | Project progress | Exact header |
|---|---:|---:|---:|---:|
| 2021 | 20 | 20 | 18 | 12 |
| 2022 | 20 | 20 | 18 | 13 |
| 2023 | 20 | 20 | 19 | 16 |
| 2024 | 20 | 20 | 16 | 15 |
| 2025 | 20 | 20 | 19 | 17 |
| Total | 100 | 100 | 90 | 73 |

Poppler 26.12.0 pdftotext in layout mode, whitespace removed. Full-text markers are 研发投入, 项目进展 and 主要研发项目名称项目目的项目进展. Other sections can produce hits. Scans, synonyms and column order can cause misses. Counts measure text coverage only. Extraction accuracy, revenue forecasts and returns remain untested.

## Reproduction

Obtain authorized copies from the [index](../studies/filings.csv) outside Git using the numeric filing ID and lowercase .pdf. Run from the repository root to verify SHA-256 and all flags offline.

```sh
python3 audit_filings.py /path/to/pdfs
```

Review missing projects and renames before applying the [study protocol](rd.md) to control for disclosure volume. Independent second review is pending. The FY2025 reports lack full 12-month forward returns.

Poppler warned about optional content groups or page offsets in some files. Text extraction and repeated counts agreed. Check important labels against the page images.
