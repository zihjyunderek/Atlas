# ruff: noqa: E501  (HTML and SVG templates read best as whole lines)
"""Build the Atlas web pages from the studies' own tables.

Run from the repository root after the studies:

    uv run python web/build.py

Writes a small static site into web/:

    index.html                     Home: the price trend and the latest studies
    studies/index.html             Every study, newest first
    studies/<slug>/index.html      One article per study, contents in the left rail
    sitemap.xml                    For search engines (docs/google_seo.md)

Every number and chart comes from `studies/*/data/*.csv`; nothing is typed in by hand
except the words around them. The pages are static (inline SVG, no script), use the
typefaces and colours of zihjyunderek.github.io (fonts in web/fonts/, SIL OFL), and are
published by the GitHub Pages workflow (.github/workflows/pages.yml).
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
    for t in ticks:
        out.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{RULE}"/>'
                   f'<text x="{pad_l - 8}" y="{Y(t):.1f}" text-anchor="end" dominant-baseline="middle" class="ax">{esc(fmt(t))}</text>')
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
        out.append(f'<text x="{pad_l + i * bw:.1f}" y="{h - 8}" text-anchor="middle" class="ax">{"0" if d == 0 else f"{d / 1e6:+.0f}M"}</text>')
    out.append(f'<text x="{x0 + 6:.1f}" y="{pad_t + 10}" class="ax">the line</text></svg>')
    return "".join(out)


def fig(title: str, body: str, source: str = "") -> str:
    src = f'<p class="fig-source">{source}</p>' if source else ""
    return f'<figure class="fig"><figcaption class="fig-title">{esc(title)}</figcaption><div class="fig-body">{body}</div>{src}</figure>'


def pair(a: str, b: str) -> str:
    """Two figures one above the other, each at full width (side by side the text gets too small)."""
    return a + b


def methods(folder: str) -> str:
    return f'<p>The full method, every table and the code that rebuilds them are in the study folder on GitHub: <a href="{TREE}/{folder}">{esc(folder)}</a>.</p>'


# ── Studies ─────────────────────────────────────────────────
@dataclass
class Study:
    slug: str
    folder: str
    date: str
    title: str
    zh: str
    summary: str
    lede: str
    sections: list[tuple[str, str, str]] = field(default_factory=list)   # (id, heading, html)
    series: str = "The credit squeeze"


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
    p = c.loc[CITY_ORDER, "presale_index_chg_pct"]
    rows = [(k, c.loc[k, "presale_volume_chg_pct"], None, DOWN) for k in CITY_ORDER]
    rows_p = [(k, c.loc[k, "presale_index_chg_pct"], None, UP) for k in CITY_ORDER]
    five = ["Taipei", "New Taipei", "Taoyuan", "Taichung", "Kaohsiung"]
    cols = [ACCENT, "#6F93CB", "#2F8F83", RUST, "#7E3A14"]
    return Study(
        "volume-falls-first", s, "2026-12-15", "Volume falls first", "量先崩、價未動",
        "Presale contracts in the seven big markets fell by three quarters after the 2024 credit controls, while quality-adjusted prices held.",
        "After the August 2024 moral suasion on bank property lending and the seventh round of credit controls in September 2024, presale contracts in the seven markets fell by three quarters. Prices did not follow: compared with itself, the same building kept its price, and in every market a little more.",
        [("contracts", "Contracts fell by three quarters",
          f"<p>From the first half of 2024 to the first half of 2026, presale contracts in the seven markets fell by {-allm['presale_volume_chg_pct']:.0f}% and existing-home sales by {-allm['sale_volume_chg_pct']:.0f}%. The fall came in every market, and it came after the seventh round, not before it.</p>"
          + fig("Presale contracts signed per month, seven markets", line_chart(list(tot.index), [{"name": "Presale contracts", "values": list(tot["presale_n"]), "color": ACCENT}], ymin=0, marks=[("2024-09", "7th round")]),
                "Contracts are filed within 30 days since the July 2021 reform; the series starts there. Actual price registration, Ministry of the Interior.")
          + fig("Change in presale contracts by market, 2024 H1 to 2026 H1", bars(rows, fmt=lambda v: f"{v:+.0f}%", w=740, label_w=160))),
         ("prices", "Prices held",
          f"<p>Comparing each building with itself (project fixed effects), quality-adjusted presale prices moved between {p.min():+.1f}% and {p.max():+.1f}% by market over the same period. The raw median price per ping says less, because the mix of projects on sale changed as launches were deferred.</p>"
          + fig("Change in the quality-adjusted presale price by market, 2024 H1 to 2026 H1", bars(rows_p, fmt=lambda v: f"{v:+.1f}%", w=740, label_w=160))
          + fig("Quality-adjusted presale price index (project fixed effects), 2024 H1 = 100",
                line_chart(list(pre.index), [{"name": k, "values": list(pre[k]), "color": col, "width": 1.6} for k, col in zip(five, cols, strict=True)], fmt=lambda v: f"{v:.0f}", refs=[(100, "2024 H1")]))),
         ("reading", "Reading",
          "<p>Credit constraints cut the number of buyers who can transact; sellers who need not sell hold their prices (Stein, 1995; Genesove and Mayer, 2001). In presale the seller is a developer on a schedule, so prices stop rising before they fall, and the adjustment shows up first in volume, deferred launches and cancellations.</p>"),
         ("method", "Method and data", methods(s))])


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
    short = {"P0": "before youth loan", "P1": "youth loan, LTV 40%", "P2": "LTV 30%"}
    rows = [(f"Line: {short[p[:2]]}", lux.loc[p, "excess_bins"], lux.loc[p, "excess_se"], ACCENT) for p in lux.index]
    rows += [(f"NT$10M: {short[p[:2]].split(',')[0]}", ten.loc[p, "excess_bins"], ten.loc[p, "excess_se"], GREY) for p in ten.index]
    return Study(
        "the-ten-million-ceiling", s, "2026-12-15", "The NT$10 million ceiling", "千萬天花板",
        "What the youth home loan's NT$10 million still buys, and why prices bunch below the high-priced-home line instead.",
        "The youth home loan of August 2023 lends up to NT$10 million. The slice of the market that sum can buy keeps shrinking, and prices do not bunch at it. They do bunch, sharply, below the high-priced-home line, where the loan-to-value cap drops to 30%.",
        [("shrinking", "A shrinking slice",
          f"<p>In the seven markets the share of transactions priced at NT$10 million or less went from {100 * tot.loc[2013, 'share_le_10m']:.0f}% in 2013 to {100 * tot.loc[last, 'share_le_10m']:.0f}% in {last}; in Taipei from {100 * tp.loc[2013, 'share_le_10m']:.0f}% to {100 * tp.loc[last, 'share_le_10m']:.0f}%.</p>"
          + fig("Share of transactions priced at NT$10 million or less, %", line_chart(years, [
              {"name": "Up to NT$10M, seven markets", "values": list(100 * tot["share_le_10m"]), "color": ACCENT},
              {"name": "Up to NT$12.5M, seven markets", "values": list(100 * tot["share_le_12_5m"]), "color": "#6F93CB", "dash": "4 3"},
              {"name": "Up to NT$10M, Taipei", "values": list(100 * tp["share_le_10m"]), "color": RUST}], fmt=lambda v: f"{v:.0f}%", ymin=0),
              "NT$12.5 million is the price the youth loan finances in full at 80% loan to value.")),
         ("bunching", "Bunching at the line",
          f"<p>Since 20 September 2024 the excess mass just below each market's high-priced line is {lux['excess_bins'].iloc[-1]:.1f} bins of NT$200,000 (standard error {lux['excess_se'].iloc[-1]:.1f}). At NT$10 million there is none to speak of in any period.</p>"
          + pair(fig("Transactions per NT$200,000 around each market's high-priced line, 2024-09-20 to 2026-07", histogram(h2)),
                 fig("Excess mass below the threshold, in bins (95% interval)", bars(rows, fmt=lambda v: f"{0 if abs(v) < 0.05 else v:.1f}", label_w=190)))),
         ("reading", "Reading",
          "<p>The youth loan caps the loan, not the price, so it leaves no mark in the price distribution; the binding constraint is how far prices have moved above it. The high-priced line is a notch, like the tax notches of Best and Kleven (2018): buyers and sellers give up NT$2.4 to 3.3 million of price range to stay under it.</p>"),
         ("method", "Method and data", methods(s))])


def study_cancellations() -> Study:
    s = "2026-12_Presale-Cancellations"
    v = read(s, "km_by_vintage.csv").dropna(subset=["cum_180d_pct"])
    v = v[v["vintage"] != "All"]
    vv = v.set_index("vintage")
    pm = read(s, "km_by_project_move.csv").set_index("project_move")
    city = read(s, "km_by_city.csv").set_index("city")
    rows = [(r.vintage, r.cum_180d_pct, r.se_180d_pct, ACCENT) for r in v.itertuples()]
    rows_m = [(k, pm.loc[k, "cum_180d_pct"], pm.loc[k, "se_180d_pct"], c) for k, c in
              (("later prices lower", DOWN), ("later prices flat", GREY), ("later prices higher", UP))]
    rows_c = [(k, city.loc[k, "cum_180d_pct"], city.loc[k, "se_180d_pct"], ACCENT) for k in CITY_ORDER]
    assert city.loc["Kaohsiung", "cum_180d_pct"] > 2 * city.loc["All", "cum_180d_pct"], "the text says more than twice"
    ratio = pm.loc["later prices lower", "cum_180d_pct"] / pm.loc["later prices higher", "cum_180d_pct"]
    return Study(
        "the-cancellation-cohorts", s, "2026-12-15", "The cancellation cohorts", "解約世代",
        "A survival analysis of every presale contract signed since July 2023: later vintages, and underwater projects, cancel faster.",
        "Every presale contract signed since July 2023 is followed until the publisher last rewrote its file. Later vintages cancel faster, and contracts whose project later sold for less cancel three times as often.",
        [("vintages", "Later vintages cancel faster",
          f"<p>Of the contracts signed in the first quarter of 2024, {vv.loc['2024Q1', 'cum_180d_pct']:.2f}% were cancelled within 180 days; of those signed a year later, {vv.loc['2025Q1', 'cum_180d_pct']:.2f}%.</p>"
          + fig("Cancelled within 180 days of signing, by quarter of signing, % (95% interval)", bars(rows, fmt=lambda x: f"{x:.2f}%", w=740, label_w=120))),
         ("underwater", "Underwater projects",
          f"<p>Contracts in projects whose later contracts were priced lower cancel {ratio:.1f} times as often as those in projects priced higher later. By market, Kaohsiung stands out at {city.loc['Kaohsiung', 'cum_180d_pct']:.2f}%, more than twice the rate of all seven markets together ({city.loc['All', 'cum_180d_pct']:.2f}%).</p>"
          + pair(fig("By how the project's later contracts were priced", bars(rows_m, fmt=lambda x: f"{x:.2f}%")),
                 fig("By market", bars(rows_c, fmt=lambda x: f"{x:.2f}%")))),
         ("reading", "Reading",
          "<p>Kaplan–Meier estimates with censoring at each file's last writing less the 30-day reporting window: a lower bound that rises as the files catch up, with the wave of deliveries from 2026 still ahead. The pattern fits negative-equity cancellation, the presale form of strategic default (Guiso, Sapienza and Zingales, 2013).</p>"),
         ("method", "Method and data", methods(s))])


def study_stocks() -> Study:
    s = "2026-12_Stocks-and-Housing"
    m = read(s, "monthly.csv")
    m = m[(m["month"] >= "2018-01") & (m["month"] <= "2026-06")]
    lv = read(s, "level_model.csv")
    base = m[m["month"].str.startswith("2019")]
    norm = lambda col: list(100 * m[col] / base[col].mean())                     # noqa: E731
    rows = []
    for series, label in (("sale", "Existing sales"), ("presale", "Presale contracts")):
        g = lv[lv["series"] == series].set_index("term")
        rows += [(f"{label}: 7th round", g.loc["seventh", "pct_effect"], None, DOWN),
                 (f"{label}: youth loan", g.loc["youth", "pct_effect"], None, GREY)]
    g = lv[lv["series"] == "sale"].set_index("term")
    pre7 = lv[(lv["series"] == "presale") & (lv["term"] == "seventh")]["pct_effect"].iloc[0]
    return Study(
        "stocks-up-homes-down", s, "2026-12-15", "Stocks up, homes down?", "股強房弱",
        "The TAIEX doubled while housing volume fell. Stocks and housing usually rise together; what held housing down was credit.",
        "In 2025 and 2026 the TAIEX more than doubled while housing volume fell. The history says stocks and housing rise together; what held housing down was credit, not a pull of money into stocks.",
        [("together", "Stocks and homes move together",
          f"<p>Over the sample, a year in which the TAIEX rose 10% went with {100 * (math.exp(0.1 * g.loc['ret_12m', 'coef']) - 1):.1f}% more existing-home sales (t = {g.loc['ret_12m', 't']:.1f}). The divergence of 2025 and 2026 is the exception, not the rule.</p>"
          + fig("TAIEX and existing-home sales, 2019 average = 100", line_chart(list(m["month"].str[:7]), [
              {"name": "TAIEX", "values": norm("taiex"), "color": RUST},
              {"name": "Existing-home sales", "values": norm("sale"), "color": ACCENT}], fmt=lambda v: f"{v:.0f}", ymin=0, marks=[("2024-09", "7th round")]))),
         ("credit", "Credit, not stocks",
          f"<p>Holding the stock market fixed, the seventh round goes with {g.loc['seventh', 'pct_effect']:+.0f}% existing-home sales and {pre7:+.0f}% presale contracts against the rest of the sample.</p>"
          + fig("Volume against the rest of the sample, stock market held fixed, %", bars(rows, fmt=lambda v: f"{v:+.0f}%", w=740, label_w=230))),
         ("reading", "Reading",
          "<p>Log volume on the past-year TAIEX return, policy periods, month dummies and a trend, Newey–West errors; local projections (Jordà, 2005) give the same sign at every horizon. The central bank's policy rate stayed at 2% throughout: the tightening in these data is the quantity of credit, and a rate rise would be a new channel.</p>"),
         ("method", "Method and data", methods(s))])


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
    yrows = []
    for k in SIX:
        yrows += [(f"{k} 2023", y23.loc[k, "gross_yield_pct"], None, "#A9BDDB"), (f"{k} 2026", y26.loc[k, "gross_yield_pct"], None, ACCENT)]
    return Study(
        "prices-rents-and-yields", s, "2026-12-14", "Prices, rents and yields", "六都房價、租金與租金收益率",
        "How far home prices have moved in the six municipalities since 2019, and what rents, presale contracts and building age add.",
        f"How far have home prices moved in Taipei, New Taipei, Taoyuan, Taichung, Tainan and Kaohsiung since 2019? This study reads {int(rec.loc['sales', 'value']):,} existing sales, {int(rec.loc['presale', 'value']):,} presale contracts and {int(rec.loc['rents', 'value']):,} whole-unit leases from 31 quarterly releases of the actual price registration.",
        [("prices", "The south rose most",
          f"<p>From 2019 to the first half of 2026 the median price per ping of existing homes rose {y26.loc['Tainan', 'existing_vs_2019_pct']:.0f}% in Tainan, {y26.loc['Kaohsiung', 'existing_vs_2019_pct']:.0f}% in Kaohsiung and {y26.loc['Taipei', 'existing_vs_2019_pct']:.0f}% in Taipei.</p>"
          + fig("Median price per ping of existing homes by quarter, NT$ thousand", line_chart(list(pv.index), [
              {"name": k, "values": list(pv[k]), "color": SIX_COL[k]} for k in SIX], fmt=lambda v: f"{v / 1000:,.0f}"))
          + fig("Change in the median price per ping, 2019 to 2026 H1", bars([(k, y26.loc[k, "existing_vs_2019_pct"], None, ACCENT) for k in order], fmt=lambda v: f"{v:+.0f}%", w=740, label_w=120))),
         ("rents", "Rents lag prices",
          f"<p>Gross yields, twelve months of median rent over the median price per ping, fell in every city from 2023 to 2026: Taipei from {y23.loc['Taipei', 'gross_yield_pct']:.2f}% to {y26.loc['Taipei', 'gross_yield_pct']:.2f}%, Taichung from {y23.loc['Taichung', 'gross_yield_pct']:.2f}% to {y26.loc['Taichung', 'gross_yield_pct']:.2f}%. They are ratios of medians, before costs and vacancy.</p>"
          + fig("Gross rental yield, 2023 and 2026 H1, %", bars(yrows, fmt=lambda v: f"{v:.2f}%", w=740, label_w=150))),
         ("presale", "Presale and building age",
          "<p>Over the last four quarters a presale contract cost more per ping than an existing home up to five years old in every city, most of all in Taichung; homes 30 to 40 years old sold a third or more below the newest.</p>"
          + pair(fig("Presale premium over existing homes up to five years old", bars([(k, pp.loc[k, "presale_premium_pct"], None, ACCENT) for k in SIX], fmt=lambda v: f"{v:+.0f}%", label_w=120)),
                 fig("Homes 30 to 40 years old against the newest", bars([(k, a40.loc[k, "vs_newest_pct"], None, RUST) for k in SIX], fmt=lambda v: f"{v:+.0f}%", label_w=120)))),
         ("method", "Method and data", methods(s))],
        series="Prices and rents")


# ── Page frame ──────────────────────────────────────────────
CSS = """
@font-face{font-family:'Source Serif 4 Variable';font-weight:200 900;font-display:swap;src:url(ROOT/fonts/source-serif-4-latin-opsz-normal.woff2) format('woff2-variations')}
@font-face{font-family:'JetBrains Mono Variable';font-weight:100 800;font-display:swap;src:url(ROOT/fonts/jetbrains-mono-latin-wght-normal.woff2) format('woff2-variations')}
:root{--bg:#FBFBF9;--raised:#fff;--ink:#15202E;--ink2:#3F4958;--ink3:#5F6775;--rule:#DDE1E6;--rule2:#C9CED6;--accent:#1D3557;--accent-h:#2A4A7F;--soft:rgba(29,53,87,.07);
--serif:'Source Serif 4 Variable',Georgia,'Noto Serif TC','Songti TC','PMingLiU',serif;--mono:'JetBrains Mono Variable',ui-monospace,monospace;
--fs-page:clamp(1.75rem,3.6vw,2.125rem);--fs-section:1.3125rem;--fs-item:1.0625rem;--fs-meta:.875rem;--rail:15rem;--gutter:clamp(1.5rem,4vw,3.5rem)}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;color:var(--ink);font:1rem/1.75 var(--serif);font-optical-sizing:auto;font-variant-numeric:lining-nums tabular-nums;background:var(--bg) radial-gradient(circle,#E3E5E8 1px,transparent 1px);background-size:28px 28px}
h1,h2,h3{font-weight:600;line-height:1.2;margin:0}p{margin:0}
a{color:var(--accent);text-decoration:underline;text-underline-offset:.18em;text-decoration-thickness:1px}a:hover{color:var(--accent-h)}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:2px}code{font-family:var(--mono);font-size:.82em}
.wrap{max-width:68rem;margin-inline:auto;padding-inline:clamp(1.25rem,4vw,2.5rem)}main{display:block;padding-bottom:clamp(4rem,9vw,6rem)}
.justify,.prose p,.study p.sum,.lead{text-align:justify;text-justify:inter-word;hyphens:auto}
@media(max-width:560px){.justify,.prose p,.study p.sum,.lead{text-align:left}}
.site-header{background:color-mix(in srgb,var(--bg) 94%,transparent);border-bottom:1px solid var(--rule)}
.site-header .wrap{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem 1.5rem;min-height:4rem;padding-block:.75rem}
.brand{font-weight:600;color:var(--ink);text-decoration:none}.brand:hover{color:var(--accent)}
.site-nav{display:flex;flex-wrap:wrap;gap:.25rem 1.5rem;font-size:var(--fs-meta)}.site-nav a{color:var(--ink2);text-decoration:none;padding-block:.3rem}.site-nav a:hover{color:var(--accent)}
.site-nav a[aria-current=page]{color:var(--accent);box-shadow:inset 0 -2px 0 var(--accent)}.site-nav .me{margin-left:.75rem;padding-left:1.5rem;border-left:1px solid var(--rule)}
.site-footer{border-top:1px solid var(--rule);background:var(--raised)}.site-footer .wrap{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.5rem 1.5rem;padding-block:1.75rem 2.25rem;font-size:var(--fs-meta);color:var(--ink3)}
.btn{display:inline-block;font-size:var(--fs-meta);font-weight:600;line-height:1.4;padding:.6rem 1.15rem;border:1px solid var(--accent);border-radius:4px;background:var(--accent);color:#fff;text-decoration:none;transition:background .14s,border-color .14s,color .14s}
.btn:hover{background:var(--accent-h);border-color:var(--accent-h);color:#fff}.btn.ghost{background:var(--raised);color:var(--ink);border-color:var(--rule2)}.btn.ghost:hover{border-color:var(--accent);color:var(--accent);background:var(--soft)}
.actions{display:flex;flex-wrap:wrap;gap:.75rem;margin-top:2.25rem}
.page-head{padding-top:clamp(2.5rem,6vw,4rem)}.page-head h1,.article h1{font-size:var(--fs-page);letter-spacing:-.015em}.zh{display:block;font-size:var(--fs-section);font-weight:500;color:var(--ink3);margin-top:.55rem;letter-spacing:0}
.lead{margin-top:1.1rem;font-size:var(--fs-item);color:var(--ink2);line-height:1.65;max-width:46rem}.facts-line{margin-top:1.1rem;font-size:var(--fs-meta);color:var(--ink3)}.facts-line .area{color:var(--accent);font-weight:600}
.block{margin-top:clamp(2.75rem,6vw,3.75rem);padding-top:1.75rem;border-top:1px solid var(--rule)}.block-head{display:flex;align-items:baseline;justify-content:space-between;gap:1rem;margin-bottom:1.25rem}
.block-head h2{font-size:var(--fs-section);letter-spacing:-.01em}.block-head .note{font-size:var(--fs-meta);color:var(--ink3)}.intro{color:var(--ink2)}
.home-grid{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:clamp(2rem,5vw,4rem)}
.studies{list-style:none;margin:0;padding:0;border-top:1px solid var(--rule)}.study{border-bottom:1px solid var(--rule)}
.study a.row{display:grid;grid-template-columns:6.5rem minmax(0,1fr) auto;gap:.25rem 1.5rem;align-items:baseline;padding:1.1rem .25rem;text-decoration:none;color:inherit;transition:background .14s}
.study a.row:hover{background:var(--soft)}.study a.row:hover h3{color:var(--accent)}
.study time{font-size:var(--fs-meta);color:var(--ink3)}.study h3{font-size:var(--fs-item);color:var(--ink)}.study h3 .zhs{font-weight:500;color:var(--ink3);margin-left:.5rem}
.study p.sum{grid-column:2;color:var(--ink2);margin-top:.3rem;font-size:.95rem;line-height:1.6}.study .tag{grid-column:2;font-size:var(--fs-meta);color:var(--accent)}.study .go{grid-row:1;grid-column:3;color:var(--ink3)}
.compact .study a.row{grid-template-columns:minmax(0,1fr);padding:1rem .25rem}.compact .study time{display:block;margin-bottom:.15rem}.compact .study p.sum,.compact .study .tag{grid-column:1}.compact .study .go{display:none}
.rail{display:grid;grid-template-columns:var(--rail) minmax(0,1fr);column-gap:var(--gutter)}.rail-main{min-width:0;grid-column:2}
.article{padding-top:clamp(2.5rem,6vw,4rem)}.article .breadcrumb{grid-row:1;font-size:var(--fs-meta);color:var(--ink3);margin-bottom:1.25rem}.breadcrumb a{color:var(--ink2)}
.article .head{grid-row:2}.article .toc-col{grid-column:1;grid-row:2/span 2}.article .body{grid-row:3;margin-top:3rem}
.toc{position:sticky;top:2rem}.toc-title{padding-top:calc((var(--fs-page) - var(--fs-section)) * .92);font-size:var(--fs-section);font-weight:700;line-height:1.2;letter-spacing:-.01em}
.toc ol{list-style:none;margin:1rem 0 0;padding:0;border-left:1px solid var(--rule2)}.toc li+li{margin-top:.35rem}
.toc a{display:block;padding:.15rem 0 .15rem 1rem;margin-left:-1px;border-left:2px solid transparent;font-size:var(--fs-item);color:var(--ink2);line-height:1.5;text-decoration:none}.toc a:hover{color:var(--accent);border-left-color:var(--accent)}
.prose p{color:var(--ink2)}.prose p+p{margin-top:1.1rem}.prose h2{font-size:var(--fs-section);margin:3.5rem 0 .9rem;scroll-margin-top:2rem;letter-spacing:-.01em}.prose section:first-child h2{margin-top:0}#overview{scroll-margin-top:2rem}
.fig{margin:2.75rem 0 3.25rem}.home-grid .fig{margin-top:0;margin-bottom:2rem}.fig-title{font-weight:600;color:var(--ink);line-height:1.45;margin-bottom:1rem}.fig-source{margin-top:.6rem;font-size:var(--fs-meta);line-height:1.6;color:var(--ink3)}
.fig-legend{display:flex;flex-wrap:wrap;gap:.25rem 1.5rem;list-style:none;margin:.8rem 0 0;padding:0}.fig-legend li{display:flex;align-items:center;gap:.45rem;font-size:var(--fs-meta);color:var(--ink2)}.fig-legend i{flex:none;width:.8rem;height:.8rem;border-radius:2px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:3rem}
svg{width:100%;height:auto;display:block;font-family:var(--serif);font-variant-numeric:lining-nums tabular-nums}.ax{font-size:12px;fill:var(--ink3)}.lb{font-size:12.5px;fill:var(--ink2)}.vl{font-size:12.5px;fill:var(--ink)}
@media(max-width:900px){.home-grid,.pair{grid-template-columns:1fr}.pair{gap:0}}
@media(max-width:760px){.rail{grid-template-columns:minmax(0,1fr)}.rail-main{grid-column:1}.article .toc-col{display:none}.study a.row{grid-template-columns:minmax(0,1fr)}.study p.sum,.study .tag{grid-column:1}.study .go{display:none}.site-nav .me{margin-left:0;padding-left:0;border-left:0}}
"""


def head(title: str, desc: str, path: str, root: str, ld: list[dict], kind: str = "website", extra: str = "") -> str:
    url = BASE + path
    lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><meta name="author" content="Zih-Jyun (Derek) Huang"><meta name="robots" content="index, follow">
<link rel="canonical" href="{url}"><link rel="sitemap" type="application/xml" href="{BASE}sitemap.xml">
<meta property="og:type" content="{kind}"><meta property="og:site_name" content="Atlas"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(desc)}">{extra}
<link rel="preload" href="{root}fonts/source-serif-4-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS.replace("ROOT/", root)}</style>{lds}</head><body>"""


def header(root: str, active: str) -> str:
    cur = lambda k: ' aria-current="page"' if k == active else ""                # noqa: E731
    home_href = root or "./"
    return f"""<header class="site-header"><div class="wrap"><a class="brand" href="{home_href}">Atlas</a>
<nav class="site-nav" aria-label="Main"><a href="{home_href}"{cur("home")}>Home</a><a href="{root}studies/"{cur("studies")}>Studies</a><a class="me" href="{SITE}">zihjyunderek</a></nav></div></header>"""


def footer() -> str:
    return f"""<footer class="site-footer"><div class="wrap"><span>Data: actual price registration (實價登錄), Ministry of the Interior, Open Government Data License 1.0; TAIEX, Taiwan Stock Exchange.</span>
<span><a href="{REPO}">Code on GitHub</a> &nbsp; <a href="{SITE}">zihjyunderek</a></span></div></footer></body></html>"""


def study_list(studies: list[Study], root: str, compact: bool = False) -> str:
    items = "".join(f"""<li class="study"><a class="row" href="{root}studies/{st.slug}/"><time datetime="{st.date}">{st.date}</time>
<h3>{esc(st.title)}<span class="zhs">{esc(st.zh)}</span></h3><span class="go" aria-hidden="true">→</span><p class="sum">{esc(st.summary)}</p><span class="tag">{esc(st.series)}</span></a></li>""" for st in studies)
    return f'<ul class="studies{" compact" if compact else ""}">{items}</ul>'


def price_trend() -> tuple[str, str]:
    t = pd.read_csv(STUDIES / "2026-12_Price-Trend" / "data" / "quarterly.csv")
    pv = t.pivot(index="place", columns="quarter", values="price")
    x = list(pv.columns)
    series = [{"name": "Taiwan", "values": list(pv.loc["Taiwan"]), "color": INK, "width": 2.8}]
    series += [{"name": k, "values": list(pv.loc[k]), "color": SIX_COL[k], "width": 1.5} for k in SIX]
    tw = pv.loc["Taiwan"]
    chg = pv[x[-1]] / pv["2024Q3"] - 1
    assert (pv.loc[["Taipei", "New Taipei"]].idxmax(axis=1) == x[-1]).all(), "the note says Taipei and New Taipei are at new highs"
    note = (f"For Taiwan as a whole the median existing home sold for NT${tw.iloc[0] / 1000:,.0f} thousand per ping in {x[0][:4]} Q{x[0][-1]} "
            f"and NT${tw.iloc[-1] / 1000:,.0f} thousand in {x[-1][:4]} Q{x[-1][-1]}. Since the seventh round of credit controls (2024 Q3) the national median "
            f"has moved {chg['Taiwan']:+.1%}: Taipei ({chg['Taipei']:+.1%}) and New Taipei ({chg['New Taipei']:+.1%}) are at new highs, "
            f"while Kaohsiung ({chg['Kaohsiung']:+.1%}) and Taichung ({chg['Taichung']:+.1%}) sit below their 2024 levels.")
    chart = fig("Median price per ping of existing homes by quarter, NT$ thousand",
                line_chart(x, series, fmt=lambda v: f"{v / 1000:,.0f}", w=560, h=380, marks=[("2024Q3", "7th round")]),
                f"Arm's-length residential sales with a unit price, parking taken out, top and bottom 1% cut by place and year; quarters with fewer than 30 sales are left blank. Contracts from {x[0][:4]} Q1 to {x[-1][:4]} Q{x[-1][-1]}. <a href=\"{TREE}/2026-12_Price-Trend\">Table and code</a>.")
    return chart, note


def home(studies: list[Study]) -> str:
    chart, note = price_trend()
    desc = "Taiwan's housing market read from the public record: home prices since 2013 and studies of the 2024-2026 credit tightening, built from the Ministry of the Interior's actual price registration."
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "Atlas", "url": BASE, "description": desc, "inLanguage": "en", "author": PERSON},
          {"@context": "https://schema.org", "@type": "Dataset", "name": "Median price per ping of existing homes in Taiwan and the six municipalities, quarterly",
           "description": "Quarterly median unit price of existing-home sales from the actual price registration, for Taiwan and the six municipalities, 2013 to 2026.",
           "url": BASE, "creator": PERSON, "license": "https://data.gov.tw/license", "isAccessibleForFree": True,
           "spatialCoverage": "Taiwan", "temporalCoverage": "2013/2026", "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv",
           "contentUrl": "https://raw.githubusercontent.com/zihjyunderek/Atlas/main/studies/2026-12_Price-Trend/data/quarterly.csv"}}]
    return (head("Atlas: Taiwan housing from the public record", desc, "", "", ld) + header("", "home") + f"""
<main class="wrap"><header class="page-head"><h1>Taiwan housing, from the public record<span class="zh">台灣房市：從實價登錄看起</span></h1>
<p class="lead">Atlas reads every home sale, presale contract and lease that Taiwan's Ministry of the Interior publishes in its actual price registration, and turns them into studies of prices, rents and credit. The latest series follows the market through the credit tightening of 2024 to 2026. As of 15 December 2026 the central bank had held its policy rate at 2% for ten meetings in a row, so the squeeze in these data is the quantity of credit, not its price.</p></header>
<div class="home-grid block"><section><div class="block-head"><h2>Prices</h2><span class="note">Taiwan and the six municipalities</span></div>
{chart}<p class="intro justify">{esc(note)}</p></section>
<section><div class="block-head"><h2>Studies</h2><span class="note">newest first</span></div>{study_list(studies[:4], "", compact=True)}
<div class="actions"><a class="btn" href="studies/">See all studies ({len(studies)})</a></div></section></div>
</main>""" + footer())


