# The cancellation cohorts: survival of presale contracts after the 2024 credit freeze

*解約世代：信用急凍下預售契約的存活分析*

| Item | Value |
| --- | --- |
| Question | Which presale contracts are cancelled, and did the contracts signed around the 2024 peak and the seventh round of credit controls cancel faster? |
| Data | Actual price registration (實價登錄) through `atlas.panel`: 181,921 presale contracts signed 2023-07 to 2026-07 in the seven markets (six municipalities, Hsinchu County, Hsinchu City), arm's length; 1,558 cancellations observed |
| Run | `uv run python -m atlas.panel`, then `uv run python studies/2026-12_Presale-Cancellations/build.py` |
| Status | Done |

## Why survival analysis

Since 2023-07-01 a cancelled presale contract must be reported within 30 days, and the real-price files mark it with its date (`解約情形`). But each season's file carries only the cancellations known when the publisher last wrote it: the files for 2024 Q2 to 2025 Q2 were rewritten in October 2025, those for 2023 H2 not since early 2024. A plain share of cancelled contracts would therefore mix contracts followed for 3 months with contracts followed for 18. Each contract is instead followed from signing to its file's last writing less 30 days, and the cumulative cancellation share is estimated by Kaplan–Meier with Greenwood standard errors (right-censoring that depends on the publisher's schedule, not on the buyer).

## Pre-registered design

| Item | Choice |
| --- | --- |
| Event | Any reported cancellation on or before the censoring date |
| Horizons | 180, 365 and 540 days after signing; a horizon is reported when 100 or more contracts are still followed there |
| Splits | Quarter of signing; city; total price (up to NT$10 million, 10–20, 20–40, 40+); signed before or after 2024-09-20; the project's later prices (median price per ping of its contracts from the second quarter after signing on, three to six months later at the earliest, against the contract's quarter: lower or higher by more than 3%, flat, or no later contracts) |
| Hypotheses | H1: cumulative cancellation rises with the vintage through 2024. H2: contracts whose project later sold for less cancel more |

## Results

1. **Later vintages cancel faster (H1 holds, with one flat step).** Within 180 days of signing, 0.35% of 2024 Q1 contracts were cancelled (s.e. 0.05), 0.57% of Q2, 0.79% of Q3, 0.76% of Q4 and 1.03% of 2025 Q1. Within a year: 0.62%, 1.02% and 1.50% for 2024 Q1 to Q3.
2. **Prices known first, cancellations after: H2 has support in direction only.** Contracts are placed by the project's price in the quarter after signing and followed from the end of that quarter. Over the next 180 days 0.73% were cancelled where the price had fallen by more than 3%, 0.61% where it held and 0.37% where it rose. Held against rose: 0.24 points (95% interval 0.07 to 0.41, whole projects redrawn 500 times). Fell against rose: 0.36 points (−0.07 to 0.81), on 21 cancellations in 2,002 contracts.
   The pre-registered split by all later prices gives 1.44% against 0.47%, but it looks ahead: 58% and 82% of those early cancellations came before the first later price existed. It is kept in `km_by_project_move.csv` and `timing_of_later_prices.csv` and carries no conclusion.
3. **Kaohsiung leads.** 1.54% within 180 days and 3.26% within 540 days, twice the seven-market rate (0.69% and 1.74%); New Taipei is lowest (0.47%, 0.93%). Kaohsiung also lost the most presale volume ([Presale volume and price](../2026-12_Presale-Volume-Price/)).
4. **Cheap homes and late signers.** Contracts up to NT$10 million cancel most (0.93% within 180 days, against 0.58% for NT$20–40 million). Contracts signed after 2024-09-20, under the new loan rules from the start, cancelled faster than those signed before (0.90% against 0.59% within 180 days).
5. **Cancellations come late.** The median observed cancellation came 145 days after signing (interquartile range 62–299), and the files have followed most contracts for less than a year: deliveries from 2026 onward have not reached the files yet.

**Reading.** The direction agrees with negative-equity cancellation, the presale form of strategic default (Guiso, Sapienza & Zingales, 2013): buyers walk when the project's price falls below theirs and when their loan at delivery is uncertain. Too few projects got cheaper for these data to prove it. The rates are lower bounds: they count only what the files have caught up with. An outside count for scale: Sinyi Realty, from the Ministry of the Interior's data, tallied 3,619 presale cancellations nationwide in 2025, a record.

## Files

| File | Holds |
| --- | --- |
| `data/km_by_vintage.csv`, `km_by_city.csv`, `km_by_band.csv`, `km_by_before_seventh.csv`, `km_by_project_move.csv` | Contracts, observed cancellations, cumulative share and standard error at 180, 365 and 540 days, contracts still followed |
| `data/km_after_price_news.csv`, `km_after_price_news_gaps.csv` | The same shares by the project's price in the quarter after signing, counted from the end of that quarter; gaps between groups with intervals |
| `data/timing_of_later_prices.csv` | Contracts cancelled within 180 days, and how many of them before the first later price |
| `data/cancellations_by_month.csv` | Observed cancellations by the month they happened |
| `data/delay_days.csv` | Days from signing to cancellation, observed cancellations |

## References

Guiso, L., Sapienza, P., & Zingales, L. (2013). The determinants of attitudes toward strategic default on mortgages. *Journal of Finance*, 68(4), 1473–1515.
Kaplan, E. L., & Meier, P. (1958). Nonparametric estimation from incomplete observations. *Journal of the American Statistical Association*, 53(282), 457–481.
Sinyi Realty (2026), presale cancellations from the Ministry of the Interior's real-price data, reported by Business Weekly: https://www.businessweekly.com.tw/business/blog/3022285
