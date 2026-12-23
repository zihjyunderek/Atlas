# ruff: noqa: E501  (HTML templates read best as whole lines)
"""The pages of the Atlas website, their frame, the sitemap and the Chinese font.

`main()` writes into web/, Chinese first with an English copy of every page:

    index.html, en/index.html                          Home: a month of transactions per bar, and the studies
    data/index.html, en/data/index.html                Data: every item on a district map, with its CSV
    studies/index.html, en/studies/index.html          Studies, newest first
    studies/<slug>/index.html, en/studies/<slug>/...   one page per study
    sitemap.xml, assets/atlas.css, fonts/noto-serif-tc-atlas.woff2

The pages are static HTML and read without script; web/assets/*.js add the map, the controls, the crosshair,
the moving band and the drawing-in of the small figures. In the templates a link that starts with @/ goes to
a page in the same language and one that starts with ~/ to the site's root; `resolve` makes both relative.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import pandas as pd

from atlas.catalog import ROOT
from atlas.web import figures as f
from atlas.web import lang
from atlas.web.articles import ARTICLES, body
from atlas.web.charts import esc
from atlas.web.lang import HREFLANG, LANGS, t

WEB = ROOT / "web"
DATA = WEB / "data"
BASE = "https://zihjyunderek.github.io/Atlas/"
SITE = "https://zihjyunderek.github.io/"
PERSON = {"@type": "Person", "@id": f"{SITE}#person", "name": "Zih-Jyun (Derek) Huang", "url": SITE}
LICENCE = "https://data.gov.tw/license"
REVISED = "2026-12-24"               # the day the pages last changed: lastmod in the sitemap, dateModified of the studies
ZH_FONT = "noto-serif-tc-atlas.woff2"
# Noto Serif TC is the CJK companion of Source Serif 4. The variable font is 17 MB; the pages ship only the
# characters they use, weights 400 to 700.
ZH_FONT_URL = "https://github.com/google/fonts/raw/main/ofl/notoseriftc/NotoSerifTC%5Bwght%5D.ttf"
ZH_FONT_CACHE = ROOT / "data" / "raw" / "fonts" / "NotoSerifTC[wght].ttf"      # not in git, downloaded once


def prefix(lg: str | None = None) -> str:
    return "" if (lg or lang.now()) == "zh" else "en/"


# ── The data items, as the page's script reads them ─────────
def catalogue() -> list[dict]:
    text = (DATA / "js" / "catalog.js").read_text(encoding="utf-8")
    items = json.loads(text.split("ATLAS.cat=", 1)[1].split(";\nATLAS.places=", 1)[0])
    return items if lang.now() == "zh" else [i | i["en"] for i in items]


def taiwan(ticker: str) -> list:
    """The national series of one data item."""
    return json.loads((DATA / "js" / f"{ticker}.js").read_text(encoding="utf-8").split(",", 1)[1].rsplit(")", 1)[0])["TW"]


def when(p: str) -> str:
    return p.replace("Q", " Q").replace("-", "/")


def num(it: dict, v: float | None) -> str:
    return "" if v is None else f"{v:,.{it['dec']}f}" + ("%" if it["unit"] == "%" else "")


# ── Page frame ──────────────────────────────────────────────
def resolve(text: str, path: str) -> str:
    """Make @/ and ~/ links relative to the page at `path` (below its language root)."""
    root = "../" * (prefix() + path).count("/")
    text = re.sub(r'"@/([^"]*)"', lambda m: f'"{(root + prefix() + m[1]) or "./"}"', text)
    return re.sub(r'"~/([^"]*)"', lambda m: f'"{(root + m[1]) or "./"}"', text)


def head(title: str, desc: str, path: str, ld: list[dict], kind: str, extra: str) -> str:
    url = BASE + prefix() + path
    alts = "".join(f'<link rel="alternate" hreflang="{HREFLANG[lg]}" href="{BASE + prefix(lg) + path}">' for lg in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE + path}">'
    locale, other = t(("en_US", "zh_TW"), ("zh_TW", "en_US"))
    zh_font = f'<link rel="preload" href="~/fonts/{ZH_FONT}" as="font" type="font/woff2" crossorigin>' if lang.now() == "zh" else ""
    lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    return f"""<!doctype html>
