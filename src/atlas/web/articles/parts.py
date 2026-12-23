# ruff: noqa: E501  (HTML templates read best as whole lines)
"""What the study pages are made of: figures, tables, hypotheses, findings, references, and the page body.

Links inside the text start with @/ for a page in the same language and are resolved in pages.py.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from atlas.web import figures as f
from atlas.web.charts import WIDTHS, esc
from atlas.web.lang import HREFLANG, now, t


@dataclass(frozen=True)
class Article:
    abstract: str
    background: str
    analysis: list[tuple[str, str, str]]     # (anchor, heading, body)
    findings: str
    sources: list[tuple[str, str]]
    items: list[tuple[str, str]]             # data items on the Data page: ticker, name
    refs: list[str]


# ── Sources named by several studies ────────────────────────
def src() -> str:
    return t("Source: actual price registration, Ministry of the Interior.", "資料：內政部實價登錄。")


def src_map() -> str:
    return src() + t(" District boundaries: Ministry of the Interior, via the taiwan-atlas package.", "行政區界線：內政部鄉鎮市區界線，經 taiwan-atlas 套件。")


def price_files(first: str = "2012 Q4", n: int = 56) -> tuple[str, str]:
    y, q = first.split(" Q")
    return (t("Transactions", "交易資料"),
            t(f"Ministry of the Interior, actual price registration, {n} quarterly files from {first} to 2026 Q3, Open Government Data License, version 1.0",
              f"內政部不動產交易實價查詢服務網，{y} 年第 {q} 季至 2026 年第 3 季共 {n} 季的批次資料，採政府資料開放授權條款第 1 版"))


def second_home() -> tuple[str, str]:
    """The loosening inside the sample: the central bank's decision of 2026-03-19."""
    link = '<a href="https://www.cbc.gov.tw/dl-225316-723134e5f0df4931b2dec643e1b8413e.html" target="_blank" rel="noopener">'
    return t("Rules", "政策規定"), t(f"Loan-to-value cap on second homes from 50% to 60% on 20 March 2026, {link}central bank decision</a> of the day before", f"第二戶貸款成數上限自 2026 年 3 月 20 日起由五成調為六成，見{link}中央銀行 3 月 19 日的理監事會決議</a>")


def bounds() -> tuple[str, str]:
    return t("Boundaries", "區界"), t("Ministry of the Interior, district boundaries, via the taiwan-atlas package", "內政部鄉鎮市區界線，經 taiwan-atlas 套件")


# ── Parts ───────────────────────────────────────────────────
def fig(title: str, body: str, cap: str = "", tools: str = "", cls: str = "", source: str = "") -> str:
    note = f'<p class="fig-caption">{cap}</p>' if cap else ""
    return f'<figure class="fig {cls}"><figcaption class="fig-title">{title}</figcaption>{tools}<div class="fig-body">{body}</div>{note}<p class="fig-source">{source or src()}</p></figure>'


def table(title: str, head: Sequence[str], rows: Sequence[Sequence[str]], total: bool = False, cap: str = "", source: str = "") -> str:
    trs = "".join(f'<tr{" class=total" if total and i == len(rows) - 1 else ""}>{"".join(f"<td>{c}</td>" for c in r)}</tr>' for i, r in enumerate(rows))
    return fig(title, f'<div class="table"><table><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{trs}</tbody></table></div>', cap, cls="is-table", source=source)


def three(draw: Callable[[int, str], str]) -> str:
    """One chart at the three page widths; CSS shows the one that fits."""
    return '<div class="cv" data-reveal>' + "".join(draw(w, cls) for w, cls in WIDTHS) + "</div>"


def views(name: str, options: Sequence[tuple[str, str]]) -> tuple[str, str]:
    """A switch between views of one figure: the buttons, and the views themselves."""
    seg = "".join(f'<label><input type="radio" name="{name}"{" checked" if i == 0 else ""}><span>{label}</span></label>' for i, (label, _) in enumerate(options))
    return (f'<div class="tools"><div class="seg vw" role="radiogroup" aria-label="{t("View", "檢視")}">{seg}</div></div>',
            "".join(f'<div class="view" data-v="{i}">{b}</div>' for i, (_, b) in enumerate(options)))


