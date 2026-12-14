# web

The Atlas study pages, published with GitHub Pages at https://zihjyunderek.github.io/Atlas/ (Settings, Pages, Source: GitHub Actions; `.github/workflows/pages.yml` deploys this folder on every push that changes it).

Chinese is the first language and keeps the root addresses; every page has an English copy under `en/`. The ZH and EN buttons in the top bar switch between the two copies of the same page, and each page names the other as its `hreflang` alternate.

| File | What it is |
| --- | --- |
| `build.py` | Writes every page, the sitemap and the Chinese font from the studies' own tables (`studies/*/data/*.csv`): `uv run python web/build.py` after a study reruns. Every sentence is written once in each language as `t(english, chinese)` |
| `index.html`, `en/index.html` | Home: the quarterly price trend for Taiwan and the six municipalities, and the newest studies, on one screen |
| `studies/index.html`, `en/studies/index.html` | Every study, newest first |
| `studies/<slug>/index.html`, `en/studies/<slug>/index.html` | One article per study, contents in the left rail, figures drawn as inline SVG |
| `sitemap.xml` | Both languages, each address listing its alternate; how to submit it is in `docs/google_seo.md` |
| `fonts/` | Source Serif 4 and JetBrains Mono (Latin), and `noto-serif-tc-atlas.woff2`, Noto Serif TC cut to the characters the pages use (SIL Open Font License, `fonts/LICENSE.txt`) |

**Typefaces.** Noto Serif TC is the Traditional Chinese face of Source Han Serif, the CJK companion of Source Serif 4, so Latin and Chinese on one line come from one design family. Latin letters and figures come from Source Serif 4, Chinese characters and punctuation from Noto Serif TC. The full variable font (17 MB) is downloaded once into `data/raw/fonts/` (gitignored); each build keeps only the characters the pages contain, weights 400 to 700, about 160 kB. Chinese body text is set at weight 450 in the main ink colour, with line height 1.9.

**Look.** The pages copy the design of zihjyunderek.github.io: sections set off by hairlines on the graph paper, one serif for words and numbers, justified paragraphs, and no big-number tiles (a figure goes into a chart or a sentence). The colours, layout and fonts are copied into this folder, so Atlas does not depend on the personal site's repository and either can change without the other.

The pages are static: no script, no request outside this folder. A new study is one function in `build.py` that returns a `Study`; its slug is its address in both languages, so it does not change once published.

Phase 2, still to come: maps drawn from vector tiles exported from PostGIS at build time, so the public site stays static and holds no database credentials.
