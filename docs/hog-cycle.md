# Through the hog cycle

[简体中文](hog-cycle.zh-CN.md) · [Research page](hog-cycle.html#en)

This note describes a study design only. We have no permission to publish the underlying data, so it gives no sample numbers or conclusions.

## Question and limits

The study looks at how pig prices and company disclosures relate to stock returns. Shuanghui's gross margin and year-on-year net profit attributable to the parent can differ, so we report them separately. A pig-price percentile records where the price sits in past history; it is not a valuation measure. The design alone cannot establish a causal effect.

## Design

- **Portfolio and cash.** Rebalance each month to 80% Shuanghui and 20% Muyuan, and compare with an equal cash balance. Show months with large pig-price increases separately.
- **Rotation.** For month t compare hog prices in t−2 and t−5. Allocate 20% to Muyuan on a decline and zero otherwise, then reverse the condition. Compare with a constant 10% in Muyuan or cash and 100% Shuanghui on identical dates.
- **Pig-price percentile.** At month-end rank last month's average against all earlier months (at least 36). Count earlier prices no higher than that average. Compare the lower and upper 20% with the middle group over the following 12 and 36 months. Overlapping windows are not independent. Historical release times remain unverified.
- **Earnings preannouncements.** Use Muyuan, Wens and Haid. Primary metric: profit attributable to the parent (004). Also run all metrics. Count one observation per issuer and announcement date; keep conflicting types together as `mixed`.
- **Event study.** Use CSI 300 trading days. Use an event window of ±20 trading days and a market model estimated over [-140, -21]. Exclude events with insufficient history, a suspension, or an incomplete window.
- **Known date.** Only the announcement date is available. Run two separate assumptions: the information is known on that date, or only strictly from the next day. These are assumptions; disclosure timing has not been verified.
- **T+1.** Compare the return directly from the buying day's open to the next trading day's close, net of costs.

## Sources

- [Earnings preannouncements](https://data.eastmoney.com/bbsj/yjyg.html)
- [Hog prices](https://hqb.nxin.com/pigindex/index.shtml) (weekly transaction price), [financial statements](https://data.eastmoney.com/bbsj/lrb.html), [Tencent Finance](https://gu.qq.com/) (adjusted equities and CSI 300 price index). Data rights are separate from code rights.

## Offline replay

Use authorized inputs outside Git. Choose a new private output path. Dates are ISO; input returns are fractions. The directory contains `muyuan-predict.json`, `wens-predict.json`, `haid-predict.json` with Eastmoney `result.count` and `result.data` (SECURITY_CODE, NOTICE_DATE, PREDICT_FINANCE_CODE, PREDICT_TYPE). Daily JSON maps these three names and `csi300` to arrays of date, open, close, high, low and volume. Monthly CSV needs `month,hog_avg,hog,SH,MY` (YYYY-MM, mean price, monthly price change and two adjusted stock returns). Quarterly CSV needs `end,pig_yoy,gm_delta,profit_yoy` (YYYY-MM, annual price change, margin difference and parent profit growth).

```sh
python -B -m src.quant_alternative_data hog-cycle --daily "$DAILY" --forecasts "$FORECASTS" --monthly "$MONTHLY" --quarterly "$QUARTERLY" --cost-bps 20
```

Standard output includes input hashes, exclusions, event paths and aggregates. A price shock is above 20% year on year for quarterly means; for portfolios, count monthly rises of at least 10% when Shuanghui fell. Cash earns zero. Portfolio comparisons exclude costs. Fit 120 returns using 121 prior closes, then sum residuals over [−20,−1], [0,1], [2,20]. Standardized daily residuals use 118 residual degrees of freedom; they are not percentage returns. Missing sessions exclude the entire event. Separately deduct 20 basis points of initial capital as an illustrative round-trip charge. Flag one-price entry gains or exit losses of at least 9% and omit these trades, without claiming other fills. Do not infer tradability from abnormal returns or use future sessions to define a live signal. The original exploratory calculation allowed negative indices and counted part of the exit day twice; discard it.

For shock months, count how often the blend beat 100% Shuanghui and how often it beat 80% Shuanghui with 20% idle cash. For unambiguous growth notices (预增), `two_price_gross` uses only the first open strictly after the notice date and the following close within the stock series. This changes both history and follow-up requirements. It ignores price locks and costs, so it cannot establish execution.