<html lang="{HREFLANG[lang.now()]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><meta name="author" content="Zih-Jyun (Derek) Huang"><meta name="robots" content="index, follow">
<link rel="canonical" href="{url}">{alts}<link rel="sitemap" type="application/xml" href="{BASE}sitemap.xml">
<meta property="og:type" content="{kind}"><meta property="og:site_name" content="Atlas"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:locale" content="{locale}"><meta property="og:locale:alternate" content="{other}">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(desc)}">{extra}
<link rel="preload" href="~/fonts/source-serif-4-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>{zh_font}
<link rel="stylesheet" href="~/assets/atlas.css">{lds}</head>"""


def page(path: str, title: str, desc: str, active: str, main: str, ld: list[dict], scripts: tuple[str, ...] = (), kind: str = "website", extra: str = "") -> str:
    """One whole page at `path`, relative to the language root."""
    cur = lambda k: ' aria-current="page"' if k == active else ""                  # noqa: E731
    tabs = "".join(f'<a href="@/{p}"{cur(k)}>{n}</a>' for k, p, n in (("home", "", "Home"), ("data", "data/", "Data"), ("studies", "studies/", "Studies")))
    switch = "".join(f'<a href="~/{prefix(lg)}{path}" hreflang="{HREFLANG[lg]}" lang="{HREFLANG[lg]}"{" aria-current=true" if lg == lang.now() else ""}>{lg.upper()}</a>' for lg in LANGS)
    js = "".join(f'<script src="~/{s}"></script>' for s in (*scripts, "assets/atlas.js"))
    sources = t("Data: Ministry of the Interior, Ministry of Finance, Central Bank and Taiwan Stock Exchange, Open Government Data License, version 1.0.",
                "資料：內政部、財政部、中央銀行、臺灣證券交易所，採政府資料開放授權條款第 1 版。")
    return resolve(f"""{head(title, desc, path, ld, kind, extra)}
<body>
<header class="site-header"><div class="wrap"><a class="brand" href="@/">Atlas</a>
<nav class="site-nav" aria-label="Main">{tabs}
<span class="lang" role="group" aria-label="Language">{switch}</span></nav></div></header>
{main}
<footer class="site-footer"><div class="wrap"><span>{sources}</span>
<span class="link-row"><a href="{f.REPO}">GitHub</a><a href="{SITE}">Zih-Jyun Huang (Derek)</a></span></div></footer>
{js}</body></html>
""", path)


def crumbs(*steps: tuple[str, str]) -> dict:
    base = BASE + prefix()
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": base + p} for i, (n, p) in enumerate((("Home", ""), *steps), 1)]}


# ── Home ────────────────────────────────────────────────────
def skyline() -> str:
    """One bar a month: existing-home sales above, coloured by price, and presale contracts below."""
    m = pd.read_csv(DATA / "monthly_taiwan.csv")
    top, low = m["sale"].max() * 1.02, m["presale"].max() * 1.02
    qs = m["price"].quantile([0.2, 0.4, 0.6, 0.8]).round(-1).tolist()
    bars = ""
    for r in m.itertuples():
        c = 1 + sum(r.price >= b for b in qs)
        p = f'<i class="p" style="--h:{100 * r.presale / low:.1f}%"></i>' if r.presale else ""
        bars += f'<div data-m="{r.month}|{r.sale}|{r.presale}|{r.price}"><i class="a" style="--h:{100 * r.sale / top:.1f}%;--b:var(--seq-{c})"></i>{p}</div>'
    at = list(m["month"]).index                  # a month's place in the row; the style sheet turns it into a position
    years = "".join(f'<span style="--i:{at(f"{y}-01")}">{y}</span>' for y in range(2013, 2027))
    events = (("2016-01", t("Property income tax", "房地合一稅")), ("2021-07", t("Presale filing rules", "預售屋申報新制")), ("2023-08", t("Youth home loan", "新青安")), ("2024-09", f.seventh()))
    marks = "".join(f'<div class="sky-mark{" r" if mon == "2024-09" else ""}" style="--i:{at(mon)}"><span>{n}</span></div>' for mon, n in events)
    names = [t(f"Under {qs[0]:.0f}", f"低於 {qs[0]:.0f}"), *(t(f"{a:.0f} to {b:.0f}", f"{a:.0f} 至 {b:.0f}") for a, b in zip(qs, qs[1:], strict=False)), t(f"{qs[-1]:.0f} and over", f"{qs[-1]:.0f} 以上")]
    legend = "".join(f'<li><i style="--k:var(--seq-{i + 1})"></i>{n}</li>' for i, n in enumerate(names))
    cap = t("Each bar is one month in Taiwan: existing-home sales above, presale contracts below in grey.", "每根長條為一個月的全台成交：上方為中古屋買賣，下方灰色為預售屋契約。")
    spans = "".join(f'<label><input type="radio" name="sky" value="{v}"{" checked" if v == "all" else ""}><span>{n}</span></label>' for v, n in (("all", "All"), ("10", "10Y"), ("5", "5Y"), ("3", "3Y")))
    return f"""<div class="sky-box" data-sky-box style="--n:{len(m)}"><div class="sky" data-sky><div class="sky-bars">{bars}</div>{marks}</div><div class="sky-years">{years}</div>
