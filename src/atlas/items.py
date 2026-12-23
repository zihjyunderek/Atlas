"""The data items of the web pages: one CSV per item, a catalogue, and the same values for the Data page.

    uv run python -m atlas.items

Inputs, all open government data (data/catalog.yaml):

    data/staged/market_tw/            every arm's-length sale, presale contract and whole-unit lease (atlas.counties)
    data/staged/population_town.csv   households and people by age group and town (atlas.population)
    data/raw/income_tax/              comprehensive income by village and town, yearly
    data/raw/land_area/               land area by town
    data/raw/housing_loans/           new housing loans of the five major banks, monthly

The last three are downloaded when they are missing. Names, units, breaks and definitions are in
data/items.yaml. Outputs go to web/data/: {ticker}.csv, catalog.csv, places.csv, monthly_taiwan.csv, and
js/ with the same values for the page.

Market items use four-quarter windows ending in Q2 and Q4, so every point covers a whole year and any two
points compare like with like. A median from fewer than 30 records is left blank.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from atlas import catalog, counties, population

GEO = catalog.ROOT / "data" / "geo" / "tw_towns.json"
SPEC = catalog.ROOT / "data" / "items.yaml"
OUT = catalog.ROOT / "web" / "data"
MIN_N, M2_PER_PING, TW = 30, 400 / 121, "TW"
LAST = 2026 * 4 + 1                                   # 2026 Q2: contracts of Q3 are still being filed
INCOME_YEARS = range(101, 113)                        # ROC years, 2012 to 2023
# the two cities without districts in the price files are one unit each
WHOLE = {"新竹市": "10018000", "嘉義市": "10020000"}
SPELLING = {"雲林縣台西鄉": "雲林縣臺西鄉", "臺東縣台東市": "臺東縣臺東市"}
LICENCE = "政府資料開放授權條款第 1 版 (Open Government Data License, version 1.0)"
STEP = {"window": 2, "year": 1, "december": 1, "month": 12}      # points in a year


def quarter(year: int, q: int) -> int:
    return year * 4 + q - 1


def quarter_name(e: int) -> str:
    return f"{e // 4}Q{e % 4 + 1}"


def raw(key: str, **fmt: str) -> Path:
    ds = catalog.load()[key]
    return catalog.newest(ds, **fmt) or catalog.download(ds, **fmt)


class Places:
    """Town codes by name, from the shapes file."""

    def __init__(self, path: Path = GEO) -> None:
        self.geo = json.loads(path.read_text(encoding="utf-8"))
        self.names = {c: (p["county"], p["town"]) for c, p in self.geo["places"].items()}
        self.codes = {county + town: c for c, (county, town) in self.names.items()}
        if set(self.geo["counties"]) != set(counties.NORTH_TO_SOUTH):
            raise ValueError("the shapes file and counties.NORTH_TO_SOUTH list different counties")

    def code(self, site: str) -> str | None:
        """'臺北市大安區' -> '63000030'; the whole city for Hsinchu City and Chiayi City; None if unknown."""
        return WHOLE.get(site[:3]) or self.codes.get(SPELLING.get(site, site))


# ── Market items from the transaction records ───────────────
def trim(d: pd.DataFrame, col: str) -> pd.DataFrame:
    """Drop the 1% tails by county and year, as in atlas.market.trim."""
    g = d.groupby(["county", "year"], observed=True)[col]
    lo, hi = g.transform(lambda s: s.quantile(0.01)), g.transform(lambda s: s.quantile(0.99))
    return d[(d[col] >= lo) & (d[col] <= hi)]


def by_place(d: pd.DataFrame, col: str | None, how: str) -> pd.DataFrame:
    """One statistic for every town, every county and Taiwan: index place, columns value and n."""
    out = []
    for key in ("town", "county"):
        g = d.groupby(key, observed=True)
        n = g.size()
        out.append(pd.DataFrame({"value": n.astype(float) if how == "count" else getattr(g[col], how)(), "n": n}))
    whole = float(len(d)) if how == "count" else getattr(d[col], how)()
    out.append(pd.DataFrame({"value": [whole], "n": [len(d)]}, index=[TW]))
    r = pd.concat(out)
    if how != "count":
        r.loc[r["n"] < MIN_N, "value"] = np.nan
    return r


def rolling(d: pd.DataFrame, col: str | None, how: str, first: int) -> pd.DataFrame:
    """The statistic over the four quarters to each Q2 and Q4 from `first` on."""
    parts = [by_place(d[(d["q"] > e - 4) & (d["q"] <= e)], col, how).assign(period=quarter_name(e))
             for e in range(first, LAST + 1) if e % 4 in (1, 3)]
    return pd.concat(parts).rename_axis("place").reset_index()


def transactions(places: Places) -> pd.DataFrame:
    df = counties.load()
    site = (df["city"].astype(str) + df["district"].astype(str)).astype("category")
    df["town"] = site.map({s: places.code(s) for s in site.cat.categories}).astype(object)
    lost = site[df["town"].isna()].astype(str).value_counts()
    print(f"{len(df):,} records; without a town: {lost.to_dict()}")
    df = df[df["town"].notna()].copy()
    df["county"], df["year"] = df["city"].astype(str), df["date"].dt.year
    df["q"] = df["year"] * 4 + df["date"].dt.quarter - 1
    num = ["price_per_ping", "floor_m2", "age_years"]
    df[num] = df[num].astype("float64")
    return df


def market_items(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    sale, pre = df[df["kind"] == "sale"], df[df["kind"] == "presale"]
    rent = trim(df[(df["kind"] == "rent") & df["price_per_ping"].notna()], "price_per_ping")
    priced = trim(sale[sale["price_per_ping"].notna()], "price_per_ping")
    pre_priced = trim(pre[pre["price_per_ping"].notna() & ~pre["cancelled"]], "price_per_ping")
    priced = priced.assign(ping=priced["floor_m2"] / M2_PER_PING)
    sale = sale.assign(u10=100.0 * (sale["price"] <= 10_000_000))
    first, first_pre, first_rent = quarter(2013, 4), quarter(2022, 2), quarter(2023, 4)
    out = {
        "SALE.PRICE": rolling(priced, "price_per_ping", "median", first),
        "SALE.TOTAL": rolling(sale, "price", "median", first),
        "SALE.VOL": rolling(sale, None, "count", first),
        "SALE.U10M": rolling(sale, "u10", "mean", first),
        "SALE.AGE": rolling(sale[sale["age_years"] >= 0], "age_years", "median", first),
        "SALE.SIZE": rolling(priced, "ping", "median", first),
        "PRE.PRICE": rolling(pre_priced, "price_per_ping", "median", first_pre),
        "PRE.VOL": rolling(pre, None, "count", first_pre),
        "RENT.PING": rolling(rent, "price_per_ping", "median", first_rent),
    }
    y = out["RENT.PING"].merge(out["SALE.PRICE"], on=["place", "period"], suffixes=("", "_p"))
    out["RENT.YIELD"] = pd.DataFrame({"place": y["place"], "value": 100 * 12 * y["value"] / y["value_p"],
                                      "n": y[["n", "n_p"]].min(axis=1), "period": y["period"]})
    for k in ("SALE.PRICE", "PRE.PRICE"):
        out[k]["value"] /= 1000
    out["SALE.TOTAL"]["value"] /= 10_000
    return out


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    """Taiwan by month, for the Home page: existing-home sales, presale contracts, median price per ping."""
    sale = df[df["kind"] == "sale"]
    priced = trim(sale[sale["price_per_ping"].notna()], "price_per_ping")
    mo = df[df["kind"].isin(["sale", "presale"]) & (df["date"] >= "2013-01-01") & (df["date"] < "2026-07-01")]
    mo = mo.assign(month=mo["date"].dt.strftime("%Y-%m"))
    k = mo.groupby(["month", "kind"], observed=True).size().unstack(fill_value=0)
    price = priced.groupby(priced["date"].dt.strftime("%Y-%m"))["price_per_ping"].median() / 1000
    k["price"] = price.reindex(k.index).round(1)
    k.loc[k.index < "2021-07", "presale"] = 0        # before the reform contracts were filed when a project sold out
    return k[["sale", "presale", "price"]]


# ── People, households, area ────────────────────────────────
def population_items(places: Places, volume: pd.DataFrame) -> dict[str, pd.DataFrame]:
    pop = pd.read_csv(population.STAGED, dtype={"code": str, "ym": str})
    pop["county"] = pop["site"].str[:3]
    pop["town"] = [WHOLE.get(c, k) for c, k in zip(pop["county"], pop["code"], strict=True)]
    pop["period"] = [f"{int(m[:3]) + 1911}-{m[3:]}" for m in pop["ym"]]
    area = pd.read_csv(raw("land_area"), skiprows=[1], encoding="utf-8-sig", dtype=str)
    area["site"] = area["site_id"].str.replace("\u3000", "").str.strip()
    area = area[area["site"].str.len() > 3]
    area["town"] = [places.code(s) for s in area["site"]]
    area = area[area["town"].notna()].assign(km2=lambda d: pd.to_numeric(d["area"], errors="coerce"),
                                             county=lambda d: d["site"].str[:3])
    whole = pd.Series({TW: area["km2"].sum()})
    km2 = pd.concat([area.groupby("town")["km2"].sum(), area.groupby("county")["km2"].sum(), whole])
    cols = ["hh", "pop", "p65", "p014", "p2544"]
    whole = pop.groupby("period")[cols].sum().assign(town=TW).set_index("town", append=True).swaplevel()
    p = pd.concat([pop.groupby(["town", "period"])[cols].sum(), pop.groupby(["county", "period"])[cols].sum(), whole])
    p = p.rename_axis(["place", "period"]).reset_index()
    item = lambda v: pd.DataFrame({"place": p["place"], "value": v, "n": p["pop"], "period": p["period"]})  # noqa: E731
    out = {
        "POP.TOTAL": item(p["pop"].astype(float)),
        "POP.DENS": item(p["pop"] / p["place"].map(km2)),
        "POP.65": item(100 * p["p65"] / p["pop"]),
        "POP.2544": item(100 * p["p2544"] / p["pop"]),
        "POP.HHSIZE": item(p["pop"] / p["hh"]),
    }
    # homes sold in a year per 1,000 households: the nearest December, or the newest month before it
    hh = p.pivot(index="place", columns="period", values="hh")
    t = volume[volume["period"] >= "2018Q4"]

    def december(period: str) -> str:
        own = f"{period[:4]}-12"
        return own if period.endswith("Q4") and own in hh.columns else f"{int(period[:4]) - 1}-12"

    turn = [1000 * v / hh.at[pl, december(q)] if pl in hh.index else np.nan
            for v, pl, q in zip(t["value"], t["place"], t["period"], strict=True)]
    out["SALE.TURN"] = pd.DataFrame({"place": t["place"], "value": turn, "n": t["n"], "period": t["period"]})
    out["SALE.TURN"].loc[out["SALE.TURN"]["n"] < MIN_N, "value"] = np.nan
    return out


# ── Income, price to income, credit ─────────────────────────
def income_items(places: Places, total: pd.DataFrame) -> dict[str, pd.DataFrame]:
    rows = []
    for roc in INCOME_YEARS:
        d = pd.read_csv(raw("income_tax", year=str(roc)), dtype=str, encoding="utf-8-sig")
        d.columns = ["site", "village", "units", "total", "mean", "median", *d.columns[6:]]
        d = d[d["village"].str.strip() == "合計"]
        s = d["site"].str.replace("\u3000", "").str.strip()
        rows.append(pd.DataFrame({
            "town": [places.code(x) for x in s], "county": s.str[:3], "period": str(roc + 1911),
            "units": pd.to_numeric(d["units"]), "median": pd.to_numeric(d["median"]),
        }))
    inc = pd.concat(rows)
    inc = inc[inc["town"].notna()].assign(w=lambda d: d["units"] * d["median"])

    def weighted(key: str | None) -> pd.DataFrame:
        g = inc.groupby([key, "period"] if key else ["period"])[["w", "units"]].sum()
        r = pd.DataFrame({"value": g["w"] / g["units"], "n": g["units"]}).reset_index()
        return r.rename(columns={key: "place"}) if key else r.assign(place=TW)

    med = pd.concat([weighted("town"), weighted("county"), weighted(None)])[["place", "value", "n", "period"]]
    med["value"] /= 10                                                       # NT$ thousand -> NT$10,000
    year = total[total["period"].str.endswith("Q4")].assign(period=lambda d: d["period"].str[:4])
    m = year.merge(med, on=["place", "period"], suffixes=("", "_i"))
    ratio = pd.DataFrame({"place": m["place"], "value": m["value"] / m["value_i"], "n": m["n"], "period": m["period"]})
    return {"INC.MED": med, "AFF.PIR": ratio}


def credit_items() -> dict[str, pd.DataFrame]:
    c = pd.read_csv(raw("housing_loans"), encoding="utf-8-sig", dtype=str)
    c = c[c["期間"] >= "2013M01"]
    period = c["期間"].str.replace("M", "-")
    item = lambda v: pd.DataFrame({"place": TW, "value": v, "n": np.nan, "period": period})   # noqa: E731
    rate, amount = (pd.to_numeric(c[f"購屋貸款-{k}"]) for k in ("利率", "金額"))
    return {"CRED.RATE": item(rate), "CRED.NEW": item(amount / 100)}


# ── Files ───────────────────────────────────────────────────
def plain(v: float) -> int | float | None:
    """A number as the page's JSON carries it: blank for missing, no decimals on a whole number."""
    return None if pd.isna(v) else int(v) if float(v).is_integer() else float(v)


