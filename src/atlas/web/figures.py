# ruff: noqa: E501  (SVG and HTML templates read best as whole lines)
"""The studies' own tables, read once, and the figures that more than one page draws from them.

Every number comes from studies/*/data/*.csv; the words around the numbers are chosen by the rules here.
Functions return text in the language being built (lang.py).
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from atlas.catalog import ROOT
from atlas.web.charts import (
    CITIES,
    DISTRICTS,
    WIDTHS,
    Series,
    chart_data,
    classify,
    district_paths,
    esc,
    lines_svg,
    ok,
    union_box,
)
from atlas.web.lang import now, t

STUDIES = ROOT / "studies"
REPO = "https://github.com/zihjyunderek/Atlas"

VOLUME, CEILING, CANCEL = "2026-12_Presale-Volume-Price", "2026-12_Price-Thresholds", "2026-12_Presale-Cancellations"
STOCKS, PRICES = "2026-12_Stocks-and-Housing", "2026-12_Prices-and-Rents"
KEY = {"Taiwan": "tw", "Seven markets": "tw", "All": "tw", "Taipei": "tp", "New Taipei": "nt", "Taoyuan": "ty", "Hsinchu City": "hc", "Hsinchu County": "hs",
       "Taichung": "tc", "Tainan": "tn", "Kaohsiung": "kh"}
ZH = {"Taiwan": "全台", "Seven markets": "七大市場", "All": "七大市場", "Taipei": "台北", "New Taipei": "新北", "Taoyuan": "桃園", "Hsinchu City": "新竹市",
      "Hsinchu County": "新竹縣", "Taichung": "台中", "Tainan": "台南", "Kaohsiung": "高雄"}
SIX = ["Taipei", "New Taipei", "Taoyuan", "Taichung", "Tainan", "Kaohsiung"]
EIGHT = ["Taipei", "New Taipei", "Taoyuan", "Hsinchu City", "Hsinchu County", "Taichung", "Tainan", "Kaohsiung"]
MARK_QUARTER = "2024Q3"
FILES_WRITTEN = "2026-12-07"          # when the publisher last wrote the newest season the studies read (115S3)


def read(study: str, name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(STUDIES / study / "data" / name, **kw)


# ── Names and words ─────────────────────────────────────────
def city(key: str) -> str:
    return t("Seven markets" if key == "All" else key, ZH[key])


def district(code: str) -> str:
    """'Da'an, Taipei', or '台北 大安區'; a city that is one unit goes by its own name."""
    p = DISTRICTS[code]
    if p["city"].startswith("Hsinchu C") and p["en"] == p["city"]:
        return city(p["city"])
    return t(f"{p['en']}, {p['city']}", f"{ZH[p['city']]} {p['name']}")


def seventh() -> str:
    return t("Seventh round", "第七波信用管制")


def qname(q: str) -> str:
    return f"{q[:4]} Q{q[-1]}" if "Q" in q else q


# ── Data, read once ─────────────────────────────────────────
monthly = read(VOLUME, "monthly.csv")
index_ = read(VOLUME, "index.csv").pivot(index="month", columns="city", values="presale_index")
change = read(VOLUME, "city_change.csv").set_index("city")
dchange = read(VOLUME, "district_change.csv")
dlatest = read(PRICES, "district_latest.csv")
cyear = read(PRICES, "city_year.csv")
shares = read(CEILING, "price_band_shares.csv")
km_city = read(CANCEL, "km_by_city.csv").set_index("city")
km_vint = read(CANCEL, "km_by_vintage.csv").set_index("vintage")
stocks = read(STOCKS, "monthly.csv")

yield_ = cyear.pivot(index="year", columns="city", values="gross_yield_pct").loc[2023:]
share10 = 100 * shares.pivot(index="year", columns="city", values="share_le_10m")
CODE = {(p["city"], p["name"]): code for code, p in DISTRICTS.items()}
# how far presale contracts and existing sales fell, and by how much the presale index rose, 2024 H1 to 2026 H1
FALL_PRE, FALL_SALE = -change.loc["Seven markets", "presale_volume_chg_pct"], -change.loc["Seven markets", "sale_volume_chg_pct"]
RISE = change.loc[EIGHT, "presale_index_chg_pct"]


