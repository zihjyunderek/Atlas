# web

The Atlas study pages, published with GitHub Pages at https://zihjyunderek.github.io/Atlas/ (once Pages is set to "GitHub Actions" in the repository settings; `.github/workflows/pages.yml` deploys this folder on every push that changes it).

| File | What it is |
| --- | --- |
| `build.py` | Writes every page and the sitemap from the studies' own tables (`studies/*/data/*.csv`): `uv run python web/build.py` after a study reruns |
| `index.html` | Home: the quarterly price trend for Taiwan and the six municipalities, and the newest studies |
| `studies/index.html` | Every study, newest first |
| `studies/<slug>/index.html` | One article per study, contents in the left rail, figures drawn as inline SVG |
| `sitemap.xml` | For search engines; how to submit it is in `docs/google_seo.md` |
| `fonts/` | Source Serif 4 and JetBrains Mono, the typefaces of zihjyunderek.github.io (SIL Open Font License, `fonts/LICENSE.txt`) |

The pages are static: no script, no request outside this folder. They follow the personal site's design: sections set off by hairlines on the graph paper, one serif for words and numbers, justified paragraphs, and no big-number tiles (a figure goes into a chart or a sentence). A new study is one function in `build.py` that returns a `Study`; its slug is its address, so it does not change once published.

Phase 2, still to come: maps drawn from vector tiles exported from PostGIS at build time, so the public site stays static and holds no database credentials.