def hyp(text: str) -> str:
    return f'<div class="hyp"><p>{text}</p></div>'


def found(items: Sequence[str]) -> str:
    return f'<ol class="found">{"".join(f"<li>{i}</li>" for i in items)}</ol>'


def study_link(slug: str) -> str:
    return next(f'<a href="@/{s.path}">{s.title}</a>' for s in f.studies() if s.slug == slug)


def ref(authors: str, year: int, title: str, journal: str, where: str) -> str:
    return f"{authors} ({year}). {title}. <i>{journal}</i>, {where}."


def pct(v: float, d: int = 0) -> str:
    return f"{v:.{d}f}%"


def signed(v: float, d: int = 0) -> str:
    return f"{v:+.{d}f}%"


def pick_one() -> str:
    return t("Pick a city to see it alone.", "點選城市可單獨檢視。")


def per_label(n: str) -> str:
    return f'<span class="meta">{n}</span>'


# ── The page body: abstract, 1 background, 2 analysis, 3 findings, 4 sources ─
def body(a: Article, s: f.Study) -> str:
    chapters = [("background", t("Background", "背景")), ("analysis", t("Analysis", "分析")), ("findings", t("Findings and discussion", "發現與解讀")), ("sources", t("Data and sources", "資料來源"))]
    contents, abstract = t("Contents", "目錄"), t("Abstract", "摘要")
    sub = "".join(f'<li><a href="#{i}">2.{j} {n}</a></li>' for j, (i, n, _) in enumerate(a.analysis, 1))
    toc = "".join(f'<li><a href="#{i}">{k}　{n}</a>{f"<ol>{sub}</ol>" if i == "analysis" else ""}</li>' for k, (i, n) in enumerate(chapters, 1))
    h2 = lambda k: f'<h2 id="{chapters[k - 1][0]}"><span class="n">{k}</span>{chapters[k - 1][1]}</h2>'   # noqa: E731
    parts = "".join(f'<h3 id="{i}"><span class="n">2.{j}</span>{n}</h3>{b}' for j, (i, n, b) in enumerate(a.analysis, 1))
    items = t(", ", "、").join(f'<a href="@/data/#{k}">{n}</a>' for k, n in a.items)
    pairs = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in [*a.sources, (t("Data items", "相關資料"), items + t(", by district on the Data page", "，可在 Data 頁查詢各行政區"))])
    refs = f'<h3>{t("References", "參考文獻")}</h3><ul class="refs">{"".join(f"<li>{r}</li>" for r in a.refs)}</ul>' if a.refs else ""
    main = f"""<section>{h2(1)}{a.background}</section><section>{h2(2)}{parts}</section><section>{h2(3)}{a.findings}</section>
<section>{h2(4)}<dl class="pairs">{pairs}</dl>{refs}</section>
<div class="closing"><a class="btn" href="{f.REPO}/tree/main/studies/{s.folder}" target="_blank" rel="noopener">Method and tables on GitHub ↗</a></div>"""
    return f"""<main><article class="wrap rail article"><nav class="rail-main breadcrumb" aria-label="Breadcrumb"><a href="@/">Home</a> / <a href="@/studies/">Studies</a> / {esc(s.title)}</nav>
<aside class="toc-col"><nav class="toc" aria-label="{contents}" data-toc><p class="toc-title">{contents}</p><ol><li><a href="#abstract">{abstract}</a></li>{toc}</ol></nav></aside>
<header class="rail-main head"><h1>{esc(s.title)}<span class="sub" lang="{HREFLANG["en" if now() == "zh" else "zh"]}">{esc(s.alt)}</span></h1><p class="byline"><time datetime="{s.date}">{s.date}</time></p>
<div class="abstract" id="abstract"><h2>{abstract}</h2><p>{a.abstract}</p></div></header>
<div class="rail-main prose body numbered">{main}</div></article></main>"""