def studies_page(studies: list[Study]) -> str:
    desc = "Every Atlas study of Taiwan's housing market, newest first: presale volume and prices, the NT$10 million ceiling, presale cancellations, stocks and housing, and prices, rents and yields."
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Atlas studies", "url": BASE + "studies/", "description": desc, "author": PERSON,
           "hasPart": [{"@type": "Article", "headline": st.title, "url": f"{BASE}studies/{st.slug}/", "datePublished": st.date} for st in studies]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE}, {"@type": "ListItem", "position": 2, "name": "Studies", "item": BASE + "studies/"}]}]
    return (head("Studies – Atlas", desc, "studies/", "../", ld) + header("../", "studies") + f"""
<main class="wrap"><header class="page-head"><h1>Studies<span class="zh">專題研究</span></h1>
<p class="lead">Each study asks one question of the actual price registration and answers it with charts and tables built from the public files. The code and every table are on GitHub.</p></header>
<div class="block">{study_list(studies, "../")}</div></main>""" + footer())


def article(st: Study, studies: list[Study]) -> str:
    url = f"{BASE}studies/{st.slug}/"
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": st.title, "alternativeHeadline": st.zh, "description": st.summary, "url": url,
           "mainEntityOfPage": url, "datePublished": st.date, "dateModified": st.date, "inLanguage": "en", "author": PERSON, "publisher": PERSON,
           "isPartOf": {"@type": "WebSite", "name": "Atlas", "url": BASE}, "isBasedOn": "https://plvr.land.moi.gov.tw/DownloadOpenData"},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE}, {"@type": "ListItem", "position": 2, "name": "Studies", "item": BASE + "studies/"},
              {"@type": "ListItem", "position": 3, "name": st.title, "item": url}]}]
    extra = f'<meta property="article:published_time" content="{st.date}"><meta property="article:author" content="{SITE}">'
    toc = "".join(f'<li><a href="#{sid}">{esc(h)}</a></li>' for sid, h, _ in st.sections)
    body = "".join(f'<section><h2 id="{sid}">{esc(h)}</h2>{content}</section>' for sid, h, content in st.sections)
    others = [o for o in studies if o.slug != st.slug][:3]
    return (head(f"{st.title} – Atlas", st.summary, f"studies/{st.slug}/", "../../", ld, "article", extra) + header("../../", "studies") + f"""
<main><article class="wrap rail article"><nav class="rail-main breadcrumb" aria-label="Breadcrumb"><a href="../../">Home</a> / <a href="../">Studies</a> / <span>{esc(st.title)}</span></nav>
<aside class="toc-col"><nav class="toc" aria-label="Contents"><p class="toc-title">Contents</p><ol><li><a href="#overview">Overview</a></li>{toc}<li><a href="#more">More studies</a></li></ol></nav></aside>
<header class="rail-main head"><h1>{esc(st.title)}<span class="zh">{esc(st.zh)}</span></h1>
<p class="lead" id="overview">{esc(st.lede)}</p><p class="facts-line"><span class="area">{esc(st.series)}</span>. <time datetime="{st.date}">{st.date}</time>. Python, pandas, statsmodels</p>
<div class="actions"><a class="btn" href="{TREE}/{st.folder}">Method and tables on GitHub ↗</a></div></header>
<div class="rail-main prose body">{body}
<section><h2 id="more">More studies</h2>{study_list(others, "../../", compact=True)}</section><div class="actions"><a class="btn ghost" href="../">All studies</a></div></div></article></main>""" + footer())


def sitemap(studies: list[Study]) -> str:
    latest = max(st.date for st in studies)
    urls = [(BASE, latest), (BASE + "studies/", latest)] + [(f"{BASE}studies/{st.slug}/", st.date) for st in studies]
    body = "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {path.relative_to(ROOT).as_posix()} ({path.stat().st_size / 1024:.0f} kB)")


def main() -> None:
    studies = [study_volume(), study_thresholds(), study_cancellations(), study_stocks(), study_prices()]
    studies.sort(key=lambda st: st.date, reverse=True)       # stable: the series keeps its order
    write(WEB / "index.html", home(studies))
    write(WEB / "studies" / "index.html", studies_page(studies))
    for st in studies:
        write(WEB / "studies" / st.slug / "index.html", article(st, studies))
    write(WEB / "sitemap.xml", sitemap(studies))


if __name__ == "__main__":
    main()
