# Does sustained R&D spending add information?

[简体中文](decade.zh-CN.md) · [Backlog](todo.md)

## Research design · 26 December 2026

[Sparkline Capital on intangible value](https://www.sparklinecapital.com/post/intangible-value) motivates treating research spending as a multi-year investment. This independent A-share test uses reported expenses only. It does not reconstruct Sparkline’s portfolio. We cannot observe capitalized development, project quality or useful lives from this measure.

Freeze one primary comparison before inspecting outcomes. For December FY2016–25 take the sum of annual R&D expenses with weights 1, 0.8 and 0.64 from newest to oldest, divided by latest revenue. Require all three reports and nonnegative expenses. Never fill a missing expense with zero. Compare with current expense over revenue on exactly the same firms. The primary outcome is next fiscal year revenue growth. The question is whether the older expense history adds information after controlling for current intensity.

Use ordinary nonfinancial Shanghai and Shenzhen A shares with positive revenue, actual and nominal annual announcement dates no later than May 31 of the following year, one consolidated row per year at each cutoff, and no CN1 blind issuers. Match at the last May session to one active SW2021 level-three industry, market cap, trailing sales yield, net margin, sales growth and prior 12-month adjusted price change. Require at least five firms per industry. Rank within the annual cross-section, remove industry means, then project out the ranked controls including current intensity. Compute the correlation of the residual ranks with similarly adjusted outcome ranks. Weight years equally. Show the raw and adjusted results together. Examine sign stability by year. No model selection or threshold tuning.

Secondary diagnostics use adjusted closes from the first June session to the first September session and the following first June session. Sort before observing outcomes. Compare equal-weight top and bottom fifths of the residual score. Report missing exits and a hypothetical 25 bp cost per side on both legs. These price differences omit borrowing, price limits, trading capacity, delisting proceeds and execution failures. A complete-case comparison may favor survivors. The data were reconstructed later and do not establish historical access. Do not use these diagnostics as fund returns, a deployable signal or independent validation.

## Separate cash quality benchmark

Specified after seeing the R&D results and before calculating cash results. Inspired by [Sloan (1996)](https://www.cuhk.edu.hk/acy2/workshop/June2009Wasley/1996TAR%29.pdf#page=2), test whether operating cash flow minus net income, scaled by closing assets, predicts next year’s net income over closing assets. Use the same calendar, availability screens, market controls, industry comparison and price windows as above. Substitute current net income over assets for current R&D intensity. Require positive assets, not positive profit. Evaluate this benchmark separately, without filtering on R&D. These two hypotheses and secondary horizons remain exploratory.
