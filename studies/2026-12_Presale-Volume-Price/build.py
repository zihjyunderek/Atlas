"""Volume falls first: presale volume against quality-adjusted prices under credit tightening.

Run from the repository root:

    uv run python -m atlas.panel                                   # once: download and stage the seasons
    uv run python studies/2026-12_Presale-Volume-Price/build.py

Reads the transaction panel (`atlas.panel`), counts presale contracts and existing-home
sales by month, builds quality-adjusted price indices (presale: project fixed effects;
existing homes: district fixed effects with age, type and size), and compares the first half
of 2024, before the August 2024 moral suasion on bank property lending and the September
2024 seventh round of credit controls, with the first half of 2026. Every number in this
study's README comes from the tables written to `data/`.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from atlas import market, panel

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"
START = "2019-01-01"
END = {"presale": "2026-07-31", "sale": "2026-06-30"}  # later contracts are still being filed
BEFORE = ("2024-01", "2024-06")  # 2024 H1, before the 2024-08 suasion and 2024-09 controls
AFTER = ("2026-01", "2026-06")  # 2026 H1, the same months two years later
MIN_N = 30  # a cell with fewer records is left blank
MIN_DISTRICT = 100  # districts with at least 100 contracts in 2024 H1

log = logging.getLogger("presale-volume-price")


def records(kind: str) -> pd.DataFrame:
    """Arm's-length residential records of one kind in the study window."""
    df = panel.load()
    df = df[(df["kind"] == kind) & ~df["special"] & (df["date"] >= START) & (df["date"] <= END[kind])]
    if kind == "sale":
        df = df[~df["presale_note"]]  # presale completions are deliveries, not new deals
    df = df.assign(month=df["date"].dt.to_period("M"), year=df["date"].dt.year)
    return df


def priced(df: pd.DataFrame) -> pd.DataFrame:
    """Records with a unit price, cancelled contracts out, 1% tails cut by city and year."""
    df = df[df["price_per_ping"].notna() & ~df["cancelled"]]
    return market.trim(df, "price_per_ping", ["city", "year"])


def within(df: pd.DataFrame, cols: list[str], group: str) -> np.ndarray:
    """Columns demeaned within `group` (the fixed effect), as a float array."""
    x = df[cols].astype(float)
    return (x - x.groupby(df[group].values).transform("mean")).to_numpy()


def index(df: pd.DataFrame, fe: str, controls: list[str]) -> pd.Series:
    """Quality-adjusted log-price index by month: log price on month dummies and `controls`,
    with `fe` absorbed (Frisch-Waugh-Lovell). Returns exp(month effect), 2024 H1 = 100."""
    months = sorted(df["month"].unique())
    dummies = pd.get_dummies(df["month"].astype(str), dtype=float).iloc[:, 1:]  # first month is the base
    work = pd.concat([df[[fe, *controls]].reset_index(drop=True), dummies.reset_index(drop=True)], axis=1)
    work["y"] = np.log(df["price_per_ping"].to_numpy())
    cols = [*controls, *dummies.columns]
    x = within(work, cols, fe)
    y = within(work, ["y"], fe)[:, 0]
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    effect = pd.Series(np.r_[0.0, beta[len(controls) :]], index=[str(m) for m in months])
    level = np.exp(effect)
    base = level[[m for m in level.index if BEFORE[0] <= m <= BEFORE[1]]].mean()
    return 100 * level / base


def presale_index(df: pd.DataFrame) -> pd.Series:
    """Project fixed effects: the same building compared with itself over time."""
    df = df.dropna(subset=["project"]).assign(
        pid=lambda d: d["district"] + "|" + d["project"],
        log_area=lambda d: np.log(d["area_m2"] - d["parking_m2"]),
        rooms_n=lambda d: d["rooms"].clip(0, 5).fillna(0),
    )
    keep = df.groupby("pid")["pid"].transform("size") >= 5
    return index(df[keep], "pid", ["log_area", "rooms_n"])


def sale_index(df: pd.DataFrame) -> pd.Series:
    """District fixed effects with age, age squared, building type and log floor area."""
    df = df.dropna(subset=["age_years"])
    df = df[(df["age_years"] >= 0) & (df["age_years"] <= 60)].assign(
        log_area=lambda d: np.log(d["area_m2"] - d["parking_m2"]),
        age=lambda d: d["age_years"],
        age2=lambda d: d["age_years"] ** 2,
    )
    types = pd.get_dummies(df["home_type"], dtype=float).iloc[:, 1:]
    df = pd.concat([df.reset_index(drop=True), types.reset_index(drop=True)], axis=1)
    return index(df, "district", ["log_area", "age", "age2", *types.columns])


def window(df: pd.DataFrame, span: tuple[str, str]) -> pd.DataFrame:
    m = df["month"].astype(str)
    return df[(m >= span[0]) & (m <= span[1])]


