# ruff: noqa: E501  (SVG templates read best as whole lines)
"""SVG drawing for the Atlas pages: line charts, dumbbells, dot-whiskers, cells and district maps.

Every function returns static SVG with colours from CSS variables only (style.css), so a page reads
without script. web/assets/atlas.js adds the crosshair, the map hover and the drawing-in on scroll.
"""

from __future__ import annotations

import html
import json
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from atlas.catalog import ROOT
from atlas.web.lang import t

# the seven markets of the studies (Hsinchu City and County count as one), by the names in the study tables
MARKETS = {"Taipei": "臺北市", "New Taipei": "新北市", "Taoyuan": "桃園市", "Hsinchu City": "新竹市", "Hsinchu County": "新竹縣",
           "Taichung": "臺中市", "Tainan": "臺南市", "Kaohsiung": "高雄市"}
_shapes = json.loads((ROOT / "data" / "geo" / "tw_towns.json").read_text(encoding="utf-8"))
_market = {zh: key for key, zh in MARKETS.items()}
CITIES = {key: _shapes["counties"][zh] for key, zh in MARKETS.items()}
DISTRICTS = {code: {"city": _market[p["county"]], "name": p["town"], "en": p["en"], "d": p["d"]}
             for code, p in _shapes["places"].items() if p["county"] in _market}
WIDTHS = ((712, "wide"), (520, "mid"), (350, "narrow"))   # as zihjyunderek.github.io/src/lib/figures/theme.ts


def esc(s: object) -> str:
    return html.escape(str(s))


def ok(v: float | None) -> bool:
    return v is not None and not math.isnan(v)


def nice_ticks(lo: float, hi: float, n: int = 4) -> list[float]:
    """Round ticks inside lo..hi, as close to `n` of them as the round steps allow."""
    mag = 10 ** math.floor(math.log10((hi - lo) / n))
    count = lambda st: math.floor(hi / st + 1e-9) - math.ceil(lo / st - 1e-9) + 1   # noqa: E731
    step = min((m * mag for m in (0.5, 1, 2, 2.5, 5, 10)), key=lambda st: (abs(count(st) - n), st))
    start = math.ceil(lo / step - 1e-9) * step
    return [start + i * step for i in range(count(step))]


def text_px(text: str, size: float = 12.5) -> float:
    """Estimated width of a label: a Chinese character is one em, a Latin one about half."""
    return sum(size if ord(c) > 0x2E7F else size * (0.86 if c in "%MW" else 0.53) for c in text)


def name_px(names: Sequence[str], least: int) -> int:
    """Room for the row names at the left of a chart, at least `least`."""
    return max(least, math.ceil(max(text_px(n, 13.5) for n in names)) + 14)


def thin(ticks: Sequence[float], px: Callable[[float], float], fmt: Callable[[float], str]) -> list[float]:
    """The ticks whose labels fit side by side, keeping zero: all of them, or every second, third, ... one."""
    zero = list(ticks).index(0) if 0 in ticks else 0
    for k in range(1, len(ticks)):
        keep = [t for i, t in enumerate(ticks) if (i - zero) % k == 0]
        if all(px(b) - px(a) > (text_px(fmt(a), 12) + text_px(fmt(b), 12)) / 2 + 7 for a, b in zip(keep, keep[1:], strict=False)):
            return keep
    return [ticks[zero]]


# ── Lines over time ─────────────────────────────────────────
@dataclass
class Series:
    key: str                         # colour class: tw, tp, nt, ty, tc, tn, kh, or d1 / d2
    name: str
    values: list[float | None]
    dash: bool = False
    label: bool = True               # a name and value at the right end


def year_of(x: str) -> str:
    return x[:4]


