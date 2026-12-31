# Did results announcements report inventory before the annual reports?

[简体中文](inventory-results.zh-CN.md) · [Compare all five companies](inventory.html#en) · [Sources and calculations](inventory.md)

Results announcements arrive weeks before annual reports. For these 40 fiscal closes, every announcement was already available 8 to 64 days before the matching annual report, with a median lead of 47.5 days. All 40 announcements print the same inventory total and sales figure as the later annual report, so the announcement is a strictly earlier source for the same numbers.

Nintendo, Advantest and Tokyo Electron file [Japanese results announcements](https://www.release.tdnet.info/) within two months of the March close. Lenovo and Xiaomi publish Hong Kong results announcements. One announcement per company and close is checked, always the first for that close.

## What was known and when

The five manufacturers, the annual-report readings and the 28 December 2026 comparison design come from [the inventory study](inventory.md). This page adds one source per close: the results announcement, its printed date and its inventory figure. The announcement register in [inventory-results.csv](https://github.com/runchengxie/quant-fundamental-research/blob/main/artifacts/studies/inventory-results.csv) records the printed date, the amounts and the page for each reading. Each row also names the accounting-policy page when the annual report discloses a change; 36 of 40 closes have none.

## Checking the earlier source

The command `python -B -m src.quant_alternative_data inventory-results --summary` re-reads the announcement register and the reviewed annual register, then reports timing and agreement. It failed closed during development on a wrong fiscal close, a wrong printed unit and a mismatched policy page. The run records 40 of 40 announcements earlier, 40 of 40 identical, minimum lead 8 days, median 47.5 days and maximum 64 days. A [Java audit](java-audit.md) recomputes the same agreement from four CSV files without Python. Announcement amounts never change an assignment: the six middle closes keep the groups fixed before any policy or next-year figure is read.

| Register | Rows | Earliest | Median | Latest |
|---|---:|---:|---:|---:|
| All closes | 40 | 8 | 47.5 | 64 |
| Nintendo | 8 | 48 | 52.5 | 64 |
| Tokyo Electron | 8 | 39 | 47.5 | 55 |
| Advantest | 8 | 56 | 61 | 63 |
| Lenovo | 8 | 8 | 15.5 | 33 |
| Xiaomi | 8 | 20 | 34 | 37 |

The build sample reproduces the [annual-report screen](inventory.html#en) from announcements alone: sales grew in 11 of 15 build closes, with gross margin held in 8. The other sample compares 12 of 15 non-build closes, with sales growth in 5. These counts copy the annual outcome column; no assignment changes.

## Limits

Results announcements print less than annual reports: no segment detail, no policy notes beyond the flagged page, and components only where the issuer prints them (Tokyo Electron, Lenovo and Xiaomi). The lead measures this announcement against the annual report in the reviewed register; it is not a filing-time study. Five manufacturers and adjacent years share observations, so the counts describe these companies, not a market.