<div class="sky-foot"><span class="meta">{cap}</span><div class="seg per" data-sky-span role="radiogroup" aria-label="{t("Period shown", "顯示期間")}" hidden>{spans}</div><ul class="fig-legend"><li>{t("NT$ thousand per ping", "每坪單價，千元")}</li>{legend}</ul></div></div>"""


def band(studies: list[f.Study]) -> str:
    tiles = "".join(f'<li class="tile" data-copy="0"><a href="@/{s.path}">{f.thumb_svg(s.thumb, s.label)}<strong>{s.title}</strong><span class="note">{s.note}</span><span class="meta">{s.date}</span></a></li>' for s in studies)
    name = t("Studies", "專題研究")
    return f"""<section class="band" data-band aria-label="{name}"><div class="wrap band-head"><h2>{name}</h2><div class="band-controls">
<button class="band-btn" type="button" data-prev aria-label="{t("Back", "往前")}" hidden>←</button><button class="band-btn" type="button" data-next aria-label="{t("Forward", "往後")}" hidden>→</button><button class="band-btn" type="button" data-toggle hidden>Pause</button><a class="band-btn" href="@/studies/">All {len(studies)} studies</a></div></div>
<div class="wrap"><div class="band-viewport" data-viewport tabindex="0" aria-label="{t("Small figures of the studies, scroll sideways", "專題小圖，可左右捲動")}"><ul class="band-track" data-track>{tiles}</ul></div></div></section>"""


def home(studies: list[f.Study]) -> str:
    title, alt = t(("Taiwan Housing Studies Database", "台灣房市專題資料庫"), ("台灣房市專題資料庫", "Taiwan Housing Studies Database"))
    desc = t("Taiwan's housing market from the public record: every month of transactions since 2013, district data on prices, rents, incomes and population, and studies of the 2024 to 2026 credit tightening.",
             "從公開資料看台灣房市：2013 年以來每個月的成交、各行政區的房價、租金、所得與人口，以及 2024 至 2026 年信用緊縮的專題研究。")
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "Atlas", "alternateName": title, "url": BASE + prefix(), "description": desc, "inLanguage": HREFLANG[lang.now()], "author": PERSON}]
    return page("", f"Atlas | {title}", desc, "home", f"""<main><section class="open"><div class="wrap">
