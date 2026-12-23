"""District shapes of the 22 counties and cities for the web maps: data/geo/tw_towns.json.

    npm install mapshaper taiwan-atlas@2021.9.20
    npx mapshaper node_modules/taiwan-atlas/towns-10t.json -target towns \\
        -proj "+proj=tmerc +lat_0=0 +lon_0=121 +k=0.9999 +x_0=250000 +y_0=0 +ellps=GRS80 +units=m" \\
        -simplify visvalingam weighted interval=190 keep-shapes -o towns.json format=geojson precision=1
    uv run --with shapely python -m atlas.geometry towns.json

Source: Ministry of the Interior district boundaries (data.gov.tw dataset 7441), as packaged by
taiwan-atlas (MIT). mapshaper simplifies shared borders together. One drawing unit is 100 m in
TWD97 / TM2. Penghu, Kinmen and Lienchiang are moved into frames beside the main island (`insets`).
Hsinchu City and Chiayi City are one shape each, as in the price registration files.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from atlas.catalog import ROOT

OUT = ROOT / "data" / "geo" / "tw_towns.json"
SOURCE = ("Ministry of the Interior district boundaries (data.gov.tw 7441), via taiwan-atlas 2021.9.20 (MIT); "
          "TWD97 / TM2, one unit = 100 m")
WHOLE = {"新竹市": "10018000", "嘉義市": "10020000"}
# county: x and y of its frame, the side of the frame
OUTER = {"澎湖縣": (150, 1880, 430), "金門縣": (150, 1240, 430), "連江縣": (150, 640, 430)}
# small islands are drawn larger, by this many metres, or they cannot be pointed at
GROW = {"連江縣": 2600, "澎湖縣": 900}
UNIT, SHIFT = 100, 420                           # metres in a drawing unit; room at the left for the three frames
MAIN = (140000, 2410000, 360000, 2810000)        # the main island with Liuqiu, Green Island and Orchid Island


def official(name: str) -> str:
    """The spelling of the registration files: 臺 in the names that carry it."""
    for old in ("台北", "台中", "台南", "台東", "台西"):
        name = name.replace(old, "臺" + old[1])
    return name


def english(name: str) -> str:
    """'Chenggong Township' -> 'Chenggong'; the cities and counties that share a name keep their kind."""
    if re.match(r"(Hsinchu|Chiayi) (City|County)$", name):
        return name
    return re.sub(r" (City|County|District|Township)$", "", name)


def path(g, fx, fy, tol: float = 0.0, min_area: float = 0.0) -> str:
    """A polygon as an SVG path in relative steps, islands under `min_area` left out."""
    if tol:
        g = g.simplify(tol)
    polys = [g] if g.geom_type == "Polygon" else [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"]
    big = max((p.area for p in polys), default=0)
    out = ""
    for p in polys:
        if p.area < min_area and p.area < big:
            continue
        for ring in [p.exterior, *p.interiors]:
            pts = []
            for x, y in ring.coords:
                q = (round(fx(x)), round(fy(y)))
                if not pts or pts[-1] != q:
                    pts.append(q)
            if len(pts) > 1 and pts[0] == pts[-1]:
                pts.pop()
            if len(pts) < 3:
                continue
            s = f"M{pts[0][0]} {pts[0][1]}l"
            for i, (a, b) in enumerate(zip(pts, pts[1:], strict=False)):
                dx, dy = b[0] - a[0], b[1] - a[1]
                s += ("" if i == 0 or dx < 0 else " ") + str(dx) + ("" if dy < 0 else " ") + str(dy)
            out += s + "z"
    return out


def largest(g):
    return max(g.geoms, key=lambda p: p.area) if hasattr(g, "geoms") else g


def shapes(features: list[dict]) -> dict:
    """Every town and county as paths on one drawing, with a label point and a box each."""
    from shapely.geometry import box, shape
    from shapely.ops import unary_union

    groups: dict[str, list] = {}
    county_en = {}
    for f in features:
        if f["geometry"]:
            p = f["properties"]
            c = official(p["COUNTYNAME"])
            county_en[c] = english(p["COUNTYENG"])
            town = (official(p["TOWNNAME"]), english(p["TOWNENG"]), p["TOWNCODE"], shape(f["geometry"]).buffer(0))
            groups.setdefault(c, []).append(town)
    main_box = box(*MAIN)
    main = unary_union([g.intersection(main_box) for c, items in groups.items() if c not in OUTER for *_, g in items])
    x0, y0, x1, y1 = main.bounds

    places, counties, insets = {}, {}, []
    for c, items in groups.items():
        if c in OUTER:
            ox, oy, side = OUTER[c]
            # Wuqiu lies far off Kinmen; the frame shows the main islands
            bx = unary_union([g for t, *_, g in items if t != "烏坵鄉"]).bounds
            k = min((side - 60) / ((bx[2] - bx[0]) / UNIT), (side - 60) / ((bx[3] - bx[1]) / UNIT))
            fx = lambda x, b=bx, k=k, ox=ox, side=side: ox + side / 2 + k * (x - (b[0] + b[2]) / 2) / UNIT  # noqa: E731
            fy = lambda y, b=bx, k=k, oy=oy, side=side: oy + side / 2 - k * (y - (b[1] + b[3]) / 2) / UNIT  # noqa: E731
            insets.append({"county": c, "box": [ox, oy, ox + side, oy + side]})
            clip = box(*unary_union([g for t, *_, g in items if t != "烏坵鄉"]).buffer(3000).bounds)
        else:
            fx = lambda x: SHIFT + 200 + (x - x0) / UNIT  # noqa: E731
            fy = lambda y: (y1 - y) / UNIT  # noqa: E731
            clip = main_box
        if c in WHOLE:
            items = [(c, county_en[c], WHOLE[c], unary_union([g for *_, g in items]))]
        drawn = []
        for t, en, code, g in items:
            g = g.intersection(clip)
            if c in GROW:
                g = g.buffer(GROW[c])
            d = path(g, fx, fy, min_area=2e5)
            places[code] = {"county": c, "town": t, "en": en, "d": d, "c": [0, 0], "b": [0, 0, 0, 0]}
            if not d:
                print("no shape in the frame, kept in the tables:", c, t)
                continue
            part = largest(g)
            q, b = part.representative_point(), part.bounds
            places[code]["c"] = [round(fx(q.x)), round(fy(q.y))]
            places[code]["b"] = [round(fx(b[0])), round(fy(b[3])), round(fx(b[2])), round(fy(b[1]))]
            drawn.append(g)
        b = unary_union([largest(s) for s in drawn]).bounds
        cb = [round(fx(b[0])), round(fy(b[3])), round(fx(b[2])), round(fy(b[1]))]
        outline = path(unary_union(drawn).buffer(60).buffer(-60), fx, fy, 120, 1e6)
        counties[c] = {"en": county_en[c], "d": outline, "box": insets[-1]["box"] if c in OUTER else cb}
    w, h = round(SHIFT + 200 + (x1 - x0) / UNIT) + 20, round((y1 - y0) / UNIT) + 10
    return {"source": SOURCE, "width": w, "height": h, "insets": insets, "places": places, "counties": counties}


def main() -> None:
    fc = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = shapes(fc["features"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {len(out['places'])} towns, {OUT.stat().st_size / 1024:.0f} kB")


if __name__ == "__main__":
    main()
