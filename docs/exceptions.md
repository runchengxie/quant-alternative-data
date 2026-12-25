# Reviewing the 27 missed annual reports

[简体中文](exceptions.zh-CN.md) · [Pilot](pilot.md) · [Page log](../artifacts/studies/exceptions.csv)

The union of two rules located candidate tables in 95 of 100 reports. Row extraction and longitudinal matching remain untested.

| Rule | Reports | Limitation |
|---|---:|---|
| Exact header | 73 | Broken columns and synonyms |
| Progress phrase anywhere | 90 | Can match investor questions |
| Nearby fields on one page | 93 | STEP Electric FY2021 and FY2025 match the exact header without nearby target text |
| Exact or nearby | 95 | Designed and checked on the same sample |

Remove whitespace per page. Look for 项目目的 or 研发目的 with both 主要研发 and 拟达到 in the span extending 40 characters on either side. Count each report once. The additional 22 matches include 14 wrapped names, six split progress columns and two alternate purpose labels. Only one primary reason is recorded per report.

## Five unresolved reports

Leadshine FY2021 page 17 gives aggregate counts. The corresponding sections for FY2022–25 list staffing and spending without a located project table. [FY2025 page 28](https://static.cninfo.com.cn/finalpage/2026-04-23/1225153567.PDF#page=28) mentions progress in a question about land in Dongguan. Keep the advancement rate missing. In contrast, the header in [Inovance FY2024 page 31](https://static.cninfo.com.cn/finalpage/2025-04-29/1223371383.PDF#page=31) breaks across lines.

## Reproduction and limits

Join the page log to the [index](../artifacts/studies/filings.csv) on code and year. review_page identifies the section inspected. Blank table_page indicates no identified header. Run with authorized copies.

```sh
python3 -m src.quant_alternative_data review-headers /path/to/pdfs
```

A language model assisted review of layout text before rule design. Labels and rules share evidence, preventing independent estimates of model lift. The command verifies hashes, baseline flags and page locations, not label semantics. The pilot's Poppler warnings still apply.

Freeze rules before selecting unseen issuers. Ask two independent reviewers to record name, stage, evidence page, delivery evidence and uncertain items. Compare phrase, proximity and model methods on table recall, stage accuracy and false delivery claims. Require source references and distinguish planned deliveries from completed ones.