<div class="open-head"><h1>{title}</h1><p class="alt-name" lang="{t("zh-Hant-TW", "en")}">{alt}</p></div>
{skyline()}</div></section>
{band(studies)}</main>""", ld, ("assets/atlas-data.js", "assets/home.js"))


# ── Data ────────────────────────────────────────────────────
def described(c: dict) -> str:
    """A data item in one paragraph for its Dataset markup; Google accepts 50 to 5,000 characters."""
    first, last = when(c["p"][0]), when(c["p"][-1])
    where = t("by district, county and Taiwan, ", "各行政區、縣市與全台，") if c["geo"] else ""
    return t(f"{c['note']}. Unit: {c['unit']}, {where}{c['freq']}, {first} to {last}. Source: {c['src']}, Open Government Data License, version 1.0.",
             f"{c['note']}。單位為 {c['unit']}，{where}{c['freq']}，{first} 至 {last}。來源：{c['src']}，採政府資料開放授權條款第 1 版。")


def data() -> str:
    cat = catalogue()
    towns = len(json.loads((ROOT / "data" / "geo" / "tw_towns.json").read_text(encoding="utf-8"))["places"])
    listed, options, files = "", "", ""
    for th in dict.fromkeys(c["theme"] for c in cat):
        mine = [c for c in cat if c["theme"] == th]
        listed += f"<h3>{th}</h3><ul>" + "".join(f'<li><button type="button" data-item="{c["t"]}"><span>{c["name"]}</span><span class="pos"></span><span class="val">{num(c, taiwan(c["t"])[-1])}</span></button></li>' for c in mine) + "</ul>"
        options += f'<optgroup label="{th}">' + "".join(f'<option value="{c["t"]}">{c["name"]}</option>' for c in mine) + "</optgroup>"
    for c in cat:
        files += f'<tr><td><code>{c["t"]}</code></td><td>{c["name"]}{t(", ", "，")}{c["unit"]}</td><td>{when(c["p"][0])} – {when(c["p"][-1])}</td><td>{c["src"]}</td><td><a href="~/data/{c["t"]}.csv">CSV</a></td></tr>'
    heads = "".join(f"<th>{h}</th>" for h in t(("Code", "Item", "Period", "Source", "File"), ("代碼", "資料", "期間", "來源", "檔案")))
    seg = lambda name, items: "".join(f'<label><input type="radio" name="{name}" value="{v}"{" checked" if i == 0 else ""}><span>{n}</span></label>' for i, (v, n) in enumerate(items))   # noqa: E731
    title = t("Data", "資料")
    desc = t(f"{len(cat)} data items on Taiwan's housing market by district: prices, sales, presale contracts, rents, yields, incomes, population and housing loans, on a map and as CSV files.",
             f"{len(cat)} 項台灣房市資料，細到行政區：房價、買賣量、預售屋、租金、收益率、所得、人口與房貸，可在地圖上查詢並下載 CSV。")
    url = BASE + prefix() + "data/"
    ld = [{"@context": "https://schema.org", "@type": "DataCatalog", "name": t("Atlas housing data", "Atlas 房市資料"), "url": url, "description": desc, "inLanguage": HREFLANG[lang.now()], "creator": PERSON,
           "dataset": [{"@type": "Dataset", "name": f"{c['name']}{t(', ', '，')}{c['unit']}", "description": described(c), "url": f"{url}#{c['t']}", "creator": PERSON, "license": LICENCE, "isAccessibleForFree": True, "spatialCoverage": "Taiwan",
                        "temporalCoverage": f"{c['p'][0][:4]}/{c['p'][-1][:4]}", "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{BASE}data/{c['t']}.csv"}} for c in cat]},
          crumbs(("Data", "data/"))]
    to = t("to", "至")
    return page("data/", f"{title} – Atlas", desc, "data", f"""<main class="wrap db"><div class="db-top"><h1>{title}</h1><p>{t(f"{len(cat)} data items, {towns} districts and towns, ", f"{len(cat)} 項資料，{towns} 個行政區，")}<a href="~/data/catalog.csv" download data-file>catalog.csv</a></p></div>
