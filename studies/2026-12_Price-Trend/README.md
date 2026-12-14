# Home prices in Taiwan and the six municipalities, 2013–2026

| Item | Value |
| --- | --- |
| Question | How has the median price per ping of existing homes moved, quarter by quarter, for Taiwan as a whole and for each of the six municipalities? |
| Data | Actual price registration (實價登錄), every city and county, the 56 seasons of `atlas.panel` (101S4 to 115S3). Contracts signed from 2013-01-01 to 2026-06-30 |
| Records | 1,777,837 existing sales after cleaning |
| Run | `uv run python -m atlas.panel` once (downloads the seasons), then `uv run python studies/2026-12_Price-Trend/build.py`; staging resumes across runs if it stops at its time budget |
| Outputs | `data/quarterly.csv`: place, quarter, median price per ping, sales counted |
| Used by | The price chart on the Atlas home page (`web/build.py`) |
| Status | Done, 2026-12-15 |

## Method

- **Records kept.** Arm's-length existing-home sales with a unit price, in every city and county; special-relationship sales and presale completions dropped, as in `atlas.panel`.
- **Unit price.** NT$ per ping of floor area with the parking space's price and area taken out (`atlas.panel.read_season`).
- **Tails.** The top and bottom 1% of unit prices cut in each place and year (`atlas.market.trim`).
- **Taiwan.** The median of all sales in the country, so places with more sales weigh more. It is not an average of city medians.
- **Small cells.** A quarter with fewer than 30 sales is left blank.

The staged extracts (one compact Parquet per season, `data/staged/real_price_tw/`) are not in git; the raw seasons are in `data/raw/real_price/`.