# ── Charts used on more than one page ───────────────────────
def responsive(x: list[str], series: list[Series], heights: tuple[int, int, int], periods: dict[str, int], widths=WIDTHS, xname=qname, **kw) -> str:
    """A line chart at three widths and for every period; CSS shows one, atlas.js adds the crosshair."""
    fmt = kw.get("fmt", lambda v: f"{v:,.0f}")
    body = ""
    for key, start in periods.items():
        svgs = "".join(lines_svg(x, series, w, h, start=start, cls=cls, xname=xname, **kw) for (w, cls), h in zip(widths, heights, strict=True))
        body += f'<div data-p="{key}">{svgs}</div>' if len(periods) > 1 else svgs
    return f'<div class="cv" data-lines>{body}{chart_data(x, series, fmt, xname)}</div>'


def periods(x: list[str], per_year: int) -> dict[str, int]:
    n = len(x)
    out = {"1y": n - per_year - 1, "3y": n - 3 * per_year - 1, "5y": n - 5 * per_year - 1, "all": 0}
    return {k: v for k, v in out.items() if v >= 0}


def period_buttons(name: str, keys: list[str], checked: str = "all") -> str:
    label = {"1y": "1Y", "3y": "3Y", "5y": "5Y", "all": "All"}
    return f'<div class="seg per" role="radiogroup" aria-label="{t("Period", "期間")}">' + "".join(
        f'<label><input type="radio" name="{name}" value="{k}"{" checked" if k == checked else ""}><span>{label[k]}</span></label>' for k in keys) + "</div>"


def pick_buttons(name: str, cities: list[str]) -> str:
    items = [("all", t("All", "全部"), "")] + [(KEY[c], city(c), KEY[c]) for c in cities]
    return f'<div class="seg pick" role="radiogroup" aria-label="{t("Market", "市場")}">' + "".join(
        f'<label><input type="radio" name="{name}" value="{k}"{" checked" if k == "all" else ""}><span>{f"""<i class="{c}"></i>""" if c else ""}{esc(n)}</span></label>' for k, n, c in items) + "</div>"


# ── District maps ───────────────────────────────────────────
@dataclass(frozen=True)
class Measure:
    """One measure on the district maps: its classes, their colours and names, and the two kinds of blank."""

    breaks: tuple[float, ...]
    colours: tuple[str, ...]
    zh: tuple[str, ...]              # button, class names, no value, outside the scope
    en: tuple[str, ...]

    @property
    def words(self) -> tuple[str, ...]:
        return t(self.en, self.zh)


SEQ = ("--seq-1", "--seq-2", "--seq-3", "--seq-4", "--seq-5")
MEASURES = {
    "price": Measure((200, 300, 450, 700), SEQ, ("中古屋單價", "低於 200", "200 至 300", "300 至 450", "450 至 700", "700 以上", "成交少於 30 筆", "不在六都"),
                     ("Existing-home price", "Under 200", "200 to 300", "300 to 450", "450 to 700", "700 and over", "Fewer than 30 sales", "Outside the six")),
    "yield": Measure((1.6, 1.9, 2.2, 2.6), SEQ, ("毛租金收益率", "低於 1.6", "1.6 至 1.9", "1.9 至 2.2", "2.2 至 2.6", "2.6 以上", "買賣或租賃少於 30 筆", "不在六都"),
                     ("Gross rental yield", "Under 1.6", "1.6 to 1.9", "1.9 to 2.2", "2.2 to 2.6", "2.6 and over", "Fewer than 30 sales or leases", "Outside the six")),
    "vol": Measure((-80, -50, 0), ("--neg-3", "--neg-2", "--neg-1", "--pos-0"), ("預售屋契約變化", "減少 80% 以上", "減少 50% 至 80%", "減少不到 50%", "增加", "", "2024 上半年契約少於 100 份"),
                   ("Presale contracts", "Down 80% or more", "Down 50% to 80%", "Down less than 50%", "Up", "", "Fewer than 100 contracts in 2024 H1")),
}
FORMAT = {"price": lambda v: f"{v:,.0f}", "yield": lambda v: f"{v:.2f}%", "vol": lambda v: f"{v:+.0f}%"}