def describe(ticker: str, spec: dict) -> tuple[dict, dict]:
    """The words of one item: in Chinese as the page's default, and in English."""
    i = spec["items"][ticker]
    src = [spec["sources"][s] for s in i["source"]]
    pairs = {
        "name": i["name"], "unit": i["unit"], "note": i["note"],
        "theme": spec["themes"][i["theme"]], "freq": spec["frequencies"][i["freq"]],
        "src": ["、".join(s[0] for s in src), "; ".join(s[1] for s in src)],
    }
    return {k: v[0] for k, v in pairs.items()}, {k: v[1] for k, v in pairs.items()}


def write_js(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def as_json(x: object) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def write(values: dict[str, pd.DataFrame], places: Places, out: Path = OUT) -> None:
    spec = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
    landing = {k: d.landing for k, d in catalog.load().items()}
    csv: Callable = lambda d, name: d.to_csv(out / name, index=False, encoding="utf-8-sig", lineterminator="\n")  # noqa: E731
    (out / "js").mkdir(parents=True, exist_ok=True)
    if set(values) != set(spec["items"]):
        raise ValueError(f"items.yaml and the computed items differ: {set(values) ^ set(spec['items'])}")
    names, page, rows = places.names, [], []
    for tk, i in spec["items"].items():
        zh, en = describe(tk, spec)
        s = values[tk].dropna(subset=["value"]).copy()
        s["value"] = s["value"].round(i["dec"] + 1 if i["dec"] < 3 else 3)
        periods = sorted(s["period"].unique())
        s["county"] = ["全台" if p == TW else names[p][0] if p in names else p for p in s["place"]]
        s["town"] = [names[p][1] if p in names else "" for p in s["place"]]
        s["level"] = ["taiwan" if p == TW else "town" if p in names else "county" for p in s["place"]]
        s["code"] = [p if p in names else "" for p in s["place"]]
        s["level"] = pd.Categorical(s["level"], ["taiwan", "county", "town"], ordered=True)
        s = s.sort_values(["level", "county", "code", "period"])
        table = s[["level", "code", "county", "town", "period", "value", "n"]].copy()
        table["n"] = table["n"].astype("Int64")
        csv(table, f"{tk}.csv")
        wide = s.pivot(index="place", columns="period", values="value").reindex(columns=periods)
        series = {p: [plain(v) for v in r] for p, r in zip(wide.index, wide.to_numpy(), strict=True)}
        write_js(out / "js" / f"{tk}.js", f"ATLAS.put({as_json(tk)},{as_json(series)});\n")
        towns = wide.loc[[p for p in wide.index if p in names]]
        n_towns = int(towns[periods[-1]].notna().sum()) if len(towns) else 0
        url = landing[i["source"][-1] if tk == "AFF.PIR" else i["source"][0]]
        page.append({
            "t": tk, **zh, "en": en, "every": i["freq"], "dec": i["dec"], "chg": i["change"], "cb": i["step"],
            "url": url, "p": periods, "min": MIN_N if tk in ("SALE.VOL", "PRE.VOL") else 0, "step": STEP[i["freq"]],
            "geo": bool(n_towns), "br": i.get("breaks", []),
        })
        rows.append({
            "ticker": tk, "name_zh": zh["name"], "name_en": en["name"], "unit_zh": zh["unit"], "unit_en": en["unit"],
            "theme_zh": zh["theme"], "theme_en": en["theme"], "frequency_zh": zh["freq"], "frequency_en": en["freq"],
            "first_period": periods[0], "last_period": periods[-1], "rows": len(table), "towns_latest": n_towns,
            "definition_zh": zh["note"], "definition_en": en["note"], "source_zh": zh["src"], "source_en": en["src"],
            "source_url": url, "licence": LICENCE, "file": f"{tk}.csv",
        })
        print(f"{tk:11s} {periods[0]} to {periods[-1]}, {len(table):6,} rows, {n_towns:3d} towns")
    csv(pd.DataFrame(rows), "catalog.csv")
    geo = places.geo
    c_en = {c: v["en"] for c, v in geo["counties"].items()}
    first = {c: k for k, c in enumerate(counties.NORTH_TO_SOUTH)}
    listed = sorted(geo["places"].items(), key=lambda kv: (first[kv[1]["county"]], kv[0]))
    csv(pd.DataFrame([{"code": c, "county": p["county"], "town": p["town"], "county_en": c_en[p["county"]],
                       "town_en": p["en"]} for c, p in listed]), "places.csv")
    write_js(out / "js" / "catalog.js",
             f"window.ATLAS=window.ATLAS||{{}};ATLAS.cat={as_json(page)};\n"
             f"ATLAS.places={as_json({c: [p['county'], p['town'], p['en']] for c, p in listed})};\n"
             f"ATLAS.counties={as_json([[c, c_en[c]] for c in counties.NORTH_TO_SOUTH])};\n")
    shapes = {k: geo[k] for k in ("width", "height", "insets", "counties")}
    shapes["d"] = {c: [p["d"], *p["c"], *p["b"]] for c, p in geo["places"].items()}
    write_js(out / "js" / "geo.js", f"window.ATLAS=window.ATLAS||{{}};ATLAS.geo={as_json(shapes)};\n")


def main() -> None:
    places = Places()
    df = transactions(places)
    values = market_items(df)
    values |= population_items(places, values["SALE.VOL"]) | income_items(places, values["SALE.TOTAL"]) | credit_items()
    write(values, places)
    monthly(df).to_csv(OUT / "monthly_taiwan.csv", encoding="utf-8-sig", lineterminator="\n")


if __name__ == "__main__":
    main()
