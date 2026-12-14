# ruff: noqa: E501  (HTML and SVG templates read best as whole lines)
"""Build the Atlas web pages from the studies' own tables.

Run from the repository root after the studies:

    uv run python web/build.py

Writes a small static site into web/, Chinese first with an English copy of every page:

    index.html, en/index.html                         Home: the price trend and the latest studies
    studies/index.html, en/studies/index.html         Every study, newest first
    studies/<slug>/index.html, en/studies/<slug>/     One article per study, contents in the left rail
    sitemap.xml                                       Both languages, linked as alternates (docs/google_seo.md)
    fonts/noto-serif-tc-atlas.woff2                   Noto Serif TC cut to the characters the pages use

Every number and chart comes from `studies/*/data/*.csv`; nothing is typed in by hand
except the words around them, written once in each language with t(english, chinese).
The pages are static (inline SVG, no script). The look is copied from zihjyunderek.github.io
(colours, layout, Source Serif 4 and JetBrains Mono in web/fonts/) and kept here, so the two
repositories do not depend on each other. Published by .github/workflows/pages.yml.
"""

from __future__ import annotations

import html
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STUDIES = ROOT / "studies"
WEB = ROOT / "web"
BASE = "https://zihjyunderek.github.io/Atlas/"
SITE = "https://zihjyunderek.github.io/"
PERSON = {"@type": "Person", "@id": f"{SITE}#person", "name": "Zih-Jyun (Derek) Huang", "url": SITE}
REPO = "https://github.com/zihjyunderek/Atlas"
TREE = f"{REPO}/tree/main/studies"

INK, INK3, RULE, ACCENT, GREY = "#15202E", "#5F6775", "#DDE1E6", "#1D3557", "#858E9C"
UP, DOWN, RUST = "#1E7B4F", "#B3362C", "#C8783C"
CITY_ORDER = ["Taipei", "New Taipei", "Taoyuan", "Hsinchu City", "Hsinchu County", "Taichung", "Tainan", "Kaohsiung"]
SIX = ["Taipei", "New Taipei", "Taoyuan", "Taichung", "Tainan", "Kaohsiung"]
SIX_COL = dict(zip(SIX, ["#3D6BB3", "#8AA6D6", "#2F8F83", RUST, "#D4A24C", "#7E3A14"], strict=True))
CITY_ZH = {"Taipei": "台北", "New Taipei": "新北", "Taoyuan": "桃園", "Hsinchu City": "新竹市", "Hsinchu County": "新竹縣",
           "Taichung": "台中", "Tainan": "台南", "Kaohsiung": "高雄", "Taiwan": "全台", "Seven markets": "七大市場", "All": "全部"}

# ── Languages ────────────────────────────────────────────────
# Chinese is the site's first language and keeps the root addresses; English sits under en/.
LANGS = ("zh", "en")
HREFLANG = {"zh": "zh-Hant-TW", "en": "en"}
LANG = "zh"          # set by main() for each pass


def t(en: str, zh: str) -> str:
    """The words in the language being built."""
    return zh if LANG == "zh" else en


def city(name: str) -> str:
    return CITY_ZH.get(name, name) if LANG == "zh" else name


def lang_prefix(lang: str | None = None) -> str:
    return "" if (lang or LANG) == "zh" else "en/"


def esc(s: object) -> str:
    return html.escape(str(s))


def read(study: str, name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(STUDIES / study / "data" / name, **kw)


# ── SVG drawing ──────────────────────────────────────────────
def nice_ticks(lo: float, hi: float, n: int = 4) -> list[float]:
    step = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(step)) if step > 0 else 1
    step = min((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= step), default=mag)
    start = math.floor(lo / step) * step
    return [start + i * step for i in range(int((hi - start) / step) + 2) if start + i * step <= hi + 1e-9]


def legend(items: list[tuple[str, str]]) -> str:
    return '<ul class="fig-legend">' + "".join(f'<li><i style="background:{c}"></i>{esc(n)}</li>' for n, c in items) + "</ul>"


def line_chart(x: list[str], series: list[dict], fmt=lambda v: f"{v:,.0f}", w: int = 740, h: int = 300,
               ymin: float | None = None, refs: list[tuple[float, str]] = (), marks: list[tuple[str, str]] = ()) -> str:
    """Lines on a shared x of dates (strings, in order); series: {name, values, color, width, dash}."""
    pad_l, pad_r, pad_t, pad_b = 52, 12, 16, 30
    vals = [v for s in series for v in s["values"] if v is not None and not math.isnan(v)]
    lo, hi = min(vals), max(vals)
    if ymin is not None:
        lo = min(lo, ymin)
    span = hi - lo or 1
    lo, hi = (lo if ymin is not None else lo - span * 0.05), hi + span * 0.06
    ticks = nice_ticks(lo, hi)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    X = lambda i: pad_l + i / max(1, len(x) - 1) * (w - pad_l - pad_r)            # noqa: E731
    Y = lambda v: pad_t + (1 - (v - lo) / (hi - lo)) * (h - pad_t - pad_b)         # noqa: E731
    out = [f'<svg viewBox="0 0 {w} {h}" role="img">']
    for tk in ticks:
        out.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{Y(tk):.1f}" y2="{Y(tk):.1f}" stroke="{RULE}"/>'
                   f'<text x="{pad_l - 8}" y="{Y(tk):.1f}" text-anchor="end" dominant-baseline="middle" class="ax">{esc(fmt(tk))}</text>')
    years = sorted({d[:4] for d in x})
    step = max(1, math.ceil(len(years) / 8))
    for yv in years[::step]:
        i = next(k for k, d in enumerate(x) if d.startswith(yv))
        out.append(f'<text x="{X(i):.1f}" y="{h - 8}" text-anchor="middle" class="ax">{yv}</text>')
    for when, label in marks:
        i = next((k for k, d in enumerate(x) if d >= when), None)
        if i is not None:
            out.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{pad_t}" y2="{h - pad_b}" stroke="{DOWN}" stroke-dasharray="3 3"/>'
                       f'<text x="{X(i) - 5:.1f}" y="{pad_t + 10}" text-anchor="end" class="ax" fill="{DOWN}">{esc(label)}</text>')
    for v, label in refs:
        out.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{INK3}" stroke-dasharray="4 4"/>'
                   f'<text x="{w - pad_r}" y="{Y(v) - 5:.1f}" text-anchor="end" class="ax">{esc(label)}</text>')
    for s in series:
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(s["values"]) if v is not None and not math.isnan(v))
        dash = f' stroke-dasharray="{s["dash"]}"' if s.get("dash") else ""
        out.append(f'<polyline fill="none" stroke="{s["color"]}" stroke-width="{s.get("width", 1.7)}" stroke-linejoin="round"{dash} points="{pts}"><title>{esc(s["name"])}</title></polyline>')
    out.append("</svg>")
    return "".join(out) + legend([(s["name"], s["color"]) for s in series])


