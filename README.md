# Atlas

*台灣房市專題資料庫 (Taiwan Housing Studies Database): Taiwan's housing market from open government data, as district data, maps and studies.*

**Website:** [中文](https://zihjyunderek.github.io/Atlas/) | [English](https://zihjyunderek.github.io/Atlas/en/)

| At a glance | |
| --- | --- |
| Purpose | Clean Taiwan's open data on housing, people and incomes into comparable district figures, and study the market with them |
| Status | v0.4: 20 data items for 365 districts and towns, five studies, a website in Chinese and English; a transaction panel of 56 seasons (2012 Q4 to 2026 Q3); a PostGIS schema; transit study planned |
| Run | `uv sync --extra dev`, `uv run pytest`, `uv run python web/build.py` |
| Outputs | `web/` (the website, published with GitHub Pages), `web/data/` (every data item as CSV), `studies/{date}_{topic}/` (method, script and tables of each study) |
| Data | Government open data under the Open Government Data License, version 1.0; every source in [data/catalog.yaml](data/catalog.yaml) |

## Website

| Page | What it shows |
| --- | --- |
| [Home](https://zihjyunderek.github.io/Atlas/en/) | Every month of transactions in Taiwan since 2013, coloured by price per ping, and the studies |
| [Data](https://zihjyunderek.github.io/Atlas/en/data/) | Each data item on a district map: value or change over a year, any period, a range of values, one county or district; exports as CSV or PNG |
| [Studies](https://zihjyunderek.github.io/Atlas/en/studies/) | The studies, newest first, one new study a week |

Every page has a Chinese and an English copy at parallel addresses. The pages are static HTML and read without JavaScript; small scripts add the map, the controls and the moving figures. How they are built is in [web/README.md](web/README.md).

## Data items

| Theme | Items | Period | Source |
| --- | --- | --- | --- |
| Sales | Price per ping, total price, number of sales, sales per 1,000 households (from 2018 Q4), share up to NT$10 million, building age, floor area | 2013 Q4 to 2026 Q2 | Ministry of the Interior, actual price registration (實價登錄) |
| Presale | Price per ping, number of contracts | 2022 Q2 to 2026 Q2 | Ministry of the Interior, actual price registration |
| Rent | Whole-unit rent, gross yield | 2023 Q4 to 2026 Q2 | Ministry of the Interior, actual price registration |
| Affordability | Median income, price to income | 2012 to 2023 | Ministry of Finance, Fiscal Information Agency |
| Population | Population, density, shares aged 65 and over and 25 to 44, people per household | 2018 to November 2026 | Ministry of the Interior, Department of Household Registration |
| Credit | Rate and amount of new housing loans, national | January 2013 to October 2026 | Central Bank |

Market items cover the four quarters to each Q2 and Q4, so any two points compare whole years, and a median from fewer than 30 records is left blank. The files are [web/data/{ticker}.csv](web/data/), listed with units and definitions in both languages in [web/data/catalog.csv](web/data/catalog.csv); [web/data/places.csv](web/data/places.csv) gives the English name of every district.

## Studies

| Study | Question | Method | Status |
| --- | --- | --- | --- |
| [Volume falls first](studies/2026-12_Presale-Volume-Price/) (量先崩、價未動) | After the 2024 credit tightening, did presale prices fall with volume? | Project fixed-effect price index; 2024 H1 against 2026 H1 | [Published](https://zihjyunderek.github.io/Atlas/en/studies/volume-falls-first/) |
| [The NT$10 million ceiling](studies/2026-12_Price-Thresholds/) (千萬天花板) | What can the youth loan still buy, and do prices bunch at mortgage-rule thresholds? | Bunching estimation at notches (Kleven & Waseem, 2013) | [Published](https://zihjyunderek.github.io/Atlas/en/studies/the-ten-million-ceiling/) |
| [The cancellation cohorts](studies/2026-12_Presale-Cancellations/) (解約世代) | Which presale contracts are cancelled, and are recent vintages cancelling faster? | Kaplan–Meier with publisher-driven censoring | [Published](https://zihjyunderek.github.io/Atlas/en/studies/the-cancellation-cohorts/) |
| [Stocks up, homes down?](studies/2026-12_Stocks-and-Housing/) (股強房弱) | Does the stock market pull money out of housing? | Volume model with policy periods; local projections (Jordà, 2005) | [Published](https://zihjyunderek.github.io/Atlas/en/studies/stocks-up-homes-down/) |
| [Prices, rents and yields](studies/2026-12_Prices-and-Rents/) (六都房價、租金與租金收益率) | How far have prices moved in the six municipalities, and what do rents, presale contracts and building age add? | Medians per ping, parking taken out; gross yield | [Published](https://zihjyunderek.github.io/Atlas/en/studies/prices-rents-and-yields/) |
| [Home prices, 2013–2026](studies/2026-12_Price-Trend/) | How has the median price per ping moved for Taiwan and the six municipalities? | Quarterly medians, every city and county | Tables only |
| [Transit access and housing prices](studies/2026-12_Housing-Price-Transit/) | Does the premium of walking distance to a metro station differ across districts? | Hedonic model with MGWR | Planned |
| Ageing and access to care | How far are villages with many residents aged 65+ from the nearest hospital? | Two-step floating catchment area (Luo & Wang, 2003) | Idea |
| Building age and renewal pressure | Where do old buildings and active trading coincide? | Local Moran's I (Anselin, 1995) | Idea |

## Repository

```text
Atlas/
├── data/
│   ├── catalog.yaml      # every dataset: provider, URL, licence, frequency
│   ├── items.yaml        # the data items: names, units and definitions in both languages, colour breaks
│   ├── geo/              # district shapes for the maps
│   ├── raw/              # downloads, not in git
│   └── staged/           # cleaned tables; the transaction panels are rebuilt, not in git
├── src/atlas/
│   ├── catalog.py        # the catalogue and the downloader
│   ├── realprice.py, market.py, panel.py   # readers of the price registration, and the panel of the seven markets
│   ├── counties.py       # the same records for all 22 counties and cities
│   ├── population.py, geometry.py, items.py   # people, shapes, and the data items in web/data/
│   └── web/              # the website builder
├── studies/              # one folder per study: README, build.py, data/
├── web/                  # the website as published: pages, assets, data, fonts
├── db/                   # PostGIS schema, roles and setup
├── docs/                 # database setup, Search Console, maintenance log
├── evals/checks.md       # yes/no checks for each maintenance run
└── tests/
```

## Rebuild

```bash
uv sync --extra dev
uv run python -m atlas.panel        # downloads 56 seasons (about 660 MB) and stages the seven markets
uv run python -m atlas.counties     # stages all counties, a few minutes
uv run python -m atlas.population   # downloads about 330 MB of village records
uv run python -m atlas.items        # writes web/data/
uv run python web/build.py          # writes the pages
```

The last line alone rebuilds the pages from the tables in the repository.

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
