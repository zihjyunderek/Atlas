"""The website: both languages, addresses, links, dates, and pages that match the tables they come from."""

import calendar
import datetime as dt
import json
import re
from html.parser import HTMLParser

import pytest

from atlas.web import figures, lang, pages

WEB = pages.WEB


class Links(HTMLParser):
    def __init__(self, text: str) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        self.links += [a[k] for k in ("href", "src") if a.get(k)]


@pytest.fixture(scope="module")
def built():
    return pages.build()


@pytest.fixture(scope="module")
def html(built):
    return {k: v for k, v in built.items() if k.endswith(".html")}


def shown(text: str) -> str:
    """The part of a page a reader sees: no head, no scripts."""
    return re.sub(r"<script.*?</script>|<head>.*?</head>", "", text, flags=re.S)


def test_every_page_has_both_languages(html):
    zh = {k for k in html if not k.startswith("en/")}
    assert len(zh) == 8 and {f"en/{k}" for k in zh} == set(html) - zh
    for k, text in html.items():
        other = pages.BASE + (k[3:] if k.startswith("en/") else f"en/{k}").removesuffix("index.html")
        assert f'<link rel="canonical" href="{pages.BASE + k.removesuffix("index.html")}">' in text
        assert f'href="{other}">' in text and 'hreflang="x-default"' in text


def test_the_files_in_web_are_the_ones_the_tables_give(built):
    stale = [k for k, text in built.items() if (WEB / k).read_text(encoding="utf-8") != text]
    assert not stale, f"run `uv run python web/build.py`: {stale}"


def test_links_inside_the_site_lead_somewhere(html):
    parsed = {k: Links(text) for k, text in html.items()}
    for k, page in parsed.items():
        for link in page.links:
            if re.match(r"https?:|mailto:", link):
                continue
            path, _, anchor = link.partition("#")
            target = (WEB / k).parent / path if path else WEB / k
            target = target / "index.html" if target.is_dir() else target
            assert target.is_file(), f"{k}: {link}"
            name = target.resolve().relative_to(WEB.resolve()).as_posix()
            if anchor:                                       # on the Data page an anchor names a data item
                item = name.endswith("data/index.html") and f'data-item="{anchor}"' in html[name]
                assert item or anchor in parsed[name].ids, f"{k}: {link}"


def test_english_pages_are_in_english(html):
    for k, text in html.items():
        if k.startswith("en/"):
            # the Chinese titles are marked with their language
            left = re.sub(r'<(\w+)[^>]*lang="zh-Hant-TW"[^>]*>.*?</\1>', "", shown(text), flags=re.S)
            assert not re.findall(r"[\u4e00-\u9fff]+", left), k


def test_house_rules(html):
    for k, text in html.items():
        assert not {"\u00b7", "\u30fb"} & set(text), f"{k}: middle dot"
        assert not re.search(r"#[0-9A-Fa-f]{6}\b", shown(text)), f"{k}: colour outside the style sheet"
        assert not re.search(r">nan|>None<", text), k


def test_dataset_markup_is_one_google_accepts(html):
    """Search Console, 2026-12-15: a Dataset description outside 50 to 5,000 characters is an invalid item."""
    for k in ("data/index.html", "en/data/index.html"):
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html[k], re.S)
        items = next(b for b in map(json.loads, blocks) if b["@type"] == "DataCatalog")["dataset"]
        assert items and all(50 <= len(i["description"]) <= 5000 for i in items), k
        assert len({i["name"] for i in items}) == len(items), f"{k}: two datasets with one name"


def test_studies_come_out_at_weekends_one_a_day():
    days = [dt.date.fromisoformat(s.date) for s in figures.studies()]
    assert days == sorted(set(days), reverse=True)
    for d in days:                                   # Sunday first, then the Saturday, then the Friday
        assert d.weekday() == 6 or (d.weekday() in (4, 5) and d + dt.timedelta(days=1) in days)


def test_every_page_shares_one_column(html):
    css = (pages.WEB / "assets" / "atlas.css").read_text(encoding="utf-8")
    assert css.count("--max-w:") == 1 and css.count("max-width: var(--max-w)") == 1
    assert not any("<body class" in text for text in html.values())


def test_no_study_looks_ahead(html):
    """A study is dated after its data were written, after every day it names, and after every study it links to."""
    dates = {s.slug: s.date for s in figures.studies()}
    months = {m: i for i, m in enumerate(calendar.month_name) if m}
    assert min(dates.values()) > figures.FILES_WRITTEN and max(dates.values()) <= pages.REVISED
    for path, page in html.items():
        slug = path.split("/")[-2] if path.count("/") else ""
        if slug not in dates:
            continue
        text = page[page.index('<div class="abstract"'):page.index("</article>")]
        zh = re.findall(r"(?:(\d{4}) 年 )?(\d{1,2}) 月 (\d{1,2}) 日", text)      # a day without a year is in 2026
        en = re.findall(rf"\b(\d{{1,2}}) ({'|'.join(months)})(?: (\d{{4}}))?", text)
        named = [f"{y or 2026}-{int(m):02d}-{int(d):02d}" for y, m, d in zh]
        named += [f"{y or 2026}-{months[m]:02d}-{int(d):02d}" for d, m, y in en]
        assert named or slug.startswith("prices"), path
        assert all(day <= dates[slug] for day in named), (path, dates[slug], max(named))
        linked = [k for k in re.findall(r'href="[^"]*?studies/([a-z-]+)/"', text) if k != slug]
        assert all(dates[k] < dates[slug] for k in linked), (path, linked)


def test_sitemap_lists_every_page(built, html):
    locs = re.findall(r"<loc>(.*?)</loc>", built["sitemap.xml"])
    assert sorted(locs) == sorted(pages.BASE + k.removesuffix("index.html") for k in html)


def test_unknown_language():
    with pytest.raises(ValueError):
        lang.use("fr")
