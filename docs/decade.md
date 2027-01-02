# Does sustained R&D spending add information?

[简体中文](decade.zh-CN.md) · [Engineering backlog](engineering-todo.md) · [Exit and delisting review](exit-evidence.md)

## Research design · 26 December 2026

[Sparkline Capital on intangible value](https://www.sparklinecapital.com/post/intangible-value) motivates treating research spending as a multi-year investment. This independent A-share test uses reported expenses only. It does not reconstruct Sparkline’s portfolio. We cannot observe capitalized development, project quality or useful lives from this measure.

Freeze one primary comparison before inspecting outcomes. For December FY2016–25 take the sum of annual R&D expenses with weights 1, 0.8 and 0.64 from newest to oldest, divided by latest revenue. Require all three reports and nonnegative expenses. Never fill a missing expense with zero. Compare with current expense over revenue on exactly the same firms. The primary outcome is next fiscal year revenue growth. The question is whether the older expense history adds information after controlling for current intensity.

Use ordinary nonfinancial Shanghai and Shenzhen A shares with positive revenue, actual and nominal annual announcement dates no later than May 31 of the following year, one consolidated row per year at each cutoff, and no CN1 blind issuers. Match at the last May session to one active SW2021 level-three industry, market cap, trailing sales yield, net margin, sales growth and prior 12-month adjusted price change. Require at least five firms per industry. Rank within the annual cross-section, remove industry means, then project out the ranked controls including current intensity. Compute the correlation of the residual ranks with similarly adjusted outcome ranks. Weight years equally. Show the raw and adjusted results together. Examine sign stability by year. No model selection or threshold tuning.

Secondary diagnostics use adjusted closes from the first June session to the first September session and the following first June session. Sort before observing outcomes. Compare equal-weight top and bottom fifths of the residual score. Report missing exits and a hypothetical 25 bp cost per side on both legs. These price differences omit borrowing, price limits, trading capacity, delisting proceeds and execution failures. A complete-case comparison may favor survivors. The data were reconstructed later and do not establish historical access. Do not use these diagnostics as fund returns, a deployable signal or independent validation.

## Separate cash quality benchmark

Specified after seeing the R&D results and before calculating cash results. Inspired by [Sloan (1996)](https://www.cuhk.edu.hk/acy2/workshop/June2009Wasley/1996TAR%29.pdf#page=2), test whether operating cash flow minus net income, scaled by closing assets, predicts next year’s net income over closing assets. Use the same calendar, availability screens, market controls, industry comparison and price windows as above. Substitute current net income over assets for current R&D intensity. Require positive assets, not positive profit. Evaluate this benchmark separately, without filtering on R&D. These two hypotheses and secondary horizons remain exploratory.

The [top-fifth study](profit-ranks.md) reuses these annual samples with a profit-only starting model. Dropping the market controls and using cash directly changes the forecast question. The new results do not replace this benchmark.

## Findings and challenge checks

[Interactive results](decade.html#en) · [US and HK](international.md) · [Reuse decisions](reuse.md)

The R&D protocol was fixed at 083f537. Only six formation years survived (20,598 firm-years), with five complete operating windows (16,108 comparable pairs). Average raw rank correlations with next-year growth were +0.095 for single-year intensity and +0.069 for the three-year measure. After controls the latter was −0.034, negative every year. The early missing expense history rules out a ten-year comparison.

Cash quality was specified separately at c93a476. Ten formation years produced 34,267 firm-years, with 28,958 comparable outcomes in nine windows. Raw correlation averaged −0.143. Conditional correlation averaged +0.148 and was positive in all nine. The sign depends on controls, especially since profit enters both the baseline and the signal. This cannot support an unconditional screen.

Two checks were added after viewing the initial results. For each new cohort after three completed years, fit pooled ridge models on earlier cohorts only. Use fractional ranks less industry means with a fixed penalty of 0.001 on mean squared loss. Score both forecasts on identical observed outcomes. Cash quality reduced mean absolute rank error by 0.105 rank percentage points over six years. R&D improved it by 0.004 over only two. Neither was a sealed test. Assigning −100% to missing high-leg exits and +100% to missing low-leg exits reverses both positive 12-month average spreads after the assumed costs. This scenario is not a loss bound. Do not promote either signal.

The extra checks condition on observed next-year ranks, use later vendor vintages and reconstructed classifications, and lack historical transaction eligibility. The formation cohort requires a positive-volume June entry price, so it is not an ex-ante tradable list. Calendar years are few, securities recur and secondary windows overlap. No statistical significance or independence claim is made.

## Reproduce offline

Use a trusted A-share contract for normalized annual statements, historical industry intervals, daily prices, adjustments, market data and the SSE calendar. Use the two disjoint verified archive registries only for separate PDF coverage. A missing PDF is not a missing structured report. The two sources cannot serve as each other’s denominators. Raw and symbol-level results stay in a new private directory outside Git. The research output includes hashes of the source files. Preserve immutable input versions before repeating the analysis.

```sh
uv run --no-project --with duckdb==1.4.3 python -B -m src.quant_alternative_data decade "$CONTRACT" "$NEW_OUTPUT" "$BASE_CSV" "$ADDITIONAL_CSV"
uv run --no-project --with numpy==2.2.6 --with scipy==1.18.0 --with statsmodels==0.15.0 python -B tests/check_decade.py "$NEW_OUTPUT"
python -B -m src.quant_alternative_data decade-report "$NEW_OUTPUT/summary.json" "$NEW_OUTPUT/research.html"
```

The reference recomputed 44 pairs of raw and partial correlations and eight forecast comparisons within 1e-10. This checks numerical implementation, not the input source. The offline report includes private price diagnostics and requires this reviewed snapshot. Revise commentary before rendering different numbers.
