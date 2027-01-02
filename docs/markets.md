# Disclosure research across six markets

[简体中文](markets.zh-CN.md) · [Engineering backlog](engineering-todo.md) · [Research page](https://runchengxie.com/quant-fundamental-research/)

24 December 2026. These records support checks on document coverage and definitions. Different fiscal periods, sectors and sample sizes preclude pooling returns.

## A-share expansion

The [original holdout](cn1.md) contains three reports each for ten issuers. Keep years together. Even if all ten passed, the lower bound of a two-sided exact 95% interval for issuer success would be about 69% under independent identically distributed trials (0.025 to the power 1/10). This illustrates precision only. Reviews are pending.

The [additional list](../artifacts/studies/cn-expansion-v1.json) uses the same industry register, Shenzhen scope and FY2023–25. After excluding ten development and ten holdout issuers from 139, 30 of 119 candidates were selected. [Source records](../artifacts/studies/cn-expansion-sources.csv) cover 90 issuer-years and three additional files, 93 in total. Keep the FY2023 corrections for 002808 and 300152 and another FY2024 report from 300152 separate. Differences in the latter remain unchecked. Never replace missing issuers. Report extraction, matching and delivery errors by issuer. This general equipment sample cannot represent the entire market.

## US and four further markets

The [IR index](../artifacts/us1/announcements.csv) covers two releases for each of ten semiconductor firms in April–September 2026. Ten releases have stated times. For releases without times, midnight US Eastern is only a date consistency check and never a replay timestamp. Ten have local hashes and receipt times. Six have both. Other entries are source leads. Keep press release times separate from SEC exhibit timestamps. The archive is retrospective. Nothing was visible at the October 1 cutoff.

Each market below has one source check. Document dates are local and do not establish first availability. The first three amounts are R&D expenses, the fourth is capex. Units are millions (m) or billions (bn).

| Market | Document | Fiscal end | Document date | Amount |
|---|---|---|---|---|
| HK | [00981 · SMIC](https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0326/2026032601294.pdf#page=23) | 2025-12-31 | 2026-03-26 | USD 773.634m |
| JP | [8035 · Tokyo Electron](https://www.tel.com/ir/library/report/l8gqgo00000000gl-att/fy25q4tanshin-e.pdf#page=10) | 2025-03-31 | 2025-04-30 | JPY 250,017m |
| KR | [000660 · SK hynix](https://englishdart.fss.or.kr/report/eng/viewer.do?rcpNo=20260317000635&dcmNo=11132576&eleId=15&offset=231259&length=27163&dtd=dart4.xsd) | 2025-12-31 | [2026-03-17](https://englishdart.fss.or.kr/dsbh001/main.do?rcpNo=20260317000635) | KRW 6,465,637m |
| TW | [2330 · TSMC](https://www.sec.gov/Archives/edgar/data/1046179/000104617926000008/a4q25presentatione.htm) | 2025-12-31 | [2026-01-15](https://www.sec.gov/Archives/edgar/data/1046179/000104617926000008/0001046179-26-000008-index.htm) | TWD 1,272.41bn |

SK hynix capitalized a further KRW 266,890m for a total of KRW 6,732,527m. Tokyo Electron closed its year nine months earlier. The sampler links SMIC 00981 with 688981 and [Goldwind](https://www.goldwind.com/data/uploads/bdc_content2026/41231606187666075648.pdf#page=28) 002202 with 02208. Only these pairs are mapped. Supply canonical IDs for other issuers. Check historical listings, delistings, depositary receipts and industries before drawing samples.

The [sampler](../src/quant_alternative_data/universe/sampling.py) takes market, security ID, canonical issuer ID, sector and role. Development and holdout issuers are excluded globally. Cross-listed issuers can be allocated to any eligible market at most once and may have higher inclusion probabilities. Shortfalls are reported by market and sector. Code format checks cannot validate security identities. Build historical HK and US frames next, then validate local rules for Japan, Korea and Taiwan. Treat all examined examples as development cases.

## Supply chain controls

[TSMC's January 15 call, page 4](https://investor.tsmc.com/chinese/encrypt/files/encrypt_file/reports/2026-01/51d09df96cd89ac19d65af39032b038dc2896a24/TSMC%204Q25%20Transcript.pdf#page=4) gave initial 2026 capex guidance of USD 52–56bn. The date identifies the call. First transcript availability is unknown. The seven-day window had closed by receipt in December. The budget does not establish orders.

- [KFMI's prospectus, page 31](https://static.cninfo.com.cn/finalpage/2025-12-30/1224910358.PDF#page=31) names TSMC as a customer of Grikin. This competitor claim precludes using 600206 as an unlinked control.
- [300706's annual report](https://disc.static.szse.cn/disc/disk03/finalpage/2026-04-28/ef4deee4-854c-4486-98b6-b978a6a12a58.PDF#page=28) identifies Taiwan operations. Exposure remains possible.
- [688530's report](https://static.cninfo.com.cn/finalpage/2026-04-18/1225123381.PDF#page=24) indicates wafer target validation. Business maturity differs and customer overlap is unknown.

No clean control is confirmed. [BaoStock](https://baostock.com/disclaimer) remains a candidate pending data-use and adjustment checks. No prices imported. Preserve raw closes, adjustment factors, suspension flags and receipt times separately.

For archive checks, point a separate private configuration at the batch containing verified-sources.json. Use --config as described in the [local archive guide](local-archive.md).

## Reproduce

```sh
python3 -B -m src.quant_alternative_data expansion
python3 -B -m src.quant_alternative_data announcements --as-of 2026-10-01T00:00:00Z
python3 -B -m unittest
```
