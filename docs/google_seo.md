# Getting the Atlas pages into Google

Atlas is its own site: its own repository, deployment and pages. It shares the host `zihjyunderek.github.io` with the personal site only because GitHub Pages serves a project repository at `<user>.github.io/<repository>/`. Search Console therefore keeps Atlas in its own URL-prefix property, `https://zihjyunderek.github.io/Atlas/`, with its own reports.

## What the pages already carry

| Item | Where |
| --- | --- |
| Languages | Chinese at the root addresses (`/Atlas/...`), English under `/Atlas/en/...`; `<html lang>` is `zh-Hant-TW` or `en` |
| Language alternates | Every page lists both copies and an `x-default` (the Chinese one) as `<link rel="alternate" hreflang>`; the sitemap repeats them |
| Title and description | `<title>` and `<meta name="description">` in the page's language, written by `src/atlas/web/pages.py` |
| Canonical address | `<link rel="canonical">` to the page itself, always with a trailing slash; the two language copies are alternates, not duplicates |
| Social cards | Open Graph (with `og:locale` and its alternate) and Twitter tags |
| Structured data | JSON-LD: `WebSite` on Home, `DataCatalog` with one `Dataset` per item on Data (each description 50 to 5,000 characters, the limit Google sets; `tests/test_web.py` checks it), `CollectionPage` on Studies, `Article` and `BreadcrumbList` on each study, with `inLanguage`; the author is the same `Person` (`https://zihjyunderek.github.io/#person`) as on the personal site |
| Sitemap | `web/sitemap.xml`: 16 addresses (8 pages in two languages), rebuilt with the pages; `lastmod` is the day the pages last changed (`REVISED` in `pages.py`) |
| robots.txt | Crawlers read only the one at the host root, so it lives in the personal site (`public/robots.txt`) and lists the Atlas sitemap too |
| Links | Atlas links to the personal site in its top bar; the personal site's Atlas project page links to the study site |

## Steps in Search Console (once)

1. **Add the property.** Open https://search.google.com/search-console, open the property menu, **Add property**, choose **URL prefix** and enter `https://zihjyunderek.github.io/Atlas/` (capital A, trailing slash). It sits under the verified `https://zihjyunderek.github.io/` property, so Google verifies it with the same HTML file; nothing is added to this repository. If it asks for verification anyway, choose **HTML file** and put the file in `web/`.
2. **Sitemaps** (left menu, under Indexing), in the Atlas property. The box already holds `https://zihjyunderek.github.io/Atlas/`; type `sitemap.xml` and press Submit. The status should read "Success" within a day, with 16 pages discovered. Do not submit it again in the personal site's property.
3. **URL inspection** (search bar at the top), in the Atlas property. Paste each address, and when it says "URL is not on Google", press **Request indexing**: `https://zihjyunderek.github.io/Atlas/`, `.../Atlas/data/`, `.../Atlas/studies/`, then the five study pages. The English copies are found through the alternates and the sitemap; request them only if they are still missing after a week.
4. **Test live URL** in the same view, then **View tested page > More info**: the page resources should all load, and the structured-data panel should list Article or Dataset with no errors.
5. Optional: run one study page through https://search.google.com/test/rich-results to see the structured data as Google reads it.

The personal site's property still includes every `/Atlas/` address, because it covers everything under its prefix. To read the personal site alone there, filter **Performance** by page and exclude URLs containing `/Atlas/`.

## After the repository is deleted and created again

The property, its verification and its history stay, because they belong to the address and not to the repository. The site answers 404 until the first deploy finishes, usually a few minutes. Afterwards open **Sitemaps**, submit `sitemap.xml` again so that Google reads the new Data page, and request indexing for `.../Atlas/data/`.

## After each change

- Rebuild and push: `uv run python web/build.py`, commit `web/`, push. The Pages workflow deploys within a few minutes and the sitemap's dates follow `REVISED` in `src/atlas/web/pages.py`, set to the day of the change.
- A new study page is picked up from the sitemap on Google's next visit. To hurry it, inspect its address in the Atlas property and press Request indexing.
- Check **Pages** (under Indexing) now and then: "Crawled, currently not indexed" on a new page usually clears within weeks; "Duplicate without user-selected canonical" means an address without the trailing slash was linked somewhere.

## When Search Console reports a structured-data issue

- An address under `/Atlas/` is reported twice, in the Atlas property and in the personal site's, because the personal property covers everything under its prefix. The page to fix is here in both cases; the personal site carries no `Dataset`.
- 2026-12-15, "Invalid string length in field description": the Chinese Home of that day described its one `Dataset` in 42 characters. Since 2026-12-23 the datasets are on Data, described by `described()` in `src/atlas/web/pages.py`.
- After the fix is live: open the report (**Datasets**, under Enhancements) in each property, open the issue and press **Validate fix**. The check takes up to two weeks. The markup is read by Google Dataset Search; the pages' ordinary search results do not depend on it.

## What not to do

- Do not add a second `robots.txt` under `Atlas/`: crawlers read only the one at the host root.
- Do not change a study's slug once it is indexed: the address is its identity in search, in both languages. If one must change, keep a page at the old address that links to the new one.
