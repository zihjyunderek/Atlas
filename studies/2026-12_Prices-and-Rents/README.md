# Prices, rents and yields in the six municipalities, 2019–2026

| Item | Value |
| --- | --- |
| Question | How far have home prices moved in Taipei, New Taipei, Taoyuan, Taichung, Tainan and Kaohsiung since 2019, and what do rents, presale contracts and building age add to the picture? |
| Data | Actual price registration (實價登錄), 31 seasons from 2019 Q1 (108S1) to 2026 Q3 (115S3): existing sales, presale contracts and leases. Contracts signed from 2019-01-01 to 2026-06-30 |
| Records | 718,372 existing sales, 326,451 presale contracts, 149,252 whole-unit leases after cleaning |
| Run | `uv run python studies/2026-12_Prices-and-Rents/build.py` (downloads what is missing into `data/raw/`, about 450 MB) |
| Outputs | `data/*.csv`, listed below |
| Status | Done, 2026-12-14 |

## Method

- **Records kept.** Arm's-length sales of homes (high-rise, mid-rise, walk-up, house) registered for residential use. Dropped: special-relationship sales, presale completions and parking-only deals in the existing-sales file, cancelled presale contracts, and the top and bottom 1% of unit prices in each city and year.
- **Unit price.** NT$ per ping (3.3058 m²) of floor area, parking taken out: when a record lists a parking space with its own price, that price and area are removed first; a record with parking area but no parking price is dropped. Floor area is the registered area, which in Taiwan includes a share of common space.
- **Rents.** Whole-unit leases only (`出租型態` = 整棟(戶)出租). Leases filed before 2021 carry no rental type, so rents start in 2021 for Taoyuan and in 2023 for the other cities, when filings become numerous. Leases are registered when an agent or a rental-management business handles them, so they cover only part of the rental market.
- **Gross yield.** 12 × median monthly rent per ping ÷ median price per ping, in the same city (or district) and period. It is a ratio of medians, before costs and vacancy.
- **Small cells.** A median from fewer than 30 records is left blank.

## Results

| Table | What it holds |
| --- | --- |
| `city_year.csv` | Median price per ping of existing homes and presale contracts, median rent, gross yield and the change since 2019, by city and year (2026 = January to June) |
| `city_quarter.csv` | Median price per ping of existing homes by city and quarter |
| `district_latest.csv` | Median price, rent and gross yield by district, 2025 Q3 to 2026 Q2 |
| `age_profile.csv` | Median price by building age, 2025 Q3 to 2026 Q2, and the gap to homes up to five years old |
| `presale_premium.csv` | Presale contracts against existing homes up to five years old, 2025 Q3 to 2026 Q2 |

1. **The south rose most.** From 2019 to the first half of 2026 the median price per ping of existing homes rose 58% in Tainan, 57% in Kaohsiung and 38% in Taipei. Kaohsiung peaked in 2024 (NT$290,000 per ping) and was 12% lower in 2025.
2. **Rents lag prices.** Gross yields fell in every city from 2023 to 2026: Taipei from 1.84% to 1.59%, Taichung from 2.63% to 2.47%. Taipei's districts run from 1.37% (Zhongzheng) to 2.17% (Zhongshan).
3. **Presale is priced above new homes.** Over the last four quarters a presale contract cost 52% more per ping than an existing home up to five years old in Taichung, and 8% more in Taipei.
4. **Age discount.** Homes 30 to 40 years old sell 33% to 46% below homes up to five years old in the same city.
