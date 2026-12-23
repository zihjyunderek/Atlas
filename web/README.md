# web

The Atlas website, published with GitHub Pages at https://zihjyunderek.github.io/Atlas/ (Settings, Pages, Source: GitHub Actions; `.github/workflows/pages.yml` deploys this folder on every push that changes it).

Chinese is the first language and keeps the root addresses; every page has an English copy under `en/`. The ZH and EN buttons switch between the two copies of the same page, and each page names the other as its `hreflang` alternate.

| File | What it is |
| --- | --- |
| `build.py` | Writes every page, the sitemap, the style sheet and the Chinese font: `uv run python web/build.py`, after a study or the data items rerun. The builder is in `src/atlas/web/` |
| `index.html` | Home: a bar for every month of transactions, and the band of studies |
| `data/index.html` | Data: the catalogue, the district map with its controls, the exports |
| `studies/index.html` | Studies, newest first |
| `studies/<slug>/index.html` | One page per study: abstract, background, analysis, findings, data and sources |
| `en/` | The same pages in English |
| `data/*.csv`, `data/js/` | The data items, written by `uv run python -m atlas.items`; the CSV and the script file of an item hold the same values |
| `assets/` | `atlas.css` (written by the builder from `src/atlas/web/style.css`) and four scripts, edited here: `atlas.js` for every page, `atlas-data.js` for maps, lines and exports, `home.js`, `data-page.js` |
| `sitemap.xml` | Both languages, each address listing its alternate; how to submit it is in `docs/google_seo.md` |
| `fonts/` | Source Serif 4 and JetBrains Mono (Latin), and `noto-serif-tc-atlas.woff2`, Noto Serif TC cut to the characters the pages use (SIL Open Font License, `fonts/LICENSE.txt`) |

## Writing

- Every sentence is written once in each language, side by side, as `t(english, chinese)`. Numbers are read from the study's tables, and an assertion guards each sentence whose wording depends on them, so a new data run that changes a finding stops the build.
- A new study is one module in `src/atlas/web/articles/`, a small figure and a row in `studies()` in `src/atlas/web/figures.py`. Its slug is its address in both languages and does not change once published.
- Studies come out one a week, on Sunday; a second study in the same week takes the Saturday, a third the Friday.
- A study is dated after the publisher last wrote its newest data file (`FILES_WRITTEN` in `src/atlas/web/figures.py`), after every rule it mentions, and after every study it links to; `tests/test_web.py` checks all three.
- A price, return or rule used to explain an outcome is one that was already known when the outcome happened; a split that uses later information says so beside the figure.
- `tests/test_web.py` checks that the pages here are the ones the tables give, that links lead somewhere, that both languages are complete and that the dates follow the rule above.

## Look

- The design follows zihjyunderek.github.io: sections set off by hairlines, one serif for words and numbers, justified paragraphs, and figures in charts, tables or sentences. Styles and fonts are kept in this repository, so either site can change without the other.
- Noto Serif TC is the Traditional Chinese face of Source Han Serif, the CJK companion of Source Serif 4, so Latin and Chinese on one line come from one design family. The full font (17 MB) is downloaded once into `data/raw/fonts/`, not in git; each build keeps only the characters the pages contain.
- Every page and its header and footer share one column, 56rem of content (`--max-w` in `src/atlas/web/style.css`), so the edges stay in place from tab to tab.
- Charts are SVG, drawn at three widths by the builder, and the page shows the one that fits. The small figures play when they come into view and again on hover; with reduced motion, or without script, they simply show.