def district_table() -> dict[str, dict]:
    """One record per district that has any figure, keyed by town code."""
    out: dict[str, dict] = {}
    for r in dlatest.itertuples():
        out[CODE[(r.city, r.district)]] = {"c": r.city, "price": r.price / 1000 if ok(r.price) else None, "yield": r.gross_yield_pct if ok(r.gross_yield_pct) else None}
    for r in dchange.itertuples():
        out.setdefault(CODE[(r.city, r.district)], {"c": r.city, "price": None, "yield": None})["vol"] = r.volume_chg_pct
    return out


DIST = district_table()


def map_classes() -> tuple[dict[str, list[str]], dict[str, str]]:
    """The class names of every district, one per measure, and its hover text."""
    classes = {code: ["price-x", "yield-x", "vol-o"] for code, p in DISTRICTS.items() if p["city"] in SIX}   # no sale at all in the period
    tips = {code: district(code) for code in DISTRICTS}
    for code, d in DIST.items():
        cl, tip = [], []
        for m, spec in MEASURES.items():
            v = d.get(m)
            k = classify(v, spec.breaks)
            in_scope = d["c"] in SIX if m != "vol" else "vol" in d
            cl.append(f"{m}-{k}" if k is not None else (f"{m}-x" if in_scope else f"{m}-o"))
            if k is not None:
                tip.append(f"{t('NT$ thousand per ping', '每坪千元') if m == 'price' else spec.words[0]} {FORMAT[m](v)}")
        classes[code] = cl
        tips[code] += (t(": ", "：") + t("; ", "，").join(tip)) if tip else ""
    return classes, tips


def measure_buttons(name: str, keys: list[str]) -> str:
    return f'<div class="seg meas" role="radiogroup" aria-label="{t("Measure", "指標")}">' + "".join(
        f'<label><input type="radio" name="{name}" value="{k}"{" checked" if i == 0 else ""}><span>{MEASURES[k].words[0]}</span></label>' for i, k in enumerate(keys)) + "</div>"


def map_legends(keys: list[str]) -> str:
    out = ""
    for k in keys:
        _, *names, blank, outside = MEASURES[k].words
        items = "".join(f'<li><i style="--k:var({c})"></i>{n}</li>' for c, n in zip(MEASURES[k].colours, names, strict=True))
        items += f'<li><i style="--k:var(--data-none)"></i>{blank}</li>' if blank else ""
        out += f'<div class="leg {k}"><ul class="fig-legend">{items}<li><i style="--k:var(--data-out)"></i>{outside}</li></ul></div>'
    return out


def region_maps(label: str) -> str:
    """The seven markets in three frames at one scale: north, Taichung, south."""
    k = 0.315
    classes, tips = map_classes()
    frames = [(["Taipei", "New Taipei", "Taoyuan", "Hsinchu City", "Hsinchu County"], 0, 24, t("North", "北部")), (["Taichung"], 0, 366, city("Taichung")),
              (["Tainan", "Kaohsiung"], 382, 24, t("Tainan and Kaohsiung", "台南與高雄"))]
    out = ""
    for cities, x, y, name in frames:
        b = union_box(cities)
        out += f'<text class="pl-name" x="{x}" y="{y - 8}">{name}</text><g transform="translate({x - k * b[0]:.1f} {y - k * b[1]:.1f}) scale({k})">{district_paths(classes, cities, tips)}' + "".join(f'<path class="cb" d="{CITIES[c]["d"]}"/>' for c in cities) + "</g>"
    return f'<svg viewBox="0 0 712 530" role="img" aria-label="{esc(label)}">{out}</svg>'


