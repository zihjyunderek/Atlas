# Stocks up, homes down? Equity wealth, credit controls and housing volume

*股強房弱：台股財富效應與房市資金的蹺蹺板*

| Item | Value |
| --- | --- |
| Question | In 2025–2026 the TAIEX more than doubled while housing volume fell. Does the stock market pull money out of housing, or did something else hold housing down? |
| Data | Monthly existing-home sales (2013-01 to 2026-06) and presale contracts (2021-07 to 2026-07) in the seven markets, from the actual price registration through `atlas.panel`; TAIEX month-end close, Taiwan Stock Exchange (copy in `data/inputs/taiex_twse.csv`, taken 2026-12-15 from the Derek-portfolio repository's TWSE series) |
| Run | `uv run python -m atlas.panel`, then `uv run python studies/2026-12_Stocks-and-Housing/build.py` |
| Status | Done |

## Pre-registered design

| Item | Choice |
| --- | --- |
| Level model | Log monthly volume on the past-year TAIEX log return, a youth-loan period dummy (2023-08 to 2026-07), a seventh-round dummy (from 2024-09), calendar-month dummies and a linear trend; Newey–West standard errors, 12 lags |
| Dynamics | Local projections (Jordà, 2005): log volume from t−1 to t+h, h = 0 to 6, on the three-month TAIEX return to t, with three lags of the volume change and the same controls; Newey–West, h + 3 lags |
| Heterogeneity | Districts around the Hsinchu, Central and Southern Taiwan science parks (Hsinchu City; Zhubei, Baoshan, Zhudong; Xitun, Daya, Nantun; Shanhua, Xinshi, Anding, Yongkang; Nanzi, Qiaotou, Luzhu, Gangshan) against the rest |
| Sample | Presale from 2021-07 only: before the 2021 reform presale contracts were filed after the selling period ended |
| Hypothesis | H1 (the seesaw): a higher TAIEX return is followed by lower housing volume (negative coefficient) |

## Results

1. **No seesaw in the history (H1 rejected).** Stocks and housing volume rise together: a 10% higher TAIEX return over the past year goes with 4.8% more existing-home sales (coefficient 0.46, t = 2.2) and 5.0% more presale contracts (0.49, t = 2.2). That return runs to the end of the month the homes were sold in; ending it a month earlier, so that all of it was known before, gives 0.50 (t = 2.3) and 0.52 (t = 2.7). In the local projections the signs vary with the horizon: positive from the same month to three months later for existing homes and from one to five months later for presale contracts, negative or close to zero elsewhere. No horizon of either series is significant at 5%, so nothing points to a seesaw, and the dynamics add no evidence of their own.
2. **Credit controls explain the slump.** With the stock market held fixed, existing-home sales since the seventh round (2024-09) run 46% below the rest of the sample (t = −10.1) and presale contracts 65% below (t = −7.0). The youth loan period had lifted presale contracts by 77% (t = 2.2).
3. **The divergence is there month by month.** The two-year rolling correlation between the monthly TAIEX return and the change in existing-home sales has been mostly slightly negative since the end of 2020; it reached its low of −0.47 in March 2026 and stood at −0.34 in June (−0.25 for presale contracts in July). In the first half of 2026 the TAIEX stood 107% above June 2025 while presale contracts were 17% and existing sales 3% below 2025 H1.
4. **Tech districts respond alike.** Around the science parks, where stock wealth sits with technology employees, the response to the TAIEX is the same within its standard error (existing sales, one month: 0.42 against 0.33 elsewhere).

**Reading.** "Stocks up, homes down" in 2025–2026 is a credit story, not a portfolio story: the wealth effect still pushes housing up, but loan caps and bank lending limits keep buyers out. The seventh-round period takes in everything after September 2024, the small loosening of 20 March 2026 included (second-home loan-to-value cap from 50% to 60%). The central bank's policy rate was raised in 2024 Q1 and held at 2% from 2024 Q2 to the end of the sample, so the tightening measured here is in the quantity of credit.

## Files

| File | Holds |
| --- | --- |
| `data/monthly.csv` | Monthly presale contracts and existing-home sales (all, science-park districts, rest), TAIEX close, traded value, 1-, 3- and 12-month returns |
| `data/level_model.csv` | Level model: TAIEX return and policy coefficients, standard errors, percent effects |
| `data/level_model_lagged.csv` | The same model with the return ending the month before |
| `data/local_projections.csv` | Local-projection coefficients by series and horizon |
| `data/rolling_correlation.csv` | 24-month rolling correlation of the monthly TAIEX return with the volume change |
| `data/first_half_by_year.csv` | First-half volumes and June TAIEX by year, with changes |
| `data/inputs/taiex_twse.csv` | TAIEX daily close and traded value from 1990 (Taiwan Stock Exchange) |

## References

Case, K. E., Quigley, J. M., & Shiller, R. J. (2005). Comparing wealth effects: The stock market versus the housing market. *Advances in Macroeconomics*, 5(1).
Jordà, Ò. (2005). Estimation and inference of impulse responses by local projections. *American Economic Review*, 95(1), 161–182.
