# Getting the Atlas pages into Google

The Atlas pages live at https://zihjyunderek.github.io/Atlas/, a folder of the personal site's host. Google treats them as part of `zihjyunderek.github.io`, so the Search Console property that already covers the personal site covers Atlas too. Nothing needs to be verified again.

## What the pages already carry

| Item | Where |
| --- | --- |
| Title and description | `<title>` and `<meta name="description">` on every page, written by `web/build.py` |
| Canonical address | `<link rel="canonical">`, always `https://zihjyunderek.github.io/Atlas/...` with a trailing slash |
| Social cards | Open Graph and Twitter tags (title, description, address) |
| Structured data | JSON-LD: `WebSite` and `Dataset` on Home, `CollectionPage` on Studies, `Article` and `BreadcrumbList` on each study; the author is the same `Person` (`https://zihjyunderek.github.io/#person`) as on the personal site |
| Sitemap | `web/sitemap.xml`, rebuilt with the pages; every study's date is its `lastmod` |
| robots.txt | Only the host root counts, so it lives in the personal site (`public/robots.txt`), which lists both sitemaps |
| Links | Atlas links to the personal site in its top bar; the personal site's Atlas project page links to the study site |

## Steps in Search Console (once)

1. Open https://search.google.com/search-console and pick the property `https://zihjyunderek.github.io/` (URL prefix). A domain property is not possible on `github.io`, so the URL-prefix property is the one to use.
2. **Sitemaps** (left menu, under Indexing). In "Add a new sitemap" type `Atlas/sitemap.xml` and press Submit. The status should read "Success" within a day, with 7 pages discovered.
3. **URL inspection** (search bar at the top). Paste `https://zihjyunderek.github.io/Atlas/` and press Enter. When it says "URL is not on Google", press **Request indexing**. Repeat for `https://zihjyunderek.github.io/Atlas/studies/`. The study pages are found from there and from the sitemap; request them one by one only if they are still missing after a week.
4. **Test live URL** in the same view, then **View tested page > More info**: the page resources should all load, and the structured-data panel should list Article or Dataset with no errors.
5. Optional: run one study page through https://search.google.com/test/rich-results to see the structured data as Google reads it.

## After each change

- Rebuild and push: `uv run python web/build.py`, commit `web/`, push. The Pages workflow deploys within a few minutes and the sitemap's dates move with the studies.
- A new study page is picked up from the sitemap on Google's next visit. To hurry it, inspect its address and press Request indexing.
- Check **Pages** (under Indexing) now and then: "Crawled, currently not indexed" on a new page usually clears within weeks; "Duplicate without user-selected canonical" means an address without the trailing slash was linked somewhere.

## What not to do

- Do not add a second `robots.txt` under `Atlas/`: crawlers read only the one at the host root.
- Do not change a study's slug once it is indexed: the address is its identity in search. If one must change, keep a page at the old address that links to the new one.
