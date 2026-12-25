# From customer validation to delivery

[简体中文](rd.zh-CN.md) · [Home](../README.md)

## What the snapshot measures

Each row describes the last disclosed milestone for one issuer and project. A contract award alone does not establish delivery. Delivery alone does not establish revenue recognition. A silent project retains its last disclosure date and stage. Keep it in the study and measure staleness separately.

Use UTF-8 CSV with the exact [example header](../artifacts/examples/disclosures.csv). All fields are required.

| Fields | Meaning |
|---|---|
| issuer, project | Stable identifiers. Project matching across reports is a manual input. |
| event, revision | Event within a project and positive version number. Start at 1. Keep earlier versions. |
| public_date, first_seen | Publication and first observation of this version in China, YYYY-MM-DD. |
| stage | prototype, customer_validation, pilot, award, batch_delivery, cancelled or unknown |
| source | Stable document and page reference for this version. Example IDs are fictional. |

Both dates must precede the cutoff. Within each event, select the highest visible revision. Rank events by the original publication date, so correcting an older event cannot displace a newer milestone. The output adds as_of and event_date. Duplicate versions, missing visible originals and conflicting same-day events require review. The program does not infer stages from documents or reconcile conflicting sources.

## Proposed test

1. Freeze the issuer universe and label instructions before reading outcomes. Have two reviewers independently label a sample and retain page references. Report disagreements, missing disclosures and cancellations.
2. Hold issuers and test years fixed. Compare financial and price controls against the same model with disclosure length and project counts, then add validated milestones. Train only on outcomes known before each cutoff. Compare absolute errors for next full fiscal year revenue growth.
3. Separately test 12-month industry-adjusted returns. Exclude immature outcomes and report their count. Test turnover and costs before making any portfolio claim. Add hiring, patents and order evidence one source at a time against matched coverage.

Keep original files, licensed data, personal information, credentials and run outputs outside Git. Only reviewed aggregates and synthetic examples belong here.
