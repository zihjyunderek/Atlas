# Maintenance log

Newest first. One entry per scheduled run: date, checks (evals/checks.md), what changed, what needs Derek.

| Date | Checks | Changes | Needs Derek |
| --- | --- | --- | --- |
| 2026-12-23 | 1-8 yes | Website redesigned: Home, Data and Studies in Chinese and English, built by `src/atlas/web/`. Data items: 20 items for 365 districts and towns (`atlas.counties`, `atlas.population`, `atlas.geometry`, `atlas.items`), five new datasets in the catalogue. Studies follow one form, dated one a week on Sunday, then Saturday and Friday. Look-ahead review of the studies: Presale Cancellations now splits contracts by prices known before the cancellations are counted, and the threefold gap of the old split carries no conclusion; Stocks and Housing adds the model with the return ending a month earlier; the youth loan's end (2026-07-31) and the loosening of 2026-03-20 are stated. README corrections in Stocks and Housing (local projections, rolling correlation, policy rate) and Presale Volume and Price (policy rate) | Publish the repository; submit the sitemap again (`docs/google_seo.md`) |
| 2026-12-15 | 1-6 yes | Transaction panel `atlas.panel` (56 seasons, 2012 Q4 to 2026 Q3, seven markets, cancellations with their censoring date); four studies on the 2024–2026 credit tightening (presale volume and price, price thresholds, presale cancellations, stocks and housing); `web/` study pages | Review the studies; enable GitHub Pages (Settings, Pages, source GitHub Actions) |
| 2026-12-14 | 1-6 yes | Study 1 (prices, rents and yields 2019–2026): `atlas.market` readers and tests, 31 seasons downloaded, real-price URL confirmed | Review the study's results |
| 2026-12-01 | 1-6 yes | v0.1 created: catalogue, PostGIS schema, real-price parser, first study plan | Licence; confirm download URLs on first run |