def bars(rows: list[tuple[str, float, float | None, str]], fmt=lambda v: f"{v:.1f}", w: int = 740,
         label_w: int = 150) -> str:
    """Horizontal bars: (label, value, standard error or None, colour); values in a column on the right."""
    row_h, pad_l, pad_r = 30, label_w, 66
    h = row_h * len(rows) + 8
    vals = [0.0] + [x for _, v, e, _ in rows for x in (v, v + 1.96 * (e or 0), v - 1.96 * (e or 0))]
    lo, hi = min(vals), max(vals)
    X = lambda v: pad_l + (v - lo) / (hi - lo or 1) * (w - pad_l - pad_r)        # noqa: E731
    out = [f'<svg viewBox="0 0 {w} {h}" role="img">']
    for k, (label, v, e, c) in enumerate(rows):
        y = 4 + k * row_h
        x0, x1 = sorted((X(0), X(v)))
        out.append(f'<text x="{pad_l - 8}" y="{y + 14}" text-anchor="end" dominant-baseline="middle" class="lb">{esc(label)}</text>'
                   f'<rect x="{x0:.1f}" y="{y + 6}" width="{max(1.5, x1 - x0):.1f}" height="16" rx="2" fill="{c}"/>'
                   f'<text x="{w - 4}" y="{y + 14}" text-anchor="end" dominant-baseline="middle" class="vl">{esc(fmt(v))}</text>')
        if e:
            out.append(f'<line x1="{X(v - 1.96 * e):.1f}" x2="{X(v + 1.96 * e):.1f}" y1="{y + 14}" y2="{y + 14}" stroke="{INK}" stroke-width="1.2"/>')
    out.append(f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="0" y2="{h}" stroke="{INK3}"/></svg>')
    return "".join(out)


def histogram(df: pd.DataFrame, w: int = 740, h: int = 260) -> str:
    """Counts per NT$200,000 bin around a threshold (distance 0), the line marked."""
    pad_l, pad_r, pad_t, pad_b = 24, 24, 14, 30
    n = len(df)
    top = df["count"].max() * 1.08
    bw = (w - pad_l - pad_r) / n
    out = [f'<svg viewBox="0 0 {w} {h}" role="img">']
    for i, (b, c) in enumerate(zip(df["bin_start"], df["count"], strict=True)):
        y = pad_t + (1 - c / top) * (h - pad_t - pad_b)
        col = ACCENT if -2e6 <= b < 0 else (DOWN if 0 <= b < 2e6 else "#A9BDDB")
        out.append(f'<rect x="{pad_l + i * bw:.1f}" y="{y:.1f}" width="{max(0.5, bw - 0.6):.1f}" height="{h - pad_b - y:.1f}" fill="{col}"/>')
    x0 = pad_l + list(df["bin_start"]).index(0) * bw
    out.append(f'<line x1="{x0:.1f}" x2="{x0:.1f}" y1="{pad_t}" y2="{h - pad_b}" stroke="{INK}" stroke-width="1.2"/>')
    for d in (-15e6, -10e6, -5e6, 0, 5e6, 10e6, 15e6):
        i = (d - df["bin_start"].iloc[0]) / 200_000
        tick = "0" if d == 0 else t(f"{d / 1e6:+.0f}M", f"{d / 1e4:+,.0f} 萬")
        out.append(f'<text x="{pad_l + i * bw:.1f}" y="{h - 8}" text-anchor="middle" class="ax">{tick}</text>')
    out.append(f'<text x="{x0 + 6:.1f}" y="{pad_t + 10}" class="ax">{t("the line", "門檻")}</text></svg>')
    return "".join(out)


def fig(title: str, body: str, source: str = "") -> str:
    src = f'<p class="fig-source">{source}</p>' if source else ""
    return f'<figure class="fig"><figcaption class="fig-title">{esc(title)}</figcaption><div class="fig-body">{body}</div>{src}</figure>'


def pair(a: str, b: str) -> str:
    """Two figures one above the other, each at full width (side by side the text gets too small)."""
    return a + b


def methods(folder: str) -> str:
    link = f'<a href="{TREE}/{folder}">{esc(folder)}</a>'
    return t(f"<p>The full method, every table and the code that rebuilds them are in the study folder on GitHub: {link}.</p>",
             f"<p>完整的方法、每一張表格，以及重建它們的程式碼，都在 GitHub 的研究資料夾：{link}。</p>")


def p(text: str) -> str:
    return f"<p>{text}</p>"


# ── Studies ─────────────────────────────────────────────────
@dataclass
class Study:
    slug: str
    folder: str
    date: str
    title: str           # in the language being built
    alt: str             # the title in the other language
    summary: str
    lede: str
    sections: list[tuple[str, str, str]] = field(default_factory=list)   # (id, heading, html)
    series: str = ""


def titles(en: str, zh: str) -> tuple[str, str]:
    return (zh, en) if LANG == "zh" else (en, zh)


def squeeze() -> str:
    return t("The credit squeeze", "信用緊縮")


def reading() -> str:
    return t("Reading", "解讀")


def method_head() -> str:
    return t("Method and data", "方法與資料")


def round7() -> str:
    return t("7th round", "第七波")


def h_label(h: str) -> str:
    """'2024 H1' in the language being built."""
    year, half = h.split()
    return t(h, f"{year} 上半年" if half == "H1" else f"{year} 下半年")


def study_volume() -> Study:
    s = "2026-12_Presale-Volume-Price"
    m = read(s, "monthly.csv")
    m = m[m["month"] >= "2021-07"]
    tot = m.groupby("month")[["presale_n", "sale_n"]].sum()
    tot = tot[tot.index <= "2026-07"]
    c = read(s, "city_change.csv").set_index("city")
    allm = c.loc["Seven markets"]
    idx = read(s, "index.csv")
    pre = idx.pivot(index="month", columns="city", values="presale_index")
    pre = pre[pre.index >= "2023-01"]
    pc = c.loc[CITY_ORDER, "presale_index_chg_pct"]
    rows = [(city(k), c.loc[k, "presale_volume_chg_pct"], None, DOWN) for k in CITY_ORDER]
    rows_p = [(city(k), c.loc[k, "presale_index_chg_pct"], None, UP) for k in CITY_ORDER]
    five = ["Taipei", "New Taipei", "Taoyuan", "Taichung", "Kaohsiung"]
    cols = [ACCENT, "#6F93CB", "#2F8F83", RUST, "#7E3A14"]
    title, alt = titles("Volume falls first", "量先崩、價未動")
    pv, sv = -allm["presale_volume_chg_pct"], -allm["sale_volume_chg_pct"]
    assert pc.min() > 0, "the summary says prices rose in every market"
    return Study(
        "volume-falls-first", s, "2026-12-15", title, alt,
        t(f"After the seventh round of credit controls in 2024, presale contracts in the seven markets fell by {pv:.0f}%; quality-adjusted prices did not fall, and rose {pc.min():.0f}% to {pc.max():.0f}% by market.",
          f"2024 年第七波信用管制後，七大市場的預售屋契約量減少 {pv:.0f}%；品質調整後的價格沒有下跌，各市場還上漲 {pc.min():.0f}% 到 {pc.max():.0f}%。"),
        t("After the August 2024 moral suasion on bank property lending and the seventh round of credit controls in September 2024, presale contracts in the seven markets fell by three quarters. Prices did not follow: compared with itself, the same building kept its price, and in every market a little more.",
          "2024 年 8 月央行道德勸說銀行控管不動產放款，9 月再推出第七波選擇性信用管制，此後七大市場的預售屋契約減少了四分之三。價格沒有跟著下跌：同一個建案和自己相比，價格都守住了，而且每個市場還小幅上漲。"),
        [("contracts", t("Contracts fell by three quarters", "契約量少了四分之三"),
          p(t(f"From the first half of 2024 to the first half of 2026, presale contracts in the seven markets fell by {pv:.0f}% and existing-home sales by {sv:.0f}%. The fall came in every market, and it came after the seventh round, not before it.",
              f"從 2024 年上半年到 2026 年上半年，七大市場的預售屋契約減少 {pv:.0f}%，中古屋買賣減少 {sv:.0f}%。每個市場都在減少，而且減少發生在第七波管制之後，而不是之前。"))
          + fig(t("Presale contracts signed per month, seven markets", "七大市場每月簽訂的預售屋契約數"),
                line_chart(list(tot.index), [{"name": t("Presale contracts", "預售屋契約"), "values": list(tot["presale_n"]), "color": ACCENT}], ymin=0, marks=[("2024-09", round7())]),
                t("Contracts are filed within 30 days since the July 2021 reform; the series starts there. Actual price registration, Ministry of the Interior.",
                  "2021 年 7 月實價登錄新制上路後，預售屋須在簽約後 30 日內申報，序列從那時開始。資料：內政部實價登錄。"))
          + fig(t("Change in presale contracts by market, 2024 H1 to 2026 H1", "各市場預售屋契約數變化，2024 上半年至 2026 上半年"),
                bars(rows, fmt=lambda v: f"{v:+.0f}%", w=740, label_w=160))),
         ("prices", t("Prices held", "價格守住了"),
          p(t(f"Comparing each building with itself (project fixed effects), quality-adjusted presale prices moved between {pc.min():+.1f}% and {pc.max():+.1f}% by market over the same period. The raw median price per ping says less, because the mix of projects on sale changed as launches were deferred.",
              f"以建案固定效果把每個建案和自己比較，同期各市場品質調整後的預售屋價格變動介於 {pc.min():+.1f}% 與 {pc.max():+.1f}% 之間。每坪單價的原始中位數比較不可靠，因為建商延後推案，在售建案的組合也跟著改變。"))
          + fig(t("Change in the quality-adjusted presale price by market, 2024 H1 to 2026 H1", "各市場品質調整後預售屋價格變化，2024 上半年至 2026 上半年"),
                bars(rows_p, fmt=lambda v: f"{v:+.1f}%", w=740, label_w=160))
          + fig(t("Quality-adjusted presale price index (project fixed effects), 2024 H1 = 100", "品質調整後預售屋價格指數，建案固定效果，2024 上半年 = 100"),
                line_chart(list(pre.index), [{"name": city(k), "values": list(pre[k]), "color": col, "width": 1.6} for k, col in zip(five, cols, strict=True)],
                           fmt=lambda v: f"{v:.0f}", refs=[(100, h_label("2024 H1"))]))),
         ("reading", reading(),
          p(t("Credit constraints cut the number of buyers who can transact; sellers who need not sell hold their prices (Stein, 1995; Genesove and Mayer, 2001). In presale the seller is a developer on a schedule, so prices stop rising before they fall, and the adjustment shows up first in volume, deferred launches and cancellations.",
              "信用限制減少了能夠成交的買方；不急著賣的賣方則守住價格，與 Stein（1995）及 Genesove and Mayer（2001）的發現一致。預售市場的賣方是有推案時程的建商，所以價格會先停漲、之後才下跌，調整最先出現在成交量、延後推案與解約。"))),
         ("method", method_head(), methods(s))],
        squeeze())


def study_thresholds() -> Study:
    s = "2026-12_Price-Thresholds"
    sh = read(s, "price_band_shares.csv")
    tot = sh[sh["city"] == "Seven markets"].set_index("year")
    tp = sh[sh["city"] == "Taipei"].set_index("year")
    b = read(s, "bunching.csv")
    hist = read(s, "histograms.csv")
    h2 = hist[(hist["threshold"] == "luxury") & hist["period"].str.startswith("P2")]
    lux = b[b["threshold"] == "High-priced line"].set_index("period")
    ten = b[b["threshold"] == "NT$10M"].set_index("period")
    years = [str(y) for y in tot.index]
    last = tot.index.max()
    short = {"P0": t("before youth loan", "新青安前"), "P1": t("youth loan, LTV 40%", "新青安，成數四成"), "P2": t("LTV 30%", "成數三成")}
    first = lambda k: short[k].split(t(",", "，"))[0]                                # noqa: E731
    rows = [(t(f"Line: {short[q[:2]]}", f"門檻：{short[q[:2]]}"), lux.loc[q, "excess_bins"], lux.loc[q, "excess_se"], ACCENT) for q in lux.index]
    rows += [(t(f"NT$10M: {first(q[:2])}", f"千萬：{first(q[:2])}"), ten.loc[q, "excess_bins"], ten.loc[q, "excess_se"], GREY) for q in ten.index]
    title, alt = titles("The NT$10 million ceiling", "千萬天花板")
    a13, al = 100 * tot.loc[2013, "share_le_10m"], 100 * tot.loc[last, "share_le_10m"]
    t13, tl = 100 * tp.loc[2013, "share_le_10m"], 100 * tp.loc[last, "share_le_10m"]
    ex, se = lux["excess_bins"].iloc[-1], lux["excess_se"].iloc[-1]
    return Study(
        "the-ten-million-ceiling", s, "2026-12-15", title, alt,
        t(f"Homes priced at NT$10 million or less fell from {a13:.0f}% of transactions in 2013 to {al:.0f}% in {last}; prices bunch below the high-priced-home line, not at NT$10 million.",
          f"總價 1,000 萬元以下的交易占比，從 2013 年的 {a13:.0f}% 降到 {last} 年的 {al:.0f}%；價格沒有聚集在千萬，而是聚集在高價住宅門檻正下方。"),
        t("The youth home loan of August 2023 lends up to NT$10 million. The slice of the market that sum can buy keeps shrinking, and prices do not bunch at it. They do bunch, sharply, below the high-priced-home line, where the loan-to-value cap drops to 30%.",
          "2023 年 8 月上路的新青安貸款，額度最高 1,000 萬元。這筆錢買得到的市場越來越小，價格也沒有聚集在千萬附近。真正明顯聚集的位置，是貸款成數上限降到三成的高價住宅門檻正下方。"),
        [("shrinking", t("A shrinking slice", "買得到的市場越來越小"),
          p(t(f"In the seven markets the share of transactions priced at NT$10 million or less went from {a13:.0f}% in 2013 to {al:.0f}% in {last}; in Taipei from {t13:.0f}% to {tl:.0f}%.",
              f"七大市場總價 1,000 萬元以下的交易占比，從 2013 年的 {a13:.0f}% 降到 {last} 年的 {al:.0f}%；台北則從 {t13:.0f}% 降到 {tl:.0f}%。"))
          + fig(t("Share of transactions priced at NT$10 million or less, %", "總價 1,000 萬元以下的交易占比，%"), line_chart(years, [
              {"name": t("Up to NT$10M, seven markets", "1,000 萬元以下，七大市場"), "values": list(100 * tot["share_le_10m"]), "color": ACCENT},
              {"name": t("Up to NT$12.5M, seven markets", "1,250 萬元以下，七大市場"), "values": list(100 * tot["share_le_12_5m"]), "color": "#6F93CB", "dash": "4 3"},
              {"name": t("Up to NT$10M, Taipei", "1,000 萬元以下，台北"), "values": list(100 * tp["share_le_10m"]), "color": RUST}], fmt=lambda v: f"{v:.0f}%", ymin=0),
              t("NT$12.5 million is the price the youth loan finances in full at 80% loan to value.", "1,250 萬元是新青安以八成成數可以全額貸足的總價。"))),
         ("bunching", t("Bunching at the line", "門檻之下的價格聚集"),
          p(t(f"Since 20 September 2024 the excess mass just below each market's high-priced line is {ex:.1f} bins of NT$200,000 (standard error {se:.1f}). At NT$10 million there is none to speak of in any period.",
              f"2024 年 9 月 20 日以來，各市場高價住宅門檻正下方的超額集中量為 {ex:.1f} 個 20 萬元區間，標準誤為 {se:.1f}。千萬元附近則在任何期間都看不到明顯的聚集。"))
          + pair(fig(t("Transactions per NT$200,000 around each market's high-priced line, 2024-09-20 to 2026-07", "各市場高價住宅門檻附近，每 20 萬元區間的交易筆數，2024-09-20 至 2026-07"), histogram(h2)),
                 fig(t("Excess mass below the threshold, in bins (95% interval)", "門檻下方的超額集中量，區間數，含 95% 信賴區間"),
                     bars(rows, fmt=lambda v: f"{0 if abs(v) < 0.05 else v:.1f}", label_w=190)))),
         ("reading", reading(),
          p(t("The youth loan caps the loan, not the price, so it leaves no mark in the price distribution; the binding constraint is how far prices have moved above it. The high-priced line is a notch, like the tax notches of Best and Kleven (2018): buyers and sellers give up NT$2.4 to 3.3 million of price range to stay under it.",
              "新青安限制的是貸款額度，不是房價，所以在價格分布上留不下痕跡；真正綁住買方的，是房價已經漲得遠高於這個額度。高價住宅門檻則是一種 notch，就像 Best and Kleven（2018）研究的稅制門檻：買賣雙方寧可放棄 240 萬到 330 萬元的價格區間，也要留在門檻之下。"))),
         ("method", method_head(), methods(s))],
        squeeze())


def study_cancellations() -> Study:
    s = "2026-12_Presale-Cancellations"
    v = read(s, "km_by_vintage.csv").dropna(subset=["cum_180d_pct"])
    v = v[v["vintage"] != "All"]
    vv = v.set_index("vintage")
    pm = read(s, "km_by_project_move.csv").set_index("project_move")
    cy = read(s, "km_by_city.csv").set_index("city")
    rows = [(r.vintage, r.cum_180d_pct, r.se_180d_pct, ACCENT) for r in v.itertuples()]
    moves = (("later prices lower", t("later prices lower", "後續價格較低"), DOWN), ("later prices flat", t("later prices flat", "後續價格持平"), GREY),
             ("later prices higher", t("later prices higher", "後續價格較高"), UP))
    rows_m = [(label, pm.loc[k, "cum_180d_pct"], pm.loc[k, "se_180d_pct"], c) for k, label, c in moves]
    rows_c = [(city(k), cy.loc[k, "cum_180d_pct"], cy.loc[k, "se_180d_pct"], ACCENT) for k in CITY_ORDER]
    assert cy.loc["Kaohsiung", "cum_180d_pct"] > 2 * cy.loc["All", "cum_180d_pct"], "the text says more than twice"
    ratio = pm.loc["later prices lower", "cum_180d_pct"] / pm.loc["later prices higher", "cum_180d_pct"]
    q1, q2 = vv.loc["2024Q1", "cum_180d_pct"], vv.loc["2025Q1", "cum_180d_pct"]
    kh, al = cy.loc["Kaohsiung", "cum_180d_pct"], cy.loc["All", "cum_180d_pct"]
    title, alt = titles("The cancellation cohorts", "解約世代")
    return Study(
        "the-cancellation-cohorts", s, "2026-12-15", title, alt,
        t(f"Later vintages of presale contracts cancel faster, and contracts in projects that later sold for less cancel {ratio:.1f} times as often as those in projects that sold for more.",
          f"越晚簽約的預售屋契約解約越快；後續價格走低的建案，解約率是後續價格走高建案的 {ratio:.1f} 倍。"),
        t("Every presale contract signed since July 2023 is followed until the publisher last rewrote its file. Later vintages cancel faster, and contracts whose project later sold for less cancel three times as often.",
          "2023 年 7 月以來簽訂的每一份預售屋契約，都追蹤到發布單位最後一次改寫資料檔為止。越晚簽約的世代解約越快；建案後續以較低價格成交的契約，解約率是後續價格較高者的三倍。"),
        [("vintages", t("Later vintages cancel faster", "越晚簽約，解約越快"),
          p(t(f"Of the contracts signed in the first quarter of 2024, {q1:.2f}% were cancelled within 180 days; of those signed a year later, {q2:.2f}%.",
              f"2024 年第一季簽訂的契約，有 {q1:.2f}% 在 180 天內解約；一年後簽訂的契約，這個比例是 {q2:.2f}%。"))
          + fig(t("Cancelled within 180 days of signing, by quarter of signing, % (95% interval)", "簽約後 180 天內解約的比例，依簽約季別，%，含 95% 信賴區間"),
                bars(rows, fmt=lambda x: f"{x:.2f}%", w=740, label_w=120))),
         ("underwater", t("Underwater projects", "價格走低的建案"),
          p(t(f"Contracts in projects whose later contracts were priced lower cancel {ratio:.1f} times as often as those in projects priced higher later. By market, Kaohsiung stands out at {kh:.2f}%, more than twice the rate of all seven markets together ({al:.2f}%).",
              f"建案後續契約價格較低者，其契約解約率是後續價格較高者的 {ratio:.1f} 倍。各市場之中，高雄最突出，達 {kh:.2f}%，是七大市場整體 {al:.2f}% 的兩倍以上。"))
          + pair(fig(t("By how the project's later contracts were priced", "依建案後續契約的價格走向"), bars(rows_m, fmt=lambda x: f"{x:.2f}%")),
                 fig(t("By market", "依市場"), bars(rows_c, fmt=lambda x: f"{x:.2f}%")))),
         ("reading", reading(),
          p(t("Kaplan–Meier estimates with censoring at each file's last writing less the 30-day reporting window: a lower bound that rises as the files catch up, with the wave of deliveries from 2026 still ahead. The pattern fits negative-equity cancellation, the presale form of strategic default (Guiso, Sapienza and Zingales, 2013).",
              "以 Kaplan–Meier 估計，並在各資料檔最後改寫日扣除 30 天申報期處設限：這是一個下限，會隨資料檔補齊而上升，2026 年起的大量交屋潮也還在後面。這個型態符合負資產解約，也就是預售屋版本的策略性違約，見 Guiso、Sapienza and Zingales（2013）。"))),
         ("method", method_head(), methods(s))],
        squeeze())


def study_stocks() -> Study:
    s = "2026-12_Stocks-and-Housing"
    m = read(s, "monthly.csv")
    m = m[(m["month"] >= "2018-01") & (m["month"] <= "2026-06")]
    lv = read(s, "level_model.csv")
    base = m[m["month"].str.startswith("2019")]
    norm = lambda col: list(100 * m[col] / base[col].mean())                     # noqa: E731
    rows = []
    for series, label in (("sale", t("Existing sales", "中古屋")), ("presale", t("Presale contracts", "預售屋"))):
        g = lv[lv["series"] == series].set_index("term")
        rows += [(t(f"{label}: 7th round", f"{label}：第七波"), g.loc["seventh", "pct_effect"], None, DOWN),
                 (t(f"{label}: youth loan", f"{label}：新青安"), g.loc["youth", "pct_effect"], None, GREY)]
    g = lv[lv["series"] == "sale"].set_index("term")
    pre7 = lv[(lv["series"] == "presale") & (lv["term"] == "seventh")]["pct_effect"].iloc[0]
    up10 = 100 * (math.exp(0.1 * g.loc["ret_12m", "coef"]) - 1)
    tv, s7 = g.loc["ret_12m", "t"], g.loc["seventh", "pct_effect"]
    title, alt = titles("Stocks up, homes down?", "股強房弱")
    return Study(
        "stocks-up-homes-down", s, "2026-12-15", title, alt,
        t("Stocks and housing usually move together; since 2025 they have diverged, and with the stock market held fixed, credit explains the fall in housing volume.",
          "加權指數與房市交易量通常同漲同跌，2025 年起方向出現背離；控制股市後，房市交易量下滑主要來自信用緊縮。"),
        t("In 2025 and 2026 the TAIEX more than doubled while housing volume fell. The history says stocks and housing rise together; what held housing down was credit, not a pull of money into stocks.",
          "2025 與 2026 年加權指數漲了一倍以上，房市交易量卻下滑。過去的資料顯示股市與房市會一起上漲；壓住房市的是信用，而不是資金被股市吸走。"),
        [("together", t("Stocks and homes move together", "股市與房市同向"),
          p(t(f"Over the sample, a year in which the TAIEX rose 10% went with {up10:.1f}% more existing-home sales (t = {tv:.1f}). The divergence of 2025 and 2026 is the exception, not the rule.",
              f"在樣本期間，加權指數一年上漲 10%，伴隨中古屋買賣增加 {up10:.1f}%，t 值為 {tv:.1f}。2025 與 2026 年的背離是例外，不是常態。"))
          + fig(t("TAIEX and existing-home sales, 2019 average = 100", "加權指數與中古屋買賣量，2019 年平均 = 100"), line_chart(list(m["month"].str[:7]), [
              {"name": t("TAIEX", "加權指數"), "values": norm("taiex"), "color": RUST},
              {"name": t("Existing-home sales", "中古屋買賣"), "values": norm("sale"), "color": ACCENT}], fmt=lambda v: f"{v:.0f}", ymin=0, marks=[("2024-09", round7())]))),
         ("credit", t("Credit, not stocks", "是信用，不是股市"),
          p(t(f"Holding the stock market fixed, the seventh round goes with {s7:+.0f}% existing-home sales and {pre7:+.0f}% presale contracts against the rest of the sample.",
              f"在控制股市之後，第七波管制期間相對於樣本其他期間，中古屋買賣變動 {s7:+.0f}%，預售屋契約變動 {pre7:+.0f}%。"))
          + fig(t("Volume against the rest of the sample, stock market held fixed, %", "控制股市後，相對於樣本其他期間的交易量變化，%"),
                bars(rows, fmt=lambda v: f"{v:+.0f}%", w=740, label_w=230))),
         ("reading", reading(),
          p(t("Log volume on the past-year TAIEX return, policy periods, month dummies and a trend, Newey–West errors; local projections (Jordà, 2005) give the same sign at every horizon. The central bank's policy rate stayed at 2% throughout: the tightening in these data is the quantity of credit, and a rate rise would be a new channel.",
              "以交易量取對數，對過去一年的加權指數報酬、政策期間、月份虛擬變數與趨勢做迴歸，並使用 Newey–West 標準誤；Jordà（2005）的局部投影法在每個期數都得到相同方向。央行政策利率全程維持 2%：這些資料裡的緊縮是信用的數量，升息則會是另一條新的傳導管道。"))),
         ("method", method_head(), methods(s))],
        squeeze())


def study_prices() -> Study:
    s = "2026-12_Prices-and-Rents"
    q = read(s, "city_quarter.csv")
    pv = q.pivot(index="quarter", columns="city", values="existing")
    y = read(s, "city_year.csv")
    y26 = y[y["year"] == 2026].set_index("city")
    y23 = y[y["year"] == 2023].set_index("city")
    pp = read(s, "presale_premium.csv").set_index("city")
    age = read(s, "age_profile.csv")
    a40 = age[age["age"] == "30-40"].set_index("city")
    rec = read(s, "records.csv", index_col=0)
    order = y26.loc[SIX, "existing_vs_2019_pct"].sort_values(ascending=False).index
    assert (y26.loc[SIX, "gross_yield_pct"] < y23.loc[SIX, "gross_yield_pct"]).all(), "the summary says yields fell in every city"
    yrows = []
    for k in SIX:
        yrows += [(f"{city(k)} 2023", y23.loc[k, "gross_yield_pct"], None, "#A9BDDB"), (f"{city(k)} 2026", y26.loc[k, "gross_yield_pct"], None, ACCENT)]
    n_s, n_p, n_r = (int(rec.loc[k, "value"]) for k in ("sales", "presale", "rents"))
    g = lambda k: y26.loc[k, "existing_vs_2019_pct"]                               # noqa: E731
    gy = lambda d, k: d.loc[k, "gross_yield_pct"]                                   # noqa: E731
    title, alt = titles("Prices, rents and yields", "六都房價、租金與租金收益率")
    return Study(
        "prices-rents-and-yields", s, "2026-12-14", title, alt,
        t(f"From 2019 to 2026 H1, {city(order[0])} and {city(order[1])} rose most among the six municipalities; rents lagged prices, and gross yields fell in every city.",
          f"2019 年到 2026 年上半年，六都中古屋單價以{city(order[0])}、{city(order[1])}漲幅最大；租金漲幅落後房價，每個城市的毛租金收益率都下降。"),
        t(f"How far have home prices moved in Taipei, New Taipei, Taoyuan, Taichung, Tainan and Kaohsiung since 2019? This study reads {n_s:,} existing sales, {n_p:,} presale contracts and {n_r:,} whole-unit leases from 31 quarterly releases of the actual price registration.",
          f"台北、新北、桃園、台中、台南、高雄的房價，從 2019 年以來漲了多少？本研究讀取實價登錄 31 季發布資料中的 {n_s:,} 筆中古屋買賣、{n_p:,} 筆預售屋契約與 {n_r:,} 筆整戶租賃。"),
        [("prices", t("The south rose most", "南部漲最多"),
          p(t(f"From 2019 to the first half of 2026 the median price per ping of existing homes rose {g('Tainan'):.0f}% in Tainan, {g('Kaohsiung'):.0f}% in Kaohsiung and {g('Taipei'):.0f}% in Taipei.",
              f"從 2019 年到 2026 年上半年，中古屋每坪單價中位數在台南上漲 {g('Tainan'):.0f}%，高雄上漲 {g('Kaohsiung'):.0f}%，台北上漲 {g('Taipei'):.0f}%。"))
          + fig(t("Median price per ping of existing homes by quarter, NT$ thousand", "各季中古屋每坪單價中位數，千元"), line_chart(list(pv.index), [
              {"name": city(k), "values": list(pv[k]), "color": SIX_COL[k]} for k in SIX], fmt=lambda v: f"{v / 1000:,.0f}"))
          + fig(t("Change in the median price per ping, 2019 to 2026 H1", "每坪單價中位數變化，2019 年至 2026 上半年"),
                bars([(city(k), g(k), None, ACCENT) for k in order], fmt=lambda v: f"{v:+.0f}%", w=740, label_w=120))),
         ("rents", t("Rents lag prices", "租金追不上房價"),
          p(t(f"Gross yields, twelve months of median rent over the median price per ping, fell in every city from 2023 to 2026: Taipei from {gy(y23, 'Taipei'):.2f}% to {gy(y26, 'Taipei'):.2f}%, Taichung from {gy(y23, 'Taichung'):.2f}% to {gy(y26, 'Taichung'):.2f}%. They are ratios of medians, before costs and vacancy.",
              f"毛租金收益率是十二個月的租金中位數除以每坪單價中位數。2023 到 2026 年間，每個城市的毛租金收益率都下降：台北從 {gy(y23, 'Taipei'):.2f}% 降到 {gy(y26, 'Taipei'):.2f}%，台中從 {gy(y23, 'Taichung'):.2f}% 降到 {gy(y26, 'Taichung'):.2f}%。這是中位數之比，尚未扣除成本與空置。"))
          + fig(t("Gross rental yield, 2023 and 2026 H1, %", "毛租金收益率，2023 年與 2026 上半年，%"), bars(yrows, fmt=lambda v: f"{v:.2f}%", w=740, label_w=150))),
         ("presale", t("Presale and building age", "預售屋與屋齡"),
          p(t("Over the last four quarters a presale contract cost more per ping than an existing home up to five years old in every city, most of all in Taichung; homes 30 to 40 years old sold a third or more below the newest.",
              "最近四季，每個城市的預售屋每坪價格都高於屋齡五年以內的中古屋，以台中最明顯；屋齡 30 到 40 年的房子，價格比最新的房子低三分之一以上。"))
          + pair(fig(t("Presale premium over existing homes up to five years old", "預售屋相對屋齡五年內中古屋的溢價"),
                     bars([(city(k), pp.loc[k, "presale_premium_pct"], None, ACCENT) for k in SIX], fmt=lambda v: f"{v:+.0f}%", label_w=120)),
                 fig(t("Homes 30 to 40 years old against the newest", "屋齡 30 到 40 年相對最新的房子"),
                     bars([(city(k), a40.loc[k, "vs_newest_pct"], None, RUST) for k in SIX], fmt=lambda v: f"{v:+.0f}%", label_w=120)))),
         ("method", method_head(), methods(s))],
        t("Prices and rents", "房價與租金"))


# ── Page frame ──────────────────────────────────────────────
ZH_FONT = "noto-serif-tc-atlas.woff2"
CSS = """
@font-face{font-family:'Source Serif 4 Variable';font-weight:200 900;font-display:swap;src:url(ROOT/fonts/source-serif-4-latin-opsz-normal.woff2) format('woff2-variations')}
@font-face{font-family:'Noto Serif TC Atlas';font-weight:400 700;font-display:swap;src:url(ROOT/fonts/ZHFONT) format('woff2')}
@font-face{font-family:'JetBrains Mono Variable';font-weight:100 800;font-display:swap;src:url(ROOT/fonts/jetbrains-mono-latin-wght-normal.woff2) format('woff2-variations')}
:root{--bg:#FBFBF9;--raised:#fff;--ink:#15202E;--ink2:#3F4958;--ink3:#5F6775;--rule:#DDE1E6;--rule2:#C9CED6;--accent:#1D3557;--accent-h:#2A4A7F;--soft:rgba(29,53,87,.07);
--serif:'Source Serif 4 Variable','Noto Serif TC Atlas',Georgia,serif;--mono:'JetBrains Mono Variable',ui-monospace,monospace;
--fs-page:clamp(1.75rem,3.6vw,2.125rem);--fs-section:1.3125rem;--fs-item:1.0625rem;--fs-meta:.875rem;--rail:15rem;--gutter:clamp(1.5rem,4vw,3.5rem)}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;color:var(--ink);font:1rem/1.75 var(--serif);font-optical-sizing:auto;font-variant-numeric:lining-nums tabular-nums;background:var(--bg) radial-gradient(circle,#E3E5E8 1px,transparent 1px);background-size:28px 28px}
html[lang^=zh] body{font-weight:450;letter-spacing:.02em}html[lang^=zh] .prose p,html[lang^=zh] .lead,html[lang^=zh] .intro{line-height:1.9}
h1,h2,h3{font-weight:650;line-height:1.25;margin:0}p{margin:0}
a{color:var(--accent);text-decoration:underline;text-underline-offset:.18em;text-decoration-thickness:1px}a:hover{color:var(--accent-h)}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:2px}code{font-family:var(--mono);font-size:.82em}
.wrap{max-width:68rem;margin-inline:auto;padding-inline:clamp(1.25rem,4vw,2.5rem)}main{display:block;padding-bottom:clamp(4rem,9vw,6rem)}
.justify,.prose p,.study p.sum,.lead{text-align:justify;text-justify:inter-character;hyphens:auto}
html[lang=en] .justify,html[lang=en] .prose p,html[lang=en] .study p.sum,html[lang=en] .lead{text-justify:inter-word}
@media(max-width:560px){.justify,.prose p,.study p.sum,.lead{text-align:left}}
.site-header{background:color-mix(in srgb,var(--bg) 94%,transparent);border-bottom:1px solid var(--rule)}
.site-header .wrap{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem 1.5rem;min-height:4rem;padding-block:.75rem}
.brand{font-weight:650;color:var(--ink);text-decoration:none;letter-spacing:0}.brand:hover{color:var(--accent)}
.site-nav{display:flex;flex-wrap:wrap;align-items:center;gap:.25rem 1.5rem;font-size:var(--fs-meta);letter-spacing:0}.site-nav>a{color:var(--ink2);text-decoration:none;padding-block:.3rem}.site-nav>a:hover{color:var(--accent)}
.site-nav>a[aria-current=page]{color:var(--accent);box-shadow:inset 0 -2px 0 var(--accent)}.site-nav .me{padding-left:1.5rem;border-left:1px solid var(--rule)}
.lang{display:inline-flex;border:1px solid var(--rule2);border-radius:4px;overflow:hidden;background:var(--raised)}
.lang a{padding:.15rem .6rem;font-size:.8125rem;font-weight:600;line-height:1.5;color:var(--ink2);text-decoration:none;font-family:var(--mono);letter-spacing:.02em}.lang a+a{border-left:1px solid var(--rule2)}
.lang a:hover{background:var(--soft);color:var(--accent)}.lang a[aria-current=true]{background:var(--accent);color:#fff}
.site-footer{border-top:1px solid var(--rule);background:var(--raised)}.site-footer .wrap{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.5rem 1.5rem;padding-block:1.75rem 2.25rem;font-size:var(--fs-meta);color:var(--ink3)}
.btn{display:inline-block;font-size:var(--fs-meta);font-weight:600;line-height:1.4;padding:.6rem 1.15rem;border:1px solid var(--accent);border-radius:4px;background:var(--accent);color:#fff;text-decoration:none;letter-spacing:0;transition:background .14s,border-color .14s,color .14s}
.btn:hover{background:var(--accent-h);border-color:var(--accent-h);color:#fff}.btn.ghost{background:var(--raised);color:var(--ink);border-color:var(--rule2)}.btn.ghost:hover{border-color:var(--accent);color:var(--accent);background:var(--soft)}
.actions{display:flex;flex-wrap:wrap;gap:.75rem;margin-top:2.25rem}
.page-head{padding-top:clamp(2.5rem,6vw,4rem)}.page-head h1,.article h1{font-size:var(--fs-page);letter-spacing:-.01em}
.sub{display:block;font-size:var(--fs-section);font-weight:500;color:var(--ink2);margin-top:.5rem;letter-spacing:0}
.lead{margin-top:1.1rem;font-size:var(--fs-item);color:var(--ink2);line-height:1.7}.facts-line{margin-top:1.1rem;font-size:var(--fs-meta);color:var(--ink3)}.facts-line .area{color:var(--accent);font-weight:600}
.block{margin-top:clamp(2.75rem,6vw,3.75rem);padding-top:1.75rem;border-top:1px solid var(--rule)}.block.bare{padding-top:0;border-top:0}.block-head{display:flex;align-items:baseline;justify-content:space-between;gap:1rem;margin-bottom:1.25rem}
.block-head h2{font-size:var(--fs-section);letter-spacing:-.01em}.block-head .note{font-size:var(--fs-meta);color:var(--ink3)}.intro{color:var(--ink2)}
.home .page-head{padding-top:clamp(1.25rem,3vw,1.75rem)}.home .page-head h1{font-size:1.5rem}html[lang^=zh] .home .page-head h1{letter-spacing:.04em}.home .block{margin-top:1.1rem;padding-top:1.1rem}
.home .block-head{margin-bottom:.9rem}.home .fig{margin-bottom:2rem}.home .fig-title{margin-bottom:.6rem}.home .intro{font-size:.9375rem;line-height:1.8}
.home-grid{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:clamp(2rem,5vw,4rem)}
.studies{list-style:none;margin:0;padding:0;border-top:1px solid var(--rule)}.study{border-bottom:1px solid var(--rule)}
.study a.row{display:grid;grid-template-columns:6.5rem minmax(0,1fr) auto;gap:.25rem 1.5rem;align-items:baseline;padding:1.1rem .25rem;text-decoration:none;color:inherit;transition:background .14s}
.study a.row:hover{background:var(--soft)}.study a.row:hover h3{color:var(--accent)}
.study time{font-size:var(--fs-meta);color:var(--ink3);letter-spacing:0}.study h3{font-size:var(--fs-item);color:var(--ink)}.study h3 .alt{font-weight:450;font-size:.9375rem;color:var(--ink3);margin-left:.6rem;letter-spacing:0}
.study p.sum{grid-column:2;color:var(--ink2);margin-top:.3rem;font-size:.95rem;line-height:1.7}.study .tag{grid-column:2;font-size:var(--fs-meta);color:var(--accent)}.study .go{grid-row:1;grid-column:3;color:var(--ink3)}
.compact .study a.row{grid-template-columns:minmax(0,1fr);padding:.8rem .25rem}.compact .study p.sum,.compact .study .tag{grid-column:1}.compact .study .tag{margin-top:.15rem}.compact .study .tag time{color:var(--ink3)}.compact .study .sep{color:var(--rule2);margin-inline:.2rem}
.home .compact .study a.row{padding:.7rem .25rem}.home .compact .study p.sum{margin-top:.15rem;font-size:.9rem;line-height:1.6}.home .actions{margin-top:1rem}
.rail{display:grid;grid-template-columns:var(--rail) minmax(0,1fr);column-gap:var(--gutter)}.rail-main{min-width:0;grid-column:2}
.article{padding-top:clamp(2.5rem,6vw,4rem)}.article .breadcrumb{grid-row:1;font-size:var(--fs-meta);color:var(--ink3);margin-bottom:1.25rem}.breadcrumb a{color:var(--ink2)}
.article .head{grid-row:2}.article .toc-col{grid-column:1;grid-row:2/span 2}.article .body{grid-row:3;margin-top:3rem}
.toc{position:sticky;top:2rem}.toc-title{padding-top:calc((var(--fs-page) - var(--fs-section)) * .92);font-size:var(--fs-section);font-weight:700;line-height:1.2;letter-spacing:-.01em}
.toc ol{list-style:none;margin:1rem 0 0;padding:0;border-left:1px solid var(--rule2)}.toc li+li{margin-top:.35rem}
.toc a{display:block;padding:.15rem 0 .15rem 1rem;margin-left:-1px;border-left:2px solid transparent;font-size:var(--fs-item);color:var(--ink2);line-height:1.5;text-decoration:none}.toc a:hover{color:var(--accent);border-left-color:var(--accent)}
.prose p{color:var(--ink2)}.prose p+p{margin-top:1.1rem}.prose h2{font-size:var(--fs-section);margin:3.5rem 0 .9rem;scroll-margin-top:2rem;letter-spacing:-.01em}.prose section:first-child h2{margin-top:0}#overview{scroll-margin-top:2rem}
html[lang^=zh] .prose h2,html[lang^=zh] .toc-title,html[lang^=zh] .block-head h2{letter-spacing:.02em}
.fig{margin:2.75rem 0 3.5rem}.home-grid .fig{margin-top:0}.fig-title{font-weight:600;color:var(--ink);line-height:1.5;margin-bottom:1rem}.fig-source{margin-top:.9rem;font-size:var(--fs-meta);line-height:1.65;color:var(--ink3)}
.fig-legend{display:flex;flex-wrap:wrap;gap:.25rem 1.5rem;list-style:none;margin:.8rem 0 0;padding:0}.fig-legend li{display:flex;align-items:center;gap:.45rem;font-size:var(--fs-meta);color:var(--ink2)}.fig-legend i{flex:none;width:.8rem;height:.8rem;border-radius:2px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:3rem}
svg{width:100%;height:auto;display:block;font-family:var(--serif);font-variant-numeric:lining-nums tabular-nums;letter-spacing:0}.ax{font-size:12px;fill:var(--ink3)}.lb{font-size:12.5px;fill:var(--ink2)}.vl{font-size:12.5px;fill:var(--ink)}
@media(max-width:900px){.home-grid,.pair{grid-template-columns:1fr}.pair{gap:0}}
@media(max-width:760px){.rail{grid-template-columns:minmax(0,1fr)}.rail-main{grid-column:1}.article .toc-col{display:none}.study a.row{grid-template-columns:minmax(0,1fr)}.study p.sum,.study .tag{grid-column:1}.study .go{display:none}.site-nav .me{padding-left:0;border-left:0}}
"""


def href(root: str, path: str) -> str:
    return (root + path) or "./"


def head(title: str, desc: str, path: str, ld: list[dict], kind: str = "website", extra: str = "") -> tuple[str, str]:
    """Page head for `path` (relative to the language root); returns (html, root), root being the way back to web/."""
    full = lang_prefix() + path
    root = "../" * full.count("/")
    url = BASE + full
    alts = "".join(f'<link rel="alternate" hreflang="{HREFLANG[lg]}" href="{BASE + lang_prefix(lg) + path}">' for lg in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE + path}">'
    locale, other = ("zh_TW", "en_US") if LANG == "zh" else ("en_US", "zh_TW")
    preload = f'<link rel="preload" href="{root}fonts/{ZH_FONT}" as="font" type="font/woff2" crossorigin>' if LANG == "zh" else ""
    lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    page = f"""<!doctype html><html lang="{HREFLANG[LANG]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><meta name="author" content="Zih-Jyun (Derek) Huang"><meta name="robots" content="index, follow">
<link rel="canonical" href="{url}">{alts}<link rel="sitemap" type="application/xml" href="{BASE}sitemap.xml">
<meta property="og:type" content="{kind}"><meta property="og:site_name" content="Atlas"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:locale" content="{locale}"><meta property="og:locale:alternate" content="{other}">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(desc)}">{extra}
<link rel="preload" href="{root}fonts/source-serif-4-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>{preload}
<style>{CSS.replace("ROOT/", root).replace("ZHFONT", ZH_FONT)}</style>{lds}</head><body>"""
    return page, root


def header(root: str, active: str, path: str) -> str:
    cur = lambda k: ' aria-current="page"' if k == active else ""                # noqa: E731
    home_href = href(root, lang_prefix())
    switch = "".join(f'<a href="{href(root, lang_prefix(lg) + path)}" hreflang="{HREFLANG[lg]}" lang="{HREFLANG[lg]}"'
                     + (' aria-current="true"' if lg == LANG else "") + f">{lg.upper()}</a>" for lg in LANGS)
    return f"""<header class="site-header"><div class="wrap"><a class="brand" href="{home_href}">Atlas</a>
<nav class="site-nav" aria-label="Main"><a href="{home_href}"{cur("home")}>Home</a><a href="{href(root, lang_prefix() + "studies/")}"{cur("studies")}>Studies</a>
<span class="lang" role="group" aria-label="Language">{switch}</span><a class="me" href="{SITE}">zihjyunderek</a></nav></div></header>"""


def footer() -> str:
    data = t("Data: actual price registration (實價登錄), Ministry of the Interior, Open Government Data License 1.0; TAIEX, Taiwan Stock Exchange.",
             "資料：內政部實價登錄，採政府資料開放授權條款第 1 版；加權指數，臺灣證券交易所。")
    return f"""<footer class="site-footer"><div class="wrap"><span>{data}</span>
<span><a href="{REPO}">Code on GitHub</a> &nbsp; <a href="{SITE}">zihjyunderek</a></span></div></footer></body></html>"""


def study_list(studies: list[Study], root: str, compact: bool = False) -> str:
    """Studies as rows; compact (home page, article foot) puts series and date on one line under the summary."""
    other = HREFLANG["en" if LANG == "zh" else "zh"]
    items = ""
    for st in studies:
        when = f'<time datetime="{st.date}">{st.date}</time>'
        h3 = f'<h3>{esc(st.title)}<span class="alt" lang="{other}">{esc(st.alt)}</span></h3>'
        if compact:
            inner = f'{h3}<p class="sum">{esc(st.summary)}</p><span class="tag">{esc(st.series)} <span class="sep">|</span> {when}</span>'
        else:
            inner = f'{when}{h3}<span class="go" aria-hidden="true">→</span><p class="sum">{esc(st.summary)}</p><span class="tag">{esc(st.series)}</span>'
        items += f'<li class="study"><a class="row" href="{root}{lang_prefix()}studies/{st.slug}/">{inner}</a></li>'
    return f'<ul class="studies{" compact" if compact else ""}">{items}</ul>'


def price_trend() -> tuple[str, str]:
    tr = pd.read_csv(STUDIES / "2026-12_Price-Trend" / "data" / "quarterly.csv")
    pv = tr.pivot(index="place", columns="quarter", values="price")
    x = list(pv.columns)
    series = [{"name": city("Taiwan"), "values": list(pv.loc["Taiwan"]), "color": INK, "width": 2.8}]
    series += [{"name": city(k), "values": list(pv.loc[k]), "color": SIX_COL[k], "width": 1.5} for k in SIX]
    tw = pv.loc["Taiwan"]
    chg = pv[x[-1]] / pv["2024Q3"] - 1
    assert (pv.loc[["Taipei", "New Taipei"]].idxmax(axis=1) == x[-1]).all(), "the note says Taipei and New Taipei are at new highs"
    y0, q0, y1, q1 = x[0][:4], x[0][-1], x[-1][:4], x[-1][-1]
    assert (chg[["Kaohsiung", "Taichung"]] < 0).all(), "the note says Kaohsiung and Taichung sit below their 2024 levels"
    flat = "大致持平" if abs(chg["Taiwan"]) < 0.01 else f"變動 {chg['Taiwan']:+.1%}"
    flat_en = "has barely moved" if abs(chg["Taiwan"]) < 0.01 else f"has moved {chg['Taiwan']:+.1%}"
    note = t(f"For Taiwan as a whole the median existing home sold for NT${tw.iloc[0] / 1000:,.0f} thousand per ping in {y0} Q{q0} "
             f"and NT${tw.iloc[-1] / 1000:,.0f} thousand in {y1} Q{q1}. Since the seventh round of credit controls in 2024 Q3 the national median "
             f"{flat_en}; Taipei and New Taipei are at new highs, while Kaohsiung and Taichung sit below their 2024 levels.",
             f"全台中古屋每坪單價中位數，從 {y0} 年第 {q0} 季的 {tw.iloc[0] / 1000:,.0f} 千元，漲到 {y1} 年第 {q1} 季的 {tw.iloc[-1] / 1000:,.0f} 千元。"
             f"2024 年第三季第七波信用管制以來，全台中位數{flat}；台北與新北創新高，高雄與台中仍低於 2024 年的水準。")
    link = f'<a href="{TREE}/2026-12_Price-Trend">{t("Table and code", "表格與程式碼")}</a>'
    chart = fig(t("Median price per ping of existing homes by quarter, NT$ thousand", "各季中古屋每坪單價中位數，千元"),
                line_chart(x, series, fmt=lambda v: f"{v / 1000:,.0f}", w=560, h=300, marks=[("2024Q3", round7())]),
                t(f"Arm's-length residential sales with a unit price, parking taken out, top and bottom 1% cut by place and year; quarters with fewer than 30 sales are left blank. Contracts from {y0} Q1 to {y1} Q{q1}. {link}.",
                  f"正常交易且有單價的住宅買賣，扣除車位，依地區與年度剔除最高與最低各 1%；成交少於 30 筆的季度留白。契約期間 {y0} 年第 1 季至 {y1} 年第 {q1} 季。{link}。"))
    return chart, note


def home(studies: list[Study]) -> str:
    chart, note = price_trend()
    desc = t("Taiwan's housing market read from the public record: home prices since 2013 and studies of the 2024-2026 credit tightening, built from the Ministry of the Interior's actual price registration.",
             "從內政部實價登錄看台灣房市：2013 年以來的房價走勢，以及 2024 至 2026 年信用緊縮的專題研究。")
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "Atlas", "url": BASE + lang_prefix(), "description": desc, "inLanguage": HREFLANG[LANG], "author": PERSON},
          {"@context": "https://schema.org", "@type": "Dataset", "name": t("Median price per ping of existing homes in Taiwan and the six municipalities, quarterly", "全台與六都中古屋每坪單價中位數，季資料"),
           "description": t("Quarterly median unit price of existing-home sales from the actual price registration, for Taiwan and the six municipalities, 2013 to 2026.",
                            "依實價登錄計算的全台與六都中古屋每坪單價中位數，2013 至 2026 年，季資料。"),
           "url": BASE + lang_prefix(), "creator": PERSON, "license": "https://data.gov.tw/license", "isAccessibleForFree": True,
           "spatialCoverage": "Taiwan", "temporalCoverage": "2013/2026", "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv",
           "contentUrl": "https://raw.githubusercontent.com/zihjyunderek/Atlas/main/studies/2026-12_Price-Trend/data/quarterly.csv"}}]
    title = t("Taiwan Housing Studies Database", "台灣房市專題資料庫")
    page, root = head(t("Atlas | Taiwan Housing Studies Database", "Atlas | 台灣房市專題資料庫"), desc, "", ld)
    return (page + header(root, "home", "") + f"""
<main class="wrap home"><header class="page-head"><h1>{esc(title)}</h1></header>
<div class="home-grid block"><section><div class="block-head"><h2>{t("Prices", "房價")}</h2><span class="note">{t("Taiwan and the six municipalities", "全台與六都")}</span></div>
{chart}<p class="intro justify">{esc(note)}</p></section>
<section><div class="block-head"><h2>{t("Studies", "專題研究")}</h2><span class="note">{t("newest first", "由新到舊")}</span></div>{study_list(studies[:4], root, compact=True)}
<div class="actions"><a class="btn" href="{href(root, lang_prefix() + "studies/")}">See all studies ({len(studies)})</a></div></section></div>
</main>""" + footer())