def change(before: float, after: float) -> float:
    return 100 * (after / before - 1) if before and np.isfinite(before) else np.nan


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    OUT.mkdir(exist_ok=True)
    pre, sale = records("presale"), records("sale")
    pre_p, sale_p = priced(pre), priced(sale)

    # 1. monthly counts and raw medians by city
    def monthly(df: pd.DataFrame, dp: pd.DataFrame, name: str) -> pd.DataFrame:
        n = df.groupby(["city", "month"]).size().rename(f"{name}_n")
        med = dp.groupby(["city", "month"])["price_per_ping"].agg(["median", "size"])
        med.loc[med["size"] < MIN_N, "median"] = np.nan
        return pd.concat([n, med["median"].rename(f"{name}_median")], axis=1)

    monthly_tbl = monthly(pre, pre_p, "presale").join(monthly(sale, sale_p, "sale"), how="outer").reset_index()
    monthly_tbl["month"] = monthly_tbl["month"].astype(str)
    monthly_tbl.round(1).to_csv(OUT / "monthly.csv", index=False)

    # 2. quality-adjusted indices by city (2024 H1 = 100)
    rows = []
    for city in sorted(pre_p["city"].unique()):
        p = presale_index(pre_p[pre_p["city"] == city]).rename("presale_index")
        s = sale_index(sale_p[sale_p["city"] == city]).rename("sale_index")
        rows.append(pd.concat([p, s], axis=1).assign(city=city))
        log.info("%s: indices done", city)
    idx = pd.concat(rows).rename_axis("month").reset_index()[["city", "month", "presale_index", "sale_index"]]
    idx.round(2).to_csv(OUT / "index.csv", index=False)

    # 3. 2024 H1 against 2026 H1 by city: volume, raw median, quality-adjusted index
    def city_row(city: str | None) -> dict:
        sel = (lambda d: d) if city is None else (lambda d: d[d["city"] == city])
        out = {"city": city or "Seven markets"}
        for name, df, dp in (("presale", pre, pre_p), ("sale", sale, sale_p)):
            b, a = len(window(sel(df), BEFORE)), len(window(sel(df), AFTER))
            out[f"{name}_n_2024h1"], out[f"{name}_n_2026h1"] = b, a
            out[f"{name}_volume_chg_pct"] = change(b, a)
            mb = window(sel(dp), BEFORE)["price_per_ping"].median()
            ma = window(sel(dp), AFTER)["price_per_ping"].median()
            out[f"{name}_median_chg_pct"] = change(mb, ma)
            if city is not None:
                ix = idx[idx["city"] == city].set_index("month")[f"{name}_index"]
                aft = ix[(ix.index >= AFTER[0]) & (ix.index <= AFTER[1])].mean()
                out[f"{name}_index_chg_pct"] = aft - 100
        return out

    cities = [city_row(c) for c in sorted(pre["city"].unique())] + [city_row(None)]
    pd.DataFrame(cities).round(2).to_csv(OUT / "city_change.csv", index=False)

    # 4. districts: presale volume change against price level and price change
    b, a = window(pre, BEFORE), window(pre, AFTER)
    bp, ap = window(pre_p, BEFORE), window(pre_p, AFTER)
    d = pd.DataFrame(
        {
            "n_2024h1": b.groupby(["city", "district"]).size(),
            "n_2026h1": a.groupby(["city", "district"]).size(),
            "median_2024h1": bp.groupby(["city", "district"])["price_per_ping"].median(),
            "median_2026h1": ap.groupby(["city", "district"])["price_per_ping"].median(),
            "np_2026h1": ap.groupby(["city", "district"]).size(),
        }
    ).fillna({"n_2026h1": 0})
    d = d[d["n_2024h1"] >= MIN_DISTRICT].copy()
    d["volume_chg_pct"] = 100 * (d["n_2026h1"] / d["n_2024h1"] - 1)
    d.loc[d["np_2026h1"] < MIN_N, "median_2026h1"] = np.nan
    d["median_chg_pct"] = 100 * (d["median_2026h1"] / d["median_2024h1"] - 1)
    # price level relative to the city: below 1 = cheaper than the city's median district
    d["price_rel_city"] = d["median_2024h1"] / d.groupby("city")["median_2024h1"].transform("median")
    d = d.drop(columns="np_2026h1").reset_index()
    d.round(3).to_csv(OUT / "district_change.csv", index=False)

    # 5. the two headline correlations, district level (Spearman)
    ok = d.dropna(subset=["median_chg_pct"])
    stats = pd.Series(
        {
            "districts": len(d),
            "districts_with_price": len(ok),
            "share_volume_down_50": float((d["volume_chg_pct"] <= -50).mean()),
            "share_price_down": float((ok["median_chg_pct"] < 0).mean()),
            "spearman_volume_vs_price_level": d["volume_chg_pct"].corr(d["price_rel_city"], method="spearman"),
            "spearman_volume_vs_price_change": ok["volume_chg_pct"].corr(ok["median_chg_pct"], method="spearman"),
            "presale_records": len(pre),
            "sale_records": len(sale),
        }
    )
    stats.to_csv(OUT / "summary.csv", header=["value"])
    log.info("summary:\n%s", stats.to_string())


if __name__ == "__main__":
    main()
