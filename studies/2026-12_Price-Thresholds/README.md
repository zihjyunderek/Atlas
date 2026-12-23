# The NT$10 million ceiling: what a youth loan still buys, and where prices bunch at mortgage lines

*千萬天花板：政策貸款門檻下的總價聚集與豪宅線斷層*

| Item | Value |
| --- | --- |
| Question | How much of the market can the NT$10 million youth home loan (新青安, from 2023-08-01) still finance, and do prices bunch below the thresholds in Taiwan's mortgage rules? |
| Data | Actual price registration (實價登錄) through `atlas.panel`: existing-home sales and presale contracts signed 2013-01 to 2026-07 in the seven markets (six municipalities, Hsinchu County, Hsinchu City); arm's length, cancelled contracts out, presale deliveries in the sales file out |
| Run | `uv run python -m atlas.panel`, then `uv run python studies/2026-12_Price-Thresholds/build.py` |
| Status | Done |

## The thresholds

| Threshold | Rule | Notch or kink |
| --- | --- | --- |
| NT$10 million | Youth-loan cap on the **loan**, 2023-08-01 to 2026-07-31, at up to 80% of the price; homes up to NT$12.5 million are financed in full at the subsidised rate | A kink in the subsidy, not in the price; also the round number buyers search by |
| High-priced home (高價住宅) | Taipei NT$70 million, New Taipei NT$60 million, elsewhere NT$40 million: loan-to-value cap 40%, then **30% from 2024-09-20** (seventh round), no grace period | A notch: one dollar over the line can halve the loan |

The sample ends on the last day of that youth loan. A new version took over on 1 August 2026 (up to NT$12 million for newly married couples, NT$15 million for families with children under age), and on 18 December 2026 the high-priced cap went back to 40% with each line NT$10 million higher; both are outside these data.

## Pre-registered design

| Item | Choice |
| --- | --- |
| Periods | P0 2021-01 to 2023-07 (before the youth loan); P1 2023-08 to 2024-09-19 (youth loan, high-priced LTV 40%); P2 2024-09-20 to 2026-07 (high-priced LTV 30%) |
| Estimator | Bunching (Chetty et al., 2011; Kleven & Waseem, 2013; Kleven, 2016): counts per NT$200,000 bin, a 7th-degree polynomial fitted outside the window, a dummy for bins starting on a round million; excess mass in units of the counterfactual count per bin; residual bootstrap, 500 draws |
| Windows | NT$10 million: NT$0.6 million below, 0.2 million above, fitted ±4 million. High-priced line: 2 million each side, fitted ±15 million, distances to each market's own line pooled |
| Placebos | NT$9, 11 and 12 million; for the high-priced line, the other markets' lines (e.g. NT$60 and 70 million in Taichung) |
| Hypotheses | H1: excess mass below NT$10 million rises in P1. H2: excess mass below the high-priced line exceeds its placebo and rises in P2 |

## Results

1. **The NT$10 million slice keeps shrinking.** In the seven markets, 66% of transactions were priced at NT$10 million or less in 2013, 48% in 2021 and 27% in 2024; 30% in 2026 (January to July). Homes the youth loan can finance in full (NT$12.5 million or less) fell from 75% to 42%. In Taipei, NT$10 million bought 21% of homes in 2013 and 6% in 2026.
2. **No bunching at NT$10 million (H1 rejected).** The excess mass below NT$10 million is zero in every period (−0.09, −0.09 and −0.05 bins, standard errors about 0.2), like the placebos, and none appears at NT$12.5 million. The cap limits the loan, not the price, and buyers above it borrow the rest at market rates.
3. **The high-priced line is a sharp notch.** Prices pile up just below the line in every period: 16.7 bins of excess mass in P0 (s.e. 1.7), 15.2 in P1 (1.1) and 12.1 in P2 (1.3), with 4 to 5 bins missing just above. The placebo lines show 0.1 to 1.3 bins, none significant. In price terms, buyers and sellers give up about NT$2.4 to 3.3 million of price range to stay under the line.
4. **The tighter notch did not deepen the bunching (H2, second part, rejected).** Excess mass fell from 16.7 to 12.1 bins when the LTV above the line was cut from 40% to 30%, while the share of homes at or above the line rose from 1.2% (2013) to 2.0% (2026). One reading, not tested here: buyers above the line increasingly pay cash, for whom the notch does not bind.

**Reading.** For the youth loan, the binding constraint is the price distribution, not the cap: prices moved away from it. For high-priced homes, the LTV notch shapes contracts as sharply as tax notches do (Best & Kleven, 2018), which makes the line a lever the central bank can move.

## Files

| File | Holds |
| --- | --- |
| `data/price_band_shares.csv` | Share at or below NT$10 and 12.5 million, share at or above the high-priced line, median price, by city and year |
| `data/bunching.csv` | Excess and missing mass, standard errors, by period and threshold (placebos included) |
| `data/histograms.csv` | Counts per NT$200,000 bin around NT$10 million and around the high-priced line, by period |

## References

Best, M. C., & Kleven, H. J. (2018). Housing market responses to transaction taxes: Evidence from notches and stimulus in the UK. *Review of Economic Studies*, 85(1), 157–193.
Chetty, R., Friedman, J. N., Olsen, T., & Pistaferri, L. (2011). Adjustment costs, firm responses, and micro vs. macro labor supply elasticities. *Quarterly Journal of Economics*, 126(2), 749–804.
Kleven, H. J. (2016). Bunching. *Annual Review of Economics*, 8, 435–464.
Kleven, H. J., & Waseem, M. (2013). Using notches to uncover optimization frictions and structural elasticities. *Quarterly Journal of Economics*, 128(2), 669–723.