<noscript><div class="table files"><table><thead><tr>{heads}</tr></thead><tbody>{files}</tbody></table></div></noscript>
<div class="bench" data-bench><div class="cat"><div class="cat-head"><span data-who>{t("Taiwan", "全台")}</span><span>{t("Latest", "最新值")}</span></div>{listed}<p class="side-note" data-hint hidden>{t("The dot is the place's rank in Taiwan: further right, higher value.", "圓點為這個地區在全台的位置，越靠右數值越高。")}</p></div>
<div class="b-map"><div class="stick"><select class="item-pick" data-pick aria-label="{t("Data item", "資料項目")}">{options}</select>
<div class="item-head"><h2 data-name></h2><code data-code></code><span class="unit" data-unit></span></div>
<div class="map-tools"><div class="seg" data-mode role="radiogroup" aria-label="{t("Show", "顯示")}">{seg("mode", (("val", t("Value", "數值")), ("chg", t("Change over a year", "一年變化"))))}</div>
<div class="end" data-geo><select data-county aria-label="{t("County or city", "縣市")}"></select><button class="btn ghost sq" type="button" data-in aria-label="{t("Zoom in", "放大")}">+</button><button class="btn ghost sq" type="button" data-out aria-label="{t("Zoom out", "縮小")}">−</button></div></div>
<div data-geo><div class="mapbox" data-tmap></div><div class="slider" data-slider></div><ul class="fig-legend" data-legend></ul></div><div class="wide-line" data-wide></div></div></div>
<div class="b-ctl"><div class="stick"><div class="ctl"><h3>{t("Period", "期間")}</h3><div class="ctl-period"><div class="ctl-line"><select data-from aria-label="{t("From", "起始期間")}"></select><span>{to}</span><select data-to aria-label="{t("To", "結束期間")}"></select></div>
<div class="seg per" data-span role="radiogroup" aria-label="{t("Length of period", "期間長度")}">{seg("span", (("all", "All"), ("5", "5Y"), ("3", "3Y"), ("1", "1Y")))}</div></div></div>
<div class="ctl" data-geo><h3>{t("Range", "範圍值")}</h3><div><div class="hist" data-hist></div><div class="rail2" data-rail></div>
<div class="ctl-line"><input type="number" data-lo aria-label="{t("Lowest", "下限")}"><span>{to}</span><input type="number" data-hi aria-label="{t("Highest", "上限")}"><span class="ctl-unit" data-range-unit></span></div>
<p class="ctl-note"><span data-count></span><button class="link-b" type="button" data-reset hidden>{t("Clear", "清除範圍")}</button></p></div></div>
<div class="ctl" data-geo><h3>{t("District", "行政區")}</h3><div><div class="ctl-line"><select class="town" data-town aria-label="{t("District", "行政區")}"></select></div>
<div data-place-box hidden><div class="place-head"><b data-place></b><span data-now></span><button class="link-b" type="button" data-clear>{t("Clear", "清除")}</button></div><div data-trend></div></div></div></div>
<div class="ctl"><h3>{t("Export", "匯出")}</h3><div><div class="exports"><button class="btn" type="button" data-csv-now data-geo>{t("CSV, this period", "本期 CSV")}</button><button class="btn ghost" type="button" data-csv-span>{t("CSV, period picked", "所選期間 CSV")}</button><a class="btn ghost" data-csv-all data-file href="~/data/catalog.csv" download>{t("CSV, all", "完整 CSV")}</a><button class="btn ghost" type="button" data-png data-geo>{t("Map PNG", "地圖 PNG")}</button><button class="btn ghost" type="button" data-copy data-geo>{t("Copy this period", "複製本期")}</button></div>
<p class="ctl-note" data-saved role="status"></p></div></div>
<div class="about"><p data-note></p><p class="src" data-src></p></div></div></div></div></main>""", ld, ("data/js/catalog.js", "data/js/geo.js", "assets/atlas-data.js", "assets/data-page.js"))


# ── Studies ─────────────────────────────────────────────────
def listing(studies: list[f.Study]) -> str:
    title, base = t("Studies", "專題研究"), BASE + prefix()
    desc = t("Every Atlas study of Taiwan's housing market, newest first: presale volume and prices, the NT$10 million ceiling, presale cancellations, stocks and housing, and prices, rents and yields.",
             "Atlas 所有的台灣房市專題研究，由新到舊：預售屋量價、千萬天花板、預售屋解約、股市與房市，以及房價、租金與收益率。")
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": base + "studies/", "description": desc, "inLanguage": HREFLANG[lang.now()], "author": PERSON,
           "hasPart": [{"@type": "Article", "headline": s.title, "url": base + s.path, "datePublished": s.date} for s in studies]}, crumbs(("Studies", "studies/"))]
    posts = "".join(f'<li class="post" data-replay><time datetime="{s.date}">{s.date}</time><div><h2><a href="@/{s.path}">{s.title}</a></h2><span class="alt" lang="{t("zh-Hant-TW", "en")}">{s.alt}</span><p>{s.summary}</p><a class="go" href="@/{s.path}">{t("Read the study", "閱讀全文")}</a></div><div class="fig-col">{f.thumb_svg(s.thumb, s.label)}</div></li>' for s in studies)
    return page("studies/", f"{title} – Atlas", desc, "studies", f"""<main class="wrap"><header class="page-head"><h1>{title}</h1></header><ol class="posts" reversed>{posts}</ol></main>""", ld)


def study(s: f.Study) -> str:
    url = BASE + prefix() + s.path
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": s.title, "alternativeHeadline": s.alt, "description": s.summary, "url": url, "mainEntityOfPage": url, "datePublished": s.date, "dateModified": max(s.date, REVISED),
           "inLanguage": HREFLANG[lang.now()], "author": PERSON, "publisher": PERSON, "isPartOf": {"@type": "WebSite", "name": "Atlas", "url": BASE + prefix()}, "isBasedOn": "https://plvr.land.moi.gov.tw/DownloadOpenData"},
          crumbs(("Studies", "studies/"), (s.title, s.path))]
    extra = f'<meta property="article:published_time" content="{s.date}"><meta property="article:author" content="{SITE}">'
    return page(s.path, f"{s.title} – Atlas", s.summary, "studies", body(ARTICLES[s.slug](), s), ld, kind="article", extra=extra)


# ── Sitemap, font, files ────────────────────────────────────
def sitemap(paths: list[str]) -> str:
    """Every page in both languages, each entry listing its alternates (Google's hreflang-in-sitemap form)."""
    out = ""
    for path in paths:
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{HREFLANG[lg]}" href="{BASE + prefix(lg) + path}"/>' for lg in LANGS)
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE + path}"/>'
        out += "".join(f"<url><loc>{BASE + prefix(lg) + path}</loc><lastmod>{REVISED}</lastmod>{alts}</url>\n" for lg in LANGS)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n{out}</urlset>\n'