# ── Contracts by market ─────────────────────────────────────
def quarterly_contracts() -> tuple[list[str], dict[str, list[float]]]:
    """Presale contracts per quarter against the 2024 H1 quarterly average (= 100), full quarters since the July 2021 filing reform."""
    m = monthly[(monthly["month"] >= "2021-07") & (monthly["month"] <= "2026-06")].copy()
    m["q"] = m["month"].str[:4] + "Q" + ((m["month"].str[5:7].astype(int) - 1) // 3 + 1).astype(str)
    p = m.pivot_table(index="q", columns="city", values="presale_n", aggfunc="sum")
    base = p.loc[["2024Q1", "2024Q2"]].mean()
    for c in EIGHT:
        assert round(2 * base[c]) == change.loc[c, "presale_n_2024h1"], f"{c}: monthly.csv and city_change.csv disagree on 2024 H1"
        assert round(p.loc[["2026Q1", "2026Q2"], c].sum()) == change.loc[c, "presale_n_2026h1"], f"{c}: monthly.csv and city_change.csv disagree on 2026 H1"
    return list(p.index), {c: list(100 * p[c] / base[c]) for c in EIGHT}


def multiples(qs: list[str], vol: dict[str, list[float]]) -> str:
    """Eight small line charts on one scale, one per market."""
    w, h, top, bottom, left, right = 168, 112, 8, 92, 28, 162
    hi = max(max(vol[c]) for c in EIGHT)
    out = ""
    for c in EIGHT:
        px = lambda i: left + i / (len(qs) - 1) * (right - left)                   # noqa: E731
        py = lambda v: bottom - v / hi * (bottom - top)                            # noqa: E731
        d = "M" + "L".join(f"{px(i):.1f} {py(v):.1f}" for i, v in enumerate(vol[c]))
        i7 = qs.index(MARK_QUARTER)
        g = "".join(f'<line class="gl" x1="{left}" x2="{right}" y1="{py(k):.1f}" y2="{py(k):.1f}"/><text class="ax" x="{left - 4}" y="{py(k) + 4:.1f}" text-anchor="end">{k}</text>' for k in (0, 100, 200) if k <= hi)
        out += f'<div><h4>{city(c)}</h4><svg viewBox="0 0 {w} {h}" role="img" aria-label="{t(f"Presale contracts, {c}", f"{ZH[c]}預售屋契約數")}">{g}<line class="mk" x1="{px(i7):.1f}" x2="{px(i7):.1f}" y1="{top}" y2="{bottom}"/><path class="s d1" d="{d}"/><circle class="e d1" cx="{px(len(qs) - 1):.1f}" cy="{py(vol[c][-1]):.1f}" r="2.8"/><text class="ax" x="{left}" y="{h - 4}">2021</text><text class="ax" x="{right}" y="{h - 4}" text-anchor="end">2026</text></svg></div>'
    return f'<div class="multi">{out}</div>'


# ── Small figures: one per study, 320 x 200 ─────────────────
# The classes m-* give each part its movement when the figure plays (style.css, atlas.js).
def thumb_volume() -> str:
    """Contracts and prices leave the same zero line: contracts to the left, prices barely to the right."""
    left, right, top, rh = t(114, 54), t(314, 306), 8, 20
    lo, hi = -100, 20
    px = lambda v: left + (v - lo) / (hi - lo) * (right - left)                  # noqa: E731
    zero = px(0)
    b = f'<line class="rf0" x1="{zero:.1f}" x2="{zero:.1f}" y1="4" y2="{top + rh * 8}"/>'
    for i, c in enumerate(EIGHT):
        y, v, pr = top + rh * i + rh / 2, px(change.loc[c, "presale_volume_chg_pct"]), px(change.loc[c, "presale_index_chg_pct"])
        b += (f'<g style="--i:{i}"><text class="t-label" x="{left - 8}" y="{y + 4}" text-anchor="end">{city(c)}</text>'
              f'<line class="cn m-stretch" style="--at:{zero:.1f}px" x1="{v:.1f}" x2="{pr:.1f}" y1="{y}" y2="{y}"/>'
              f'<circle class="neg m-move" style="--dx:{zero - v:.1f}px" cx="{v:.1f}" cy="{y}" r="4.5"/><circle class="pos m-move" style="--dx:{zero - pr:.1f}px" cx="{pr:.1f}" cy="{y}" r="4.5"/></g>')
    return b + f'<text class="t-note" x="{t(8, px(-100)):.1f}" y="192">{t("Contracts (rust)", "契約量（赭）")}</text><text class="t-note" x="{right}" y="192" text-anchor="end">{t("Price index (navy)", "價格指數（藍）")}</text>'


def thumb_lines(sets: list[tuple[list[float], str, str]], note: str, right: int) -> str:
    """Lines drawn from left to right, a dot at the pen."""
    left, top, bottom = 8, 14, 166
    hi = max(v for s, *_ in sets for v in s if ok(v))
    b = f'<line class="gl" x1="{left}" x2="{right}" y1="{bottom}" y2="{bottom}"/>'
    for s, key, name in sets:
        pts = [(left + j / (len(s) - 1) * (right - left), bottom - v / hi * (bottom - top)) for j, v in enumerate(s) if ok(v)]
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        b += f'<path class="s {key} m-draw" pathLength="1" d="{d}"/><circle class="e {key} m-pen" cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="3.4"/><text class="lb {key} m-fade" style="--i:16" x="{right + 6}" y="{pts[-1][1] + 4:.1f}">{name}</text>'
    return b + f'<text class="t-note" x="{left}" y="190">{note}</text>'


def thumb_ceiling() -> str:
    a, z = share10.index[0], share10.index[-1]
    return thumb_lines([(list(share10["Seven markets"]), "d1", t("Seven", "七大市場")), (list(share10["Taipei"]), "d3", city("Taipei"))],
                       t(f"Share of sales up to NT$10 million, {a} to {z}", f"總價千萬元以下占比，{a} 至 {z}"), 262)


def thumb_cancel() -> str:
    """Each quarter's rate rises from the axis in the order the contracts were signed."""
    v = km_vint.drop("All").dropna(subset=["cum_180d_pct"])
    left, right, top, bottom = 34, 310, 14, 154
    hi = (v["cum_180d_pct"] + 1.96 * v["se_180d_pct"]).max()
    py = lambda y: bottom - y / hi * (bottom - top)                               # noqa: E731
    b = "".join(f'<line class="gl" x1="{left}" x2="{right}" y1="{py(k):.1f}" y2="{py(k):.1f}"/><text class="ax" x="{left - 6}" y="{py(k) + 4:.1f}" text-anchor="end">{k:g}%</text>' for k in (0, 0.5, 1))
    for i, r in enumerate(v.itertuples()):
        x, y, e = left + (i + 0.5) / len(v) * (right - left), py(r.cum_180d_pct), 1.96 * r.se_180d_pct
        b += (f'<g style="--i:{i * 3}"><line class="wh d1 m-late" x1="{x:.1f}" x2="{x:.1f}" y1="{py(r.cum_180d_pct - e):.1f}" y2="{py(r.cum_180d_pct + e):.1f}"/>'
              f'<circle class="e d1 m-move" style="--dy:{bottom - y:.1f}px" cx="{x:.1f}" cy="{y:.1f}" r="5"/><text class="ax" x="{x:.1f}" y="{bottom + 16}" text-anchor="middle">{qname(r.Index)}</text></g>')
    return b + f'<text class="t-note" x="{left}" y="192">{t("Cancelled within 180 days, by quarter signed", "簽約 180 天內解約率，依簽約季")}</text>'


def thumb_stocks() -> str:
    m = stocks[(stocks["month"] >= "2018-01") & (stocks["month"] <= "2026-06-30")]
    base = m[m["month"].str.startswith("2019")]
    a, b = (list(100 * m[c] / base[c].mean()) for c in ("taiex", "sale"))
    return thumb_lines([(a, "d3", t("TAIEX", "加權指數")), (b, "d1", t("Homes", "中古屋"))], t("2019 average = 100; homes are the number sold", "2019 年平均 = 100，中古屋為買賣量"), 262)


def thumb_prices() -> str:
    """A table of price rises, filled in year by year."""
    pv = cyear.pivot(index="city", columns="year", values="existing_vs_2019_pct").loc[SIX]
    left, top, ch = t(76, 44), 20, 24
    years = [y for y in pv.columns if y > 2019]
    cw = (310 - left) / len(years)
    b = "".join(f'<text class="ax" x="{left + (j + 0.5) * cw:.1f}" y="13" text-anchor="middle">{y}</text>' for j, y in enumerate(years))
    for i, c in enumerate(SIX):
        b += f'<text class="t-label" x="{left - 8}" y="{top + i * ch + 16}" text-anchor="end">{city(c)}</text>'
        for j, y in enumerate(years):
            k = classify(pv.loc[c, y], (10, 25, 40, 55))
            b += f'<g class="m-fade" style="--i:{3 * j + i * 0.5:g}"><rect class="k{k + 1}" x="{left + j * cw + 1:.1f}" y="{top + i * ch + 1}" width="{cw - 2:.1f}" height="{ch - 2}"/><text class="t-cell cell-{k}" x="{left + (j + 0.5) * cw:.1f}" y="{top + i * ch + 16}" text-anchor="middle">{pv.loc[c, y]:+.0f}</text></g>'
    return b + f'<text class="t-note" x="{t(8, left)}" y="190">{t("Price per ping against 2019, %", "每坪單價較 2019 年的漲幅，%")}</text>'


def thumb_svg(body: str, label: str) -> str:
    return f'<svg viewBox="0 0 320 200" role="img" aria-label="{esc(label)}" data-play>{body}</svg>'


# ── The studies, as the band, the list and their own pages name them ─
@dataclass(frozen=True)
class Study:
    slug: str                        # the address in both languages; does not change once published
    folder: str
    date: str
    title: str
    alt: str                         # the title in the other language
    summary: str                     # the result in one or two sentences, computed from the tables
    note: str                        # one line for the band
    thumb: str
    label: str                       # what the small figure shows

    @property
    def path(self) -> str:
        return f"studies/{self.slug}/"


def studies() -> list[Study]:
    """Every study, newest first, in the language being built.

    One a week on Sunday; more in the same week take the Saturday, then the Friday. A study is dated after its
    last data file was written, after every rule it mentions, and after every study it links to.
    """
    assert RISE.min() > 0, "the summary says prices rose in every market"
    assert (yield_.loc[2026, SIX] < yield_.loc[2023, SIX]).all(), "the summary says yields fell in every city"
    kh = km_city.loc["Kaohsiung", "cum_180d_pct"] / km_city.loc["All", "cum_180d_pct"]
    assert kh > 2, "the summary says more than twice"
    q1, q5 = km_vint.loc["2024Q1", "cum_180d_pct"], km_vint.loc["2025Q1", "cum_180d_pct"]
    last = share10.index[-1]
    s0, s1 = share10.loc[2013, "Seven markets"], share10.loc[last, "Seven markets"]
    up = cyear[cyear["year"] == 2026].set_index("city")["existing_vs_2019_pct"].sort_values(ascending=False)
    first, second = up.index[:2]
    seven = -read(STOCKS, "level_model.csv").set_index(["series", "term"]).loc[("sale", "seventh"), "pct_effect"]
    lo, hi, fall = f"{RISE.min():.0f}", f"{RISE.max():.0f}", f"{FALL_PRE:.0f}"
    rows = [
        ("volume-falls-first", VOLUME, "2026-12-20", "Volume falls first", "量先崩、價未動",
         t(f"After the seventh round of credit controls in 2024, presale contracts in the seven markets fell by {fall}%; quality-adjusted prices did not fall, and rose {lo}% to {hi}% by market.",
           f"2024 年第七波信用管制後，七大市場的預售屋契約量減少 {fall}%；品質調整後的價格沒有下跌，各市場還上漲 {lo}% 到 {hi}%。"),
         t(f"Presale contracts down {fall}%, prices up {lo}% to {hi}%", f"預售屋契約減少 {fall}%，價格上漲 {lo}% 到 {hi}%"),
         thumb_volume(), t("Change in presale contracts and in the price index by market", "各市場預售屋契約量與價格指數的變化")),
        ("the-ten-million-ceiling", CEILING, "2026-12-19", "The NT$10 million ceiling", "千萬天花板",
         t(f"Homes priced at NT$10 million or less fell from {s0:.0f}% of transactions in 2013 to {s1:.0f}% in {last}. Prices do not bunch at NT$10 million; they bunch just below the high-priced-home line.",
           f"總價 1,000 萬元以下的交易占比，從 2013 年的 {s0:.0f}% 降到 {last} 年的 {s1:.0f}%；價格沒有聚集在千萬，而是聚集在高價住宅門檻正下方。"),
         t(f"Sales up to NT$10 million, from {s0:.0f}% to {s1:.0f}%", f"總價 1,000 萬元以下占比，從 {s0:.0f}% 降到 {s1:.0f}%"),
         thumb_ceiling(), t("Share of transactions priced at NT$10 million or less", "總價 1,000 萬元以下的交易占比")),
        ("the-cancellation-cohorts", CANCEL, "2026-12-13", "The cancellation cohorts", "解約世代",
         t("Presale contracts signed later are cancelled sooner. Kaohsiung's rate is more than twice that of the seven markets together, and New Taipei's is the lowest.",
           "越晚簽約的預售屋契約解約越快；高雄的解約率是七大市場整體的兩倍以上，新北最低。"),
         t(f"Cancelled within 180 days, from {q1:.2f}% to {q5:.2f}%", f"180 天內解約率，從 {q1:.2f}% 升到 {q5:.2f}%"),
         thumb_cancel(), t("Share cancelled within 180 days by quarter of signing", "各簽約季的 180 天內解約率")),
        ("stocks-up-homes-down", STOCKS, "2026-12-12", "Stocks up, homes down?", "股強房弱",
         t(f"Since 2013, more homes have changed hands after good years for stocks. The two have parted since 2025; with stock returns held fixed, existing-home sales under the seventh round of credit controls are {seven:.0f}% lower.",
           f"2013 年以來，股市報酬較高時房市交易量也較高，2025 年起兩者背離；控制股市後，第七波信用管制期間的中古屋買賣低 {seven:.0f}%。"),
         t("The TAIEX and home sales part ways from 2025", "2025 年起，加權指數與房市交易量背離"),
         thumb_stocks(), t("The TAIEX and existing-home sales", "加權指數與中古屋買賣量")),
        ("prices-rents-and-yields", PRICES, "2026-12-11", "Prices, rents and yields", "六都房價、租金與租金收益率",
         t(f"From 2019 to the first half of 2026, {first} and {second} rose most among the six municipalities. Rents rose less than prices, and gross yields fell in every city.",
           f"2019 年到 2026 年上半年，六都中古屋單價以{ZH[first]}、{ZH[second]}漲幅最大；租金漲幅落後房價，每個城市的毛租金收益率都下降。"),
         t(f"{first} and {second} rose most, by {up.iloc[0]:.0f}% and {up.iloc[1]:.0f}%", f"{ZH[first]}、{ZH[second]}漲幅最大，分別為 {up.iloc[0]:.0f}% 與 {up.iloc[1]:.0f}%"),
         thumb_prices(), t("Price per ping of the six municipalities against 2019", "六都每坪單價較 2019 年的漲幅")),
    ]
    out = [Study(slug, folder, date, *((zh, en) if now() == "zh" else (en, zh)), summary, note, thumb, label) for slug, folder, date, en, zh, summary, note, thumb, label in rows]
    return sorted(out, key=lambda s: s.date, reverse=True)


# ── Styles that depend on the lists above ───────────────────
def css(source: str) -> str:
    """style.css with one rule per market (pick one line) and per map measure."""
    pick = ""
    for k in (KEY[c] for c in SIX):
        on = f".pick-all:has(.pick input[value='{k}']:checked)"
        pick += f"{on} :is(.s, .e, .wh).{k} {{ --c: var(--{k}); }} {on} .s.{k} {{ stroke-width: 2.6; }} {on} :is(.lb, .ld).{k} {{ opacity: 1; }}\n"
    maps = ""
    for m, spec in MEASURES.items():
        scopes = [f".mapset:has(.meas input[value='{m}']:checked)"] + ([".fixed-vol"] if m == "vol" else [])
        rule = lambda tail, body, scopes=scopes: ", ".join(f"{s} {tail}" for s in scopes) + f" {{ {body} }}\n"   # noqa: E731
        maps += "".join(rule(f".{m}-{i}", f"fill: var({c});") for i, c in enumerate(spec.colours)) + rule(f".{m}-x", "fill: var(--data-none);") + rule(f".leg.{m}", "display: block;")
    assert "PICKRULES" in source and "MAPRULES" in source
    return source.replace("PICKRULES", pick).replace("MAPRULES", maps)


