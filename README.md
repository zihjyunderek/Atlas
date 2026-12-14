# Atlas

*Taiwan's cities, housing and access, built from open government data into one spatial database.*

| At a glance | |
| --- | --- |
| Purpose | A PostgreSQL + PostGIS database of Taiwan urban, property and access data, with studies and interactive maps built on it |
| Status | v0.3: dataset catalogue, schema, readers for sales, presale contracts and rents, a transaction panel of 56 seasons (2012 Q4 to 2026 Q3); five studies done, the four newest on the 2024–2026 credit tightening; transit study planned |
| Run | `uv sync --extra dev`, `uv run pytest`, `uv run python db/00_setup.py` |
| Outputs | `studies/{date}_{topic}/` (README, build script, data), `web/` (the study pages: https://zihjyunderek.github.io/Atlas/, by GitHub Pages) |
| Data | Government open data under the Open Government Data License, version 1.0; every source in [data/catalog.yaml](data/catalog.yaml) |

## What it holds

| Layer | Content | Source |
| --- | --- | --- |
| Transactions | Existing-home sales, presale contracts and leases from the actual price registration, cleaned of special-relationship deals; one panel of every residential sale and presale contract in the seven markets since 2012 Q4 (`atlas.panel`) | Ministry of the Interior (實價登錄) |
| Stock market | TAIEX daily close and traded value, a study input | Taiwan Stock Exchange |
| Boundaries | Village polygons in TWD97 / TM2 (EPSG:3826) | National Land Surveying and Mapping Center |
| Population | Population, ages 65+, households by village and month | SEGIS |
| Access | Metro, rail and bus stations; medical facilities | TDX; Ministry of Health and Welfare |

## Studies

| Study | Question | Method | Status |
| --- | --- | --- | --- |
| [Home prices, 2013–2026](studies/2026-12_Price-Trend/) | How has the median price per ping moved for Taiwan and the six municipalities? | Quarterly medians, every city and county; the chart on the web home page | Done |
| [Prices, rents and yields, 2019–2026](studies/2026-12_Prices-and-Rents/) | How far have prices moved in the six municipalities, and what do rents, presale contracts and building age add? | Medians per ping, parking taken out; gross yield | Done |
| [Volume falls first](studies/2026-12_Presale-Volume-Price/) (量先崩、價未動) | After the 2024 credit tightening, did presale prices fall with volume? | Project fixed-effect price index; 2024 H1 against 2026 H1 | Done |
| [The NT$10 million ceiling](studies/2026-12_Price-Thresholds/) (千萬天花板) | What can the youth loan still buy, and do prices bunch at mortgage-rule thresholds? | Bunching estimation at notches (Kleven & Waseem, 2013) | Done |
| [The cancellation cohorts](studies/2026-12_Presale-Cancellations/) (解約世代) | Which presale contracts are cancelled, and are recent vintages cancelling faster? | Kaplan–Meier with publisher-driven censoring | Done |
| [Stocks up, homes down?](studies/2026-12_Stocks-and-Housing/) (股強房弱) | Does the stock market pull money out of housing? | Local projections (Jordà, 2005) with policy periods | Done |
| [Transit access and housing prices](studies/2026-12_Housing-Price-Transit/) | Does the premium of walking distance to a metro station differ across districts? | Hedonic model with MGWR | Planned |
| Ageing and access to care | How far are villages with many residents aged 65+ from the nearest hospital? | Two-step floating catchment area (Luo & Wang, 2003) | Idea |
| Building age and renewal pressure | Where do old buildings and active trading coincide? | Local Moran's I (Anselin, 1995) | Idea |

## Repository

```text
Atlas/
├── data/
│   ├── catalog.yaml      # every dataset: provider, URL, licence, frequency
│   ├── raw/              # downloads, not in git (rebuilt by the downloader)
│   └── staged/           # cleaned Parquet; real_price/ is the transaction panel (rebuilt, not in git)
├── db/migrations/        # PostGIS schema and least-privilege roles
├── src/atlas/            # catalogue, downloader, real-price readers (realprice, market), transaction panel (panel)
├── studies/              # one folder per study: notebook, deck, data/
├── web/                  # the study pages (static HTML, GitHub Pages)
├── evals/checks.md       # yes/no checks for scheduled maintenance
├── tests/
└── db/00_setup.py        # creates the database on the local PostgreSQL + PostGIS, applies db/migrations
```

## Database

```bash
cp .env.example .env              # set the password
uv run python db/00_setup.py      # database atlas on localhost:5432 (native PostgreSQL + PostGIS: docs/database_setup.md)
```

Geometries are stored in EPSG:3826 (metres), so distances and areas are computed in a projected system. Applications connect through `atlas_reader`; loaders through `atlas_writer`; neither can change the schema.

## Data policy

Only open government data and published methods. Raw downloads stay out of git; each download writes a provenance record (URL, size, SHA-256, provider, licence, date) next to the file.

## License

Code: BSD 3-Clause (`LICENSE.txt`). Data: each source keeps its own licence, recorded in `data/catalog.yaml`; the government sources are under the Open Government Data License, version 1.0 (政府資料開放授權條款－第 1 版).