def zh_font(texts: list[str]) -> None:
    """Cut Noto Serif TC down to the characters the pages use."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    if not ZH_FONT_CACHE.exists():
        import requests

        r = requests.get(ZH_FONT_URL, timeout=120)
        r.raise_for_status()
        ZH_FONT_CACHE.parent.mkdir(parents=True, exist_ok=True)
        ZH_FONT_CACHE.write_bytes(r.content)
    chars = {ord(c) for text in texts for c in text if ord(c) > 0x2000}
    font = TTFont(ZH_FONT_CACHE, recalcTimestamp=False)          # the same characters give the same file
    opts = subset.Options()
    opts.layout_features, opts.hinting, opts.desubroutinize = ["*"], False, True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=sorted(chars))
    sub.subset(font)
    font = instancer.instantiateVariableFont(font, {"wght": (400, 700)})
    font.flavor = "woff2"
    font.save(WEB / "fonts" / ZH_FONT)
    print(f"{ZH_FONT}: {len(chars)} characters, {(WEB / 'fonts' / ZH_FONT).stat().st_size / 1024:.0f} kB")


def build() -> dict[str, str]:
    """Every page as {path below web/: html}, with the sitemap."""
    out: dict[str, str] = {}
    for lg in LANGS:
        lang.use(lg)
        studies = f.studies()
        pages = {"": home(studies), "data/": data(), "studies/": listing(studies), **{s.path: study(s) for s in studies}}
        out |= {f"{prefix(lg)}{path}index.html": text for path, text in pages.items()}
    lang.use("zh")
    out["sitemap.xml"] = sitemap(["", "data/", "studies/", *(s.path for s in studies)])
    return out


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"{path.relative_to(ROOT).as_posix()}: {len(text.encode()) / 1024:.0f} kB")


def main() -> None:
    out = build()
    for path, text in out.items():
        write(WEB / path, text)
    write(WEB / "assets" / "atlas.css", f.css((Path(__file__).parent / "style.css").read_text(encoding="utf-8")))
    scripts = [p.read_text(encoding="utf-8") for p in sorted([*(WEB / "assets").glob("*.js"), DATA / "js" / "catalog.js"])]
    zh_font([html.unescape(text) for text in out.values()] + [s for text in scripts for s in (text, text.replace("臺", "台"))])


if __name__ == "__main__":
    main()