def studies_page(studies: list[Study]) -> str:
    desc = t("Every Atlas study of Taiwan's housing market, newest first: presale volume and prices, the NT$10 million ceiling, presale cancellations, stocks and housing, and prices, rents and yields.",
             "Atlas 所有的台灣房市專題研究，由新到舊：預售屋量價、千萬天花板、預售屋解約、股市與房市，以及房價、租金與收益率。")
    base = BASE + lang_prefix()
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": t("Atlas studies", "Atlas 專題研究"), "url": base + "studies/", "description": desc,
           "inLanguage": HREFLANG[LANG], "author": PERSON,
           "hasPart": [{"@type": "Article", "headline": st.title, "url": f"{base}studies/{st.slug}/", "datePublished": st.date} for st in studies]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": base}, {"@type": "ListItem", "position": 2, "name": "Studies", "item": base + "studies/"}]}]
    title, alt = titles("Studies", "專題研究")
    page, root = head(f"{title} – Atlas", desc, "studies/", ld)
    lead = t("Each study asks one question of the actual price registration and answers it with charts and tables built from the public files. The code and every table are on GitHub.",
             "每一篇研究都向實價登錄提出一個問題，再用公開資料建出的圖表回答。程式碼與所有表格都放在 GitHub。")
    return (page + header(root, "studies", "studies/") + f"""
<main class="wrap"><header class="page-head"><h1>{esc(title)}<span class="sub">{esc(alt)}</span></h1>
<p class="lead">{esc(lead)}</p></header>
<div class="block bare">{study_list(studies, root)}</div></main>""" + footer())


