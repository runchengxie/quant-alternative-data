# Can R&D milestones be tracked across 100 filings?

[简体中文](pilot.zh-CN.md) · [Research directions](directions.md) · [Source index](../artifacts/studies/filings.csv)

[Review of 27 missed filings](exceptions.md)

An exact header located candidate tables in 73 filings. Requiring five uninterrupted matches retained only 8 of 20 issuers. A complete-case sample would favor consistent formatting. The follow-up review linked above examines these misses.

## Three manual matches

Compare Inovance's [FY2024 report, page 34, rows 64–66](https://static.cninfo.com.cn/finalpage/2025-04-29/1223371383.PDF#page=34) with [FY2025, pages 35–36, rows 57–59](https://static.cninfo.com.cn/finalpage/2026-04-28/1225208488.PDF#page=35), published April 29, 2025 and April 28, 2026. Purposes and targets matched even though row numbers changed. FY2024 names end in 项目 ("project"), which FY2025 omits.

| FY2024 name | Page, item | FY2025 name | Page, item |
|---|---|---|---|
| 直线执行器项目 | 34, 64 | 直线执行器 | 35, 57 |
| 高功率密度无框电机项目 | 34, 65 | 高功率密度无框电机 | 35, 58 |
| 微型行星减速器项目 | 34, 66 | 微型行星减速器 | 36, 59 |

| Project | FY2024 | FY2025 | Interpretation |
|---|---|---|---|
| Linear actuator | Development | Validation | Reported stage advanced |
| High power density frameless motor | Planning | Validation | Advancement, timing unknown |
| Micro planetary reducer | Development | Development | Unchanged label, no proof of delay |

Two selected projects reached validation. This cannot estimate a company-wide transition rate. Validation does not establish customer acceptance, batch deliveries or sales. Do not encode it as customer_validation without supporting evidence.

## Replay the CN1 development example

Run `python3 -m src.quant_alternative_data cn1` from the repository root. The JSON retains the [indexed](../artifacts/studies/filings.csv) URLs and hashes, publication dates and each project's raw name, page and item number. G1–G3 encode the manual judgment that the purpose and target columns match, without reproducing that text. They need independent review.

Each pair points to zero-based positions in the two project lists. A shared name or objective identifies candidates. Only a unique match in both directions with both fields equal counts. `REVIEWED_ALIASES` treats the names in the three pairs above as equal, and only for those pages, items and file hashes. The output shows both raw names and a `normalization_reason`. There is no general suffix rule, so any other name change is still flagged. Review `ambiguous` for competing candidates or conflicting or incomplete fields, `possible_rename` for a changed name with the same objective, `possible_split` for multiple distinct successors and `missing_before` or `missing_after` for unmatched rows. These flags describe the selected rows only.

Reviewer and first observation are unrecorded. Revision 1 identifies the indexed baseline. Revisions below 1 raise an error with or without a cutoff. With `--as-of YYYY-MM-DD`, the [snapshot rules](rd.md) select a complete version of each report before pairing. The result is `null` until both reports are visible. Neither has a documented first observation, so only synthetic tests exercise dated comparisons.

## Check commercial evidence separately

Run `python3 -m src.quant_alternative_data commercial`, optionally with `--as-of YYYY-MM-DD`. Orders, shipment, customer acceptance and recognized revenue are assessed one by one. The R&D stage is never an input, and support for one claim does not carry over to another. All four are `unknown` for the three Inovance projects, meaning no qualifying evidence is recorded here.

Each `Evidence` record covers one claim and keeps the source link and file hash, location, publication and first observation dates, reviewer and counterevidence. It counts only when it names a project, points to a row in the visible version of a report and has a reviewer. Other records are listed under `held`:

| Reason | Meaning |
|---|---|
| `not_project_specific` | Covers a product line, segment or company, such as segment sales |
| `no_visible_project_row` | The cited row is not in a visible report version. A corrected report needs a new link. |
| `ambiguous_project_row` | More than one row fits the reference |
| `unreviewed` | No reviewer recorded |

A claim is `supported`, `refuted` or `unknown`. It is `disputed` when findings conflict or supporting evidence has counterevidence. Evidence carries across years only when the two rows are an accepted match. Otherwise it stays with the row it cites.

One real record shows the limit. [FY2025, page 27](https://static.cninfo.com.cn/finalpage/2026-04-28/1225208488.PDF#page=27) says first-generation components, including a frameless torque motor (无框力矩电机), were developed and delivered. The same passage says samples are being sent. It names no specific customer and does not use the project name in item 58, so it is held and shipment remains unknown.

The cutoff follows the [snapshot rules](rd.md). A record counts only after both its dates, a correction replaces the earlier version only once it is visible, and undated records are left out entirely. Without a cutoff the output is a retrospective view that includes undated records. No Inovance source has a documented first observation, so its replay is empty at every date. Supported, refuted and corrected cases are tested with synthetic records only.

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

Obtain authorized copies from the [index](../artifacts/studies/filings.csv) outside Git using the numeric filing ID and lowercase .pdf. Run from the repository root to verify SHA-256 and all flags offline.

```sh
python3 -m src.quant_alternative_data audit-filings /path/to/pdfs
```

Review missing projects and renames before applying the [study protocol](rd.md) to control for disclosure volume. Independent second review is pending. The FY2025 reports lack full 12-month forward returns.

Poppler warned about optional content groups or page offsets in some files. Text extraction and repeated counts agreed. Check important labels against the page images.
