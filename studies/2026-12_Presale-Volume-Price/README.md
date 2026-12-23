# Volume falls first: presale prices hold while contracts collapse, 2024–2026

*量先崩、價未動：信用緊縮下預售市場的價量背離*

| Item | Value |
| --- | --- |
| Question | After the August 2024 moral suasion on bank property lending and the September 2024 seventh round of credit controls, did presale prices fall with volume, or did volume take the whole adjustment? |
| Data | Actual price registration (實價登錄), 56 seasons from 2012 Q4 (101S4) to 2026 Q3 (115S3), through the transaction panel (`atlas.panel`): presale contracts signed 2019-01 to 2026-07 and existing-home sales signed 2019-01 to 2026-06 in Taipei, New Taipei, Taoyuan, Taichung, Tainan, Kaohsiung, Hsinchu County and Hsinchu City (the seven markets: Hsinchu County and City count as one) |
| Records | 365,109 presale contracts, 957,088 existing-home sales (arm's length, residential) |
| Run | `uv run python -m atlas.panel`, then `uv run python studies/2026-12_Presale-Volume-Price/build.py` |
| Status | Done |

## Pre-registered design

Fixed before the estimates; the monthly counts of presale contracts had been looked at.

| Item | Choice |
| --- | --- |
| Comparison | 2024 H1 (before the August 2024 suasion) against 2026 H1, the same calendar months, so seasonality cancels |
| Volume | Contracts signed per period (cancelled contracts included: a signing is a signing) |
| Price | NT$ per ping of floor area, parking taken out; cancelled contracts out; 1% tails cut by city and year |
| Quality adjustment | Presale: log price on month dummies, log floor area and rooms, with **project fixed effects** (a building compared with itself, projects with 5 or more contracts). Existing homes: month dummies, age, age², building type and log floor area, with district fixed effects |
| Hypothesis | H1: presale volume falls by more than half while the quality-adjusted presale price falls by less than 5% |

## Results

1. **Volume took the adjustment.** Presale contracts in the seven markets fell 77% from 2024 H1 to 2026 H1 (59,739 to 13,642); existing-home sales fell 50% (77,323 to 38,810). Kaohsiung lost 90% of its presale contracts, Taichung 85%, Tainan 84%; Taipei lost 37%.
2. **Prices did not fall.** Over the same two years the quality-adjusted presale index rose in every market, from 4.0% (Hsinchu City) to 10.9% (Taoyuan). The existing-home index moved between −2.4% (Taichung) and +4.8% (Hsinchu County). H1 holds.
3. **Price growth stalled rather than reversed.** In the boom year (2023 H1 to 2024 H1) the existing-home index rose 7.9% (Taipei) to 17.6% (Hsinchu County); in the two years since, at most 4.8%.
4. **Raw medians mislead.** The seven-market median presale price rose 33.7%, more than the raw median of any single market (at most 22.5%, Hsinchu County) and three times the largest quality-adjusted rise, because the mix moved north: Taipei and New Taipei were 20% of contracts in 2024 H1 and 41% in 2026 H1.
5. **The collapse is broad.** Of 90 districts with 100 or more contracts in 2024 H1, 84% lost at least half of them. Of the 68 with enough contracts for a 2026 H1 median, 18% saw the median fall. Where the price level sat within its city hardly predicts the volume loss (Spearman 0.10); districts that lost more volume did see weaker prices (Spearman 0.32).

**Reading.** Down-payment and credit constraints cut the number of buyers who can transact (Stein, 1995), while sellers who need not sell hold their asking prices (Genesove & Mayer, 2001). In presale the seller is a developer with construction loans and a schedule, so prices stop rising before they fall; the adjustment shows up first in volume, in launches deferred and in cancellations ([Presale cancellations](../2026-12_Presale-Cancellations/)).

## Caveats

- Within a project, later units are often priced higher as construction advances; the project index includes that drift. It slowed after 2024 but did not turn negative.
- The 2026 H1 presale count is final; contracts signed in August 2026 were still being filed in 115S3 and are left out.
- The credit tightening studied here is quantitative (loan-to-value caps, no grace periods, bank lending targets). The central bank's policy rate was raised in 2024 Q1 and held at 2% from 2024 Q2 to the end of the window.
- 2026 H1 already holds one small loosening: the cap on second homes went from 50% to 60% on 20 March 2026. The next one (to 70%, decided on 17 September 2026) and the rate rise and further loosening of 18 December 2026 came after these data.

## Files

| File | Holds |
| --- | --- |
| `data/monthly.csv` | Presale contracts and existing-home sales, and their median price per ping, by city and month |
| `data/index.csv` | Quality-adjusted presale and existing-home indices by city and month (2024 H1 = 100) |
| `data/city_change.csv` | 2024 H1 against 2026 H1 by city: volume, raw median and index changes |
| `data/district_change.csv` | Presale volume and median price by district, both periods, with the district's price level relative to its city |
| `data/summary.csv` | District shares and the two Spearman correlations |

## References

Genesove, D., & Mayer, C. (2001). Loss aversion and seller behavior: Evidence from the housing market. *Quarterly Journal of Economics*, 116(4), 1233–1260.
Stein, J. C. (1995). Prices and trading volume in the housing market: A model with down-payment effects. *Quarterly Journal of Economics*, 110(2), 379–406.