def article(st: Study, studies: list[Study]) -> str:
    path = f"studies/{st.slug}/"
    url = BASE + lang_prefix() + path
    base = BASE + lang_prefix()
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": st.title, "alternativeHeadline": st.alt, "description": st.summary, "url": url,
           "mainEntityOfPage": url, "datePublished": st.date, "dateModified": st.date, "inLanguage": HREFLANG[LANG], "author": PERSON, "publisher": PERSON,
           "isPartOf": {"@type": "WebSite", "name": "Atlas", "url": base}, "isBasedOn": "https://plvr.land.moi.gov.tw/DownloadOpenData"},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": base}, {"@type": "ListItem", "position": 2, "name": "Studies", "item": base + "studies/"},
              {"@type": "ListItem", "position": 3, "name": st.title, "item": url}]}]
    extra = f'<meta property="article:published_time" content="{st.date}"><meta property="article:author" content="{SITE}">'
    toc = "".join(f'<li><a href="#{sid}">{esc(hd)}</a></li>' for sid, hd, _ in st.sections)
    body = "".join(f'<section><h2 id="{sid}">{esc(hd)}</h2>{content}</section>' for sid, hd, content in st.sections)
    others = [o for o in studies if o.slug != st.slug][:3]
    page, root = head(f"{st.title} – Atlas", st.summary, path, ld, "article", extra)
    home_href, list_href = href(root, lang_prefix()), href(root, lang_prefix() + "studies/")
    return (page + header(root, "studies", path) + f"""
<main><article class="wrap rail article"><nav class="rail-main breadcrumb" aria-label="Breadcrumb"><a href="{home_href}">Home</a> / <a href="{list_href}">Studies</a> / <span>{esc(st.title)}</span></nav>
<aside class="toc-col"><nav class="toc" aria-label="Contents"><p class="toc-title">{t("Contents", "目錄")}</p><ol><li><a href="#overview">{t("Overview", "摘要")}</a></li>{toc}<li><a href="#more">{t("More studies", "更多專題")}</a></li></ol></nav></aside>
<header class="rail-main head"><h1>{esc(st.title)}<span class="sub" lang="{HREFLANG["en" if LANG == "zh" else "zh"]}">{esc(st.alt)}</span></h1>
<p class="lead" id="overview">{esc(st.lede)}</p><p class="facts-line"><span class="area">{esc(st.series)}</span> | <time datetime="{st.date}">{st.date}</time></p>
<div class="actions"><a class="btn" href="{TREE}/{st.folder}">Method and tables on GitHub ↗</a></div></header>
<div class="rail-main prose body">{body}
<section><h2 id="more">{t("More studies", "更多專題")}</h2>{study_list(others, root, compact=True)}</section><div class="actions"><a class="btn ghost" href="{list_href}">All studies</a></div></div></article></main>""" + footer())