def spread(ys: list[float], gap: float, lo: float, hi: float) -> list[float]:
    """Label positions at least `gap` apart, as close to `ys` as they fit between lo and hi."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    out = [ys[i] for i in order]
    for _ in range(200):
        moved = False
        for a in range(len(out) - 1):
            short = gap - (out[a + 1] - out[a])
            if short > 0.05:
                out[a] -= short / 2
                out[a + 1] += short / 2
                moved = True
        if out:
            out[0] = max(out[0], lo)
            out[-1] = min(out[-1], hi)
        if not moved:
            break
    res = [0.0] * len(ys)
    for k, i in enumerate(order):
        res[i] = out[k]
    return res


def end_label(s: Series, start: int, fmt: Callable[[float], str], change: bool) -> tuple[str, float]:
    """The text at the end of a line, and its last value; with `change`, the change over the period shown."""
    v = [x for x in s.values[start:] if ok(x)]
    return f"{s.name} {fmt(v[-1])}" + (f", {100 * (v[-1] / v[0] - 1):+.0f}%" if change else ""), v[-1]


def lines_svg(x: Sequence[str], series: Sequence[Series], w: int, h: int, start: int = 0,
              fmt: Callable[[float], str] = lambda v: f"{v:,.0f}", zero: bool = False, change: bool = False,
              mark: tuple[str, str] | None = None, ref: tuple[float, str] | None = None,
              ticks: int = 4, label: str = "", cls: str = "", xname: Callable[[str], str] = str) -> str:
    """Lines on a shared x of ordered dates, drawn from index `start`; labels at the right end are kept apart."""
    pad_t, pad_b = 18, 26
    xs = list(x)[start:]
    n = len(xs)
    vals = [v for s in series for v in s.values[start:] if ok(v)]
    lo, hi = min(vals), max(vals)
    if ref:
        lo, hi = min(lo, ref[0]), max(hi, ref[0])
    span = (hi - lo) or 1
    lo, hi = (0 if zero else lo - 0.06 * span), hi + 0.06 * span
    grid = nice_ticks(lo, hi, ticks)
    named = [(s, *end_label(s, start, fmt, change)) for s in series if s.label]
    left = math.ceil(max(text_px(fmt(t), 12) for t in grid)) + 9
    right, top, bottom = w - math.ceil(max((text_px(t) for _, t, _ in named), default=0)) - (18 if named else 6), pad_t, h - pad_b
    px = lambda i: left + i / max(1, n - 1) * (right - left)                    # noqa: E731
    py = lambda v: bottom - (v - lo) / (hi - lo) * (bottom - top)              # noqa: E731
    out = [f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}" data-start="{start}" data-box="{left},{right},{top},{bottom}" data-lo="{lo:.6g}" data-hi="{hi:.6g}">']
    for tk in grid:
        y = py(tk)
        out.append(f'<line class="gl" x1="{left}" x2="{right}" y1="{y:.1f}" y2="{y:.1f}"/><text class="ax" x="{left - 7}" y="{y + 4:.1f}" text-anchor="end">{esc(fmt(tk))}</text>')
    # x labels: years where the span allows, single dates over a short period
    firsts = [i for i, d in enumerate(xs) if i == 0 or year_of(d) != year_of(xs[i - 1])]
    if len(firsts) > 3 or len(xs[0]) == 4:
        starts = [i for i in firsts if i or xs[0].endswith(("Q1", "-01")) or len(xs[0]) == 4]
        step = max(1, math.ceil(len(starts) * 42 / (right - left)))
        picks = [(i, year_of(xs[i])) for i in starts[::step]]
    else:
        step = max(1, math.ceil(n * 58 / (right - left)))
        picks = [(i, xname(xs[i])) for i in range(0, n, step)]
    for i, text in picks:
        anchor = "start" if i == 0 and len(text) > 5 else "middle"
        out.append(f'<text class="ax" x="{px(i):.1f}" y="{h - 7}" text-anchor="{anchor}">{esc(text)}</text>')
    if mark and mark[0] in xs:
        i = xs.index(mark[0])
        side, dx = ("end", -5) if i > n * 0.25 else ("start", 5)
        out.append(f'<line class="mk" x1="{px(i):.1f}" x2="{px(i):.1f}" y1="{top - 12}" y2="{bottom}"/><text class="mt" x="{px(i) + dx:.1f}" y="{top - 4}" text-anchor="{side}">{esc(mark[1])}</text>')
    if ref:
        y = py(ref[0])
        out.append(f'<line class="rf" x1="{left}" x2="{right}" y1="{y:.1f}" y2="{y:.1f}"/><text class="ax" x="{left + 4}" y="{y - 5:.1f}">{esc(ref[1])}</text>')
    ends = []
    for s in series:
        v = s.values[start:]
        d, pen = "", False
        for i, val in enumerate(v):
            if not ok(val):
                pen = False
                continue
            d += f'{"L" if pen else "M"}{px(i):.1f} {py(val):.1f}'
            pen = True
        out.append(f'<path class="s {s.key}{" dash" if s.dash else ""}" pathLength="1" d="{d}"/>')
        last = next((i for i in range(n - 1, -1, -1) if ok(v[i])), None)
        if last is not None:
            out.append(f'<circle class="e {s.key}" cx="{px(last):.1f}" cy="{py(v[last]):.1f}" r="2.6"/>')
    ends = [(s.key, py(v), text) for s, text, v in named]
    for (key, y, txt), ly in zip(ends, spread([e[1] for e in ends], 14.5, top, bottom - 2), strict=True):
        out.append(f'<path class="ld {key}" d="M{right + 4} {y:.1f}L{right + 13} {ly:.1f}"/><text class="lb {key}" x="{right + 16}" y="{ly + 4:.1f}">{esc(txt)}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_data(x: Sequence[str], series: Sequence[Series], fmt: Callable[[float], str], xname: Callable[[str], str]) -> str:
    """The values behind a line chart, once per chart, for the crosshair (atlas.js)."""
    data = {"x": [xname(d) for d in x], "s": [{"k": s.key, "n": s.name, "v": [round(v, 5) if ok(v) else None for v in s.values], "t": [fmt(v) if ok(v) else "" for v in s.values]} for s in series]}
    return f'<script type="application/json" data-values>{json.dumps(data, ensure_ascii=False, separators=(",", ":"))}</script>'


# ── Rows: dumbbell and dot-whisker ──────────────────────────
def dumbbell_svg(rows: Sequence[tuple[str, float, float]], w: int, names: tuple[str, str], cls: str = "", label: str = "") -> str:
    """Two changes per row around zero: (row name, first, second), values printed outside the dots."""
    top, rh, left, right = 14, 32, name_px([n for n, *_ in rows], 58), w - 46
    h = top + rh * len(rows) + 26
    lo, hi = min(-100.0, *(a for _, a, _ in rows)), max(20.0, *(b for *_, b in rows))
    px = lambda v: left + 34 + (v - lo) / (hi - lo) * (right - left - 34)       # noqa: E731
    out = [f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">']
    bottom = top + rh * len(rows)
    for tk in (-100, -75, -50, -25, 0):
        out.append(f'<line class="{"rf0" if tk == 0 else "gl"}" x1="{px(tk):.1f}" x2="{px(tk):.1f}" y1="{top - 4}" y2="{bottom}"/><text class="ax" x="{px(tk):.1f}" y="{h - 7}" text-anchor="middle">{tk}%</text>')
    for k, (name, a, b) in enumerate(rows):
        y = top + rh * k + rh / 2
        out.append(f'<g style="--i:{k}"><text class="rw" x="0" y="{y + 4.5:.1f}">{esc(name)}</text><line class="cn m-fade" x1="{px(a):.1f}" x2="{px(b):.1f}" y1="{y:.1f}" y2="{y:.1f}"/>'
                   f'<circle class="neg m-pop" cx="{px(a):.1f}" cy="{y:.1f}" r="5.5"><title>{esc(name)}, {esc(names[0])} {a:+.1f}%</title></circle><circle class="pos m-pop" cx="{px(b):.1f}" cy="{y:.1f}" r="5.5"><title>{esc(name)}, {esc(names[1])} {b:+.1f}%</title></circle>'
                   f'<text class="vl" x="{px(a) - 11:.1f}" y="{y + 4:.1f}" text-anchor="end">{a:+.0f}%</text><text class="vl" x="{px(b) + 11:.1f}" y="{y + 4:.1f}">{b:+.1f}%</text></g>')
    out.append("</svg>")
    return "".join(out)


def interval_svg(rows: Sequence[tuple[str, str, float, float, float]], w: int, fmt: Callable[[float], str], axis: Sequence[float], left: int, cls: str = "", label: str = "") -> str:
    """Horizontal dots with their interval: (colour class, row name, value, low, high); a zero line when values cross it."""
    left = name_px([r[1] for r in rows], left)
    over = left > 0.42 * w                                                       # names too long for a phone go above their rows
    top, rh, right = 6, (46 if over else 30), w - 58
    left = 8 if over else left
    bottom = top + rh * len(rows)
    h = bottom + 24
    lo, hi = min(0.0, *axis, *(r[3] for r in rows)), max(0.0, *axis, *(r[4] for r in rows))
    px = lambda v: left + (v - lo) / (hi - lo) * (right - left)                  # noqa: E731
    out = [f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">']
    for tk in thin(axis, px, fmt):
        out.append(f'<line class="{"rf0" if tk == 0 else "gl"}" x1="{px(tk):.1f}" x2="{px(tk):.1f}" y1="{top}" y2="{bottom}"/><text class="ax" x="{px(tk):.1f}" y="{h - 6}" text-anchor="middle">{esc(fmt(tk))}</text>')
    for k, (key, name, v, a, b) in enumerate(rows):
        y = top + rh * k + (33 if over else rh / 2)
        tip = f"<title>{esc(name)} {esc(fmt(v))}{t(", 95% interval ", "，95% 信賴區間 ")}{esc(fmt(a))} {t("to", "至")} {esc(fmt(b))}</title>"
        out.append(f'<g style="--i:{k}"><text class="{"rw over" if over else "rw"}" x="0" y="{(y - 14 if over else y + 4.5):.1f}">{esc(name)}</text><line class="wh {key} m-fade" x1="{px(a):.1f}" x2="{px(b):.1f}" y1="{y:.1f}" y2="{y:.1f}"/>'
                   f'<circle class="e {key} m-pop" cx="{px(v):.1f}" cy="{y:.1f}" r="5">{tip}</circle><text class="vl" x="{w}" y="{y + 4.5:.1f}" text-anchor="end">{esc(fmt(v))}</text></g>')
    out.append("</svg>")
    return "".join(out)


def bars_svg(rows: Sequence[tuple[str, float]], w: int, fmt: Callable[[float], str], left: int, cls: str = "", label: str = "") -> str:
    """Horizontal bars from zero, the value printed at the end of each."""
    top, rh, right = 4, 32, w - 62
    left = name_px([n for n, _ in rows], left)
    h, hi = top + rh * len(rows) + 6, max(v for _, v in rows)
    out = [f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}"><line class="rf0" x1="{left}" x2="{left}" y1="{top}" y2="{h - 6}"/>']
    for k, (name, v) in enumerate(rows):
        y, bw = top + rh * k, v / hi * (right - left)
        out.append(f'<g style="--i:{k}"><text class="rw" x="0" y="{y + rh / 2 + 4.5:.1f}">{esc(name)}</text><rect class="bar m-fade" x="{left}" y="{y + 8}" width="{bw:.1f}" height="{rh - 16}"/>'
                   f'<text class="vl" x="{left + bw + 8:.1f}" y="{y + rh / 2 + 4.5:.1f}">{esc(fmt(v))}</text></g>')
    out.append("</svg>")
    return "".join(out)


def columns_svg(x: Sequence[float], n: Sequence[int], step: float, w: int, h: int, window: float, ticks: Sequence[float], tick: Callable[[float], str], mark: str, cls: str = "", label: str = "") -> str:
    """Counts per bin around a threshold at zero; bins inside `window` below it stand out."""
    left, right, top, bottom = 46, w - 6, 20, h - 26
    lo, hi, peak = min(x), max(x) + step, max(n) * 1.04
    px = lambda v: left + (v - lo) / (hi - lo) * (right - left)                  # noqa: E731
    py = lambda v: bottom - v / peak * (bottom - top)                            # noqa: E731
    out = [f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">']
    for tk in nice_ticks(0, peak, 4):
        out.append(f'<line class="gl" x1="{left}" x2="{right}" y1="{py(tk):.1f}" y2="{py(tk):.1f}"/><text class="ax" x="{left - 7}" y="{py(tk) + 4:.1f}" text-anchor="end">{tk:,.0f}</text>')
    for a, v in zip(x, n, strict=True):
        near = -window - 1e-9 <= a < 0
        out.append(f'<rect class="{"col near" if near else "col"}" x="{px(a) + 0.4:.1f}" y="{py(v):.1f}" width="{px(a + step) - px(a) - 0.8:.2f}" height="{bottom - py(v):.1f}"><title>{esc(tick(a))} {t("to", "至")} {esc(tick(a + step))}{t(f": {v:,}", f"：{v:,} 筆")}</title></rect>')
    for tk in thin(ticks, px, tick):
        anchor = "start" if px(tk) - left < 20 else "end" if right - px(tk) < 20 else "middle"
        out.append(f'<text class="ax" x="{px(tk):.1f}" y="{h - 7}" text-anchor="{anchor}">{esc(tick(tk))}</text>')
    out.append(f'<line class="mk" x1="{px(0):.1f}" x2="{px(0):.1f}" y1="8" y2="{bottom}"/><text class="mt" x="{px(0) + 6:.1f}" y="16">{esc(mark)}</text></svg>')
    return "".join(out)


def cells_svg(rows: Sequence[str], cols: Sequence[str], values: Sequence[Sequence[float | None]], breaks: Sequence[float], keys: Sequence[str], fmt: Callable[[float], str], w: int, cls: str = "", label: str = "", left: int = 46) -> str:
    """A table of cells coloured by class: `keys` names the class of each colour, from low to high."""
    left = name_px(rows, left)
    cw, ch, top = (w - left) / len(cols), 34, 22
    out = [f'<svg class="{cls}" viewBox="0 0 {w} {top + ch * len(rows) + 2}" role="img" aria-label="{esc(label)}">']
    out += [f'<text class="ax" x="{left + (j + 0.5) * cw:.1f}" y="14" text-anchor="middle">{esc(c)}</text>' for j, c in enumerate(cols)]
    for i, name in enumerate(rows):
        out.append(f'<text class="rw" x="0" y="{top + i * ch + ch / 2 + 4.5:.1f}">{esc(name)}</text>')
        for j, v in enumerate(values[i]):
            k = classify(v, breaks)
            if k is None:
                continue
            out.append(f'<g class="m-fade" style="--i:{i + j}"><rect class="{keys[k]}" x="{left + j * cw + 1:.1f}" y="{top + i * ch + 1}" width="{cw - 2:.1f}" height="{ch - 2}"/>'
                       f'<text class="cell {keys[k]}-t" x="{left + (j + 0.5) * cw:.1f}" y="{top + i * ch + ch / 2 + 4.5:.1f}" text-anchor="middle">{esc(fmt(v))}</text></g>')
    out.append("</svg>")
    return "".join(out)


# ── Maps ────────────────────────────────────────────────────
def classify(v: float | None, breaks: Sequence[float]) -> int | None:
    """Index of the class a value falls in: below breaks[0] is 0, and so on; None for no value."""
    return None if not ok(v) else sum(v >= b for b in breaks)


def union_box(cities: Sequence[str]) -> list[float]:
    boxes = [CITIES[c]["box"] for c in cities]
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def district_paths(classes: dict[str, list[str]], cities: Sequence[str] | None = None, title: dict[str, str] | None = None) -> str:
    """One path per district; `classes` gives each town code its class names, one per measure (m0-3, m1-x, ...)."""
    out = []
    for code, p in DISTRICTS.items():
        if cities and p["city"] not in cities:
            continue
        tip = f"<title>{esc(title[code])}</title>" if title and code in title else ""
        out.append(f'<path data-t="{code}" class="d {" ".join(classes.get(code, []))}" d="{p["d"]}">{tip}</path>')
    return "".join(out)
