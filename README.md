# Atlas

*Taiwan's cities, housing and access, built from open government data into one spatial database.*

| At a glance | |
| --- | --- |
| Purpose | A PostgreSQL + PostGIS database of Taiwan urban, property and access data, with studies and interactive maps built on it |
| Status | v0.2: dataset catalogue, schema, readers for sales, presale contracts and rents; first study done (prices, rents and yields 2019–2026); transit study planned |
| Run | `uv sync --extra dev`, `uv run pytest`, `uv run python db/00_setup.py` |
| Outputs | `studies/{date}_{topic}/` (notebook, deck, data), `web/` (static site, phase 2) |
| Data | Government open data under the Open Government Data License, version 1.0; every source in [data/catalog.yaml](data/catalog.yaml) |

## What it holds

| Layer | Content | Source |
| --- | --- | --- |
| Transactions | Existing-home sales, presale contracts and leases from the actual price registration, cleaned of special-relationship deals | Ministry of the Interior (實價登錄) |
| Boundaries | Village polygons in TWD97 / TM2 (EPSG:3826) | National Land Surveying and Mapping Center |
| Population | Population, ages 65+, households by village and month | SEGIS |
| Access | Metro, rail and bus stations; medical facilities | TDX; Ministry of Health and Welfare |

## Studies

| Study | Question | Method | Status |
| --- | --- | --- | --- |
| [Prices, rents and yields, 2019–2026](studies/2026-12_Prices-and-Rents/) | How far have prices moved in the six municipalities, and what do rents, presale contracts and building age add? | Medians per ping, parking taken out; gross yield | Done |
| [Transit access and housing prices](studies/2026-12_Housing-Price-Transit/) | Does the premium of walking distance to a metro station differ across districts? | Hedonic model with MGWR | Planned |
| Ageing and access to care | How far are villages with many residents aged 65+ from the nearest hospital? | Two-step floating catchment area (Luo & Wang, 2003) | Idea |
| Building age and renewal pressure | Where do old buildings and active trading coincide? | Local Moran's I (Anselin, 1995) | Idea |

## Repository

```text
Atlas/
├── data/
│   ├── catalog.yaml      # every dataset: provider, URL, licence, frequency
│   ├── raw/              # downloads, not in git (rebuilt by the downloader)
│   └── staged/           # cleaned Parquet
├── db/migrations/        # PostGIS schema and least-privilege roles
├── src/atlas/            # catalogue, downloader, real-price readers (realprice, market)
├── studies/              # one folder per study: notebook, deck, data/
├── web/                  # Astro site (phase 2)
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