def sitemap(pages: list[tuple[str, str]]) -> str:
    """Every page in both languages, each entry listing its alternates (Google's hreflang-in-sitemap form)."""
    body = ""
    for path, date in pages:
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{HREFLANG[lg]}" href="{BASE + lang_prefix(lg) + path}"/>' for lg in LANGS)
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE + path}"/>'
        body += "".join(f"<url><loc>{BASE + lang_prefix(lg) + path}</loc><lastmod>{date}</lastmod>{alts}</url>" for lg in LANGS)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            f'xmlns:xhtml="http://www.w3.org/1999/xhtml">{body}</urlset>\n')


# ── Chinese typeface ────────────────────────────────────────
# Noto Serif TC is the Traditional Chinese face of Source Han Serif, the CJK companion of
# Source Serif 4: same design family, so Latin and Chinese sit together on one line. The full
# variable font is 17 MB; the pages ship only the characters they use, weights 400 to 700.
ZH_FONT_URL = "https://github.com/google/fonts/raw/main/ofl/notoseriftc/NotoSerifTC%5Bwght%5D.ttf"
ZH_FONT_CACHE = ROOT / "data" / "raw" / "fonts" / "NotoSerifTC[wght].ttf"      # gitignored, downloaded once


def zh_font(pages: list[str]) -> None:
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    if not ZH_FONT_CACHE.exists():
        import requests

        ZH_FONT_CACHE.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(ZH_FONT_URL, timeout=120)
        r.raise_for_status()
        ZH_FONT_CACHE.write_bytes(r.content)
    chars = {ord(c) for text in pages for c in text if ord(c) > 0x2000} | {ord(c) for c in "0123456789%.,:;()+-"}
    font = TTFont(ZH_FONT_CACHE)
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.hinting = False
    opts.desubroutinize = True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=sorted(chars))
    sub.subset(font)
    font = instancer.instantiateVariableFont(font, {"wght": (400, 700)})
    font.flavor = "woff2"
    out = WEB / "fonts" / ZH_FONT
    font.save(out)
    print(f"wrote {out.relative_to(ROOT).as_posix()} ({out.stat().st_size / 1024:.0f} kB, {len(chars)} characters)")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {path.relative_to(ROOT).as_posix()} ({path.stat().st_size / 1024:.0f} kB)")


def main() -> None:
    global LANG
    out: dict[Path, str] = {}
    pages: list[tuple[str, str]] = []
    for lang in LANGS:
        LANG = lang
        studies = [study_volume(), study_thresholds(), study_cancellations(), study_stocks(), study_prices()]
        studies.sort(key=lambda st: st.date, reverse=True)       # stable: the series keeps its order
        d = WEB / lang_prefix()
        out[d / "index.html"] = home(studies)
        out[d / "studies" / "index.html"] = studies_page(studies)
        for st in studies:
            out[d / "studies" / st.slug / "index.html"] = article(st, studies)
        if lang == "zh":
            latest = max(st.date for st in studies)
            pages = [("", latest), ("studies/", latest)] + [(f"studies/{st.slug}/", st.date) for st in studies]
    LANG = "zh"
    zh_font(list(out.values()))
    for path, text in out.items():
        write(path, text)
    write(WEB / "sitemap.xml", sitemap(pages))


if __name__ == "__main__":
    main()
