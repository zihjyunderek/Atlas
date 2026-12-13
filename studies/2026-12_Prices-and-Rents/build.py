"""Prices, rents and gross yields of homes in Taiwan's six special municipalities, 2019-2026.

Run from the repository root:

    uv run python studies/2026-12_Prices-and-Rents/build.py

Downloads every season from 2019 Q1 (ROC 108S1) to 2026 Q3 (115S3) into
data/raw/real_price/ (skipped when a season is already there), reads existing sales,
presale contracts and whole-unit leases of the six municipalities (atlas.market), and
writes the summary tables of this study to its data/ folder. Contracts count from
2019-01-01 to 2026-06-30: a contract is registered within 30 days, so the third quarter of
2026 is still incomplete in 115S3. Every number on the study's
page comes from these tables.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from atlas import catalog, market

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"
FIRST, LAST = (108, 1), (115, 3)          # 2019 Q1 to 2026 Q3, the latest season published
END = "2026-06-30"                        # contracts signed in Q3 are still being registered
LATEST = 4                                # the district and age tables use the last four quarters
MIN_N = 30                                # a cell with fewer records is left blank
AGE_BANDS = [0, 5, 10, 20, 30, 40, 100]
AGE_LABELS = ["0-5", "5-10", "10-20", "20-30", "30-40", "40+"]

log = logging.getLogger("prices-and-rents")


def seasons() -> list[str]:
    out, (y, q) = [], FIRST
    while (y, q) <= LAST:
        out.append(f"{y}S{q}")
        y, q = (y, q + 1) if q < 4 else (y + 1, 1)
    return out


def season_file(ds: catalog.Dataset, s: str) -> Path:
    found = sorted(catalog.RAW.glob(f"{ds.key}/*/{ds.key}_season{s}.bin"))
    return found[-1] if found else catalog.download(ds, season=s)


def load() -> dict[str, pd.DataFrame]:
    ds = catalog.load()["real_price"]
    parts: dict[str, list[pd.DataFrame]] = {"sales": [], "presale": [], "rents": []}
    for s in seasons():
        got = market.season(season_file(ds, s))
        for k, v in got.items():
            parts[k].append(v)
        log.info("%s: %s", s, {k: len(v) for k, v in got.items()})
    frames = {k: pd.concat(v, ignore_index=True) for k, v in parts.items()}
    # a record is dated by its contract; keep the study window only
    for k, df in frames.items():
        df = df[(df["date"] >= "2019-01-01") & (df["date"] <= END)].copy()
        df["year"] = df["date"].dt.year
        df["quarter"] = df["date"].dt.to_period("Q").astype(str)
        col = "rent_per_ping" if k == "rents" else "price_per_ping"
        frames[k] = market.trim(df, col, ["city", "year"])
    return frames


def med(df: pd.DataFrame, by: list[str], col: str, name: str) -> pd.DataFrame:
    g = df.groupby(by)[col].agg(["median", "size"]).reset_index()
    g.loc[g["size"] < MIN_N, "median"] = np.nan
    return g.rename(columns={"median": name, "size": f"n_{name}"})


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    OUT.mkdir(exist_ok=True)
    f = load()
    sales, presale, rents = f["sales"], f["presale"], f["rents"]
    last_q = sorted(sales["quarter"].unique())[-LATEST:]
    log.info("latest quarters: %s", last_q)

    # 1. price per ping by city and year, existing homes and presale contracts
    year = med(sales, ["city", "year"], "price_per_ping", "existing").merge(
        med(presale, ["city", "year"], "price_per_ping", "presale"), on=["city", "year"], how="left")
    year = year.merge(med(rents, ["city", "year"], "rent_per_ping", "rent"), on=["city", "year"], how="left")
    year["gross_yield_pct"] = 100 * 12 * year["rent"] / year["existing"]
    base = year[year["year"] == 2019].set_index("city")["existing"]
    year["existing_vs_2019_pct"] = 100 * (year["existing"] / year["city"].map(base) - 1)
    year.round(4).to_csv(OUT / "city_year.csv", index=False)

    # 2. quarterly medians of existing homes
    med(sales, ["city", "quarter"], "price_per_ping", "existing").to_csv(OUT / "city_quarter.csv", index=False)

    # 3. districts over the last four quarters: price, rent, gross yield
    s4, r4 = sales[sales["quarter"].isin(last_q)], rents[rents["quarter"].isin(last_q)]
    dist = med(s4, ["city", "district"], "price_per_ping", "price").merge(
        med(r4, ["city", "district"], "rent_per_ping", "rent"), on=["city", "district"], how="outer")
    dist["gross_yield_pct"] = 100 * 12 * dist["rent"] / dist["price"]
    dist.round(4).to_csv(OUT / "district_latest.csv", index=False)

    # 4. price by building age, last four quarters
    s4 = s4.assign(age=pd.cut(s4["age_years"], AGE_BANDS, labels=AGE_LABELS, right=False))
    age = med(s4.dropna(subset=["age"]), ["city", "age"], "price_per_ping", "price")
    age["vs_newest_pct"] = 100 * (age["price"] / age.groupby("city")["price"].transform("first") - 1)
    age.round(4).to_csv(OUT / "age_profile.csv", index=False)

    # 5. presale against existing homes up to five years old, last four quarters
    p4 = presale[presale["quarter"].isin(last_q)]
    new = s4[s4["age_years"] < 5]
    prem = med(p4, ["city"], "price_per_ping", "presale").merge(
        med(new, ["city"], "price_per_ping", "existing_0_5"), on="city").merge(
        med(s4, ["city"], "price_per_ping", "existing_all"), on="city")
    prem["presale_premium_pct"] = 100 * (prem["presale"] / prem["existing_0_5"] - 1)
    prem.round(4).to_csv(OUT / "presale_premium.csv", index=False)

    log.info("rows with extra fields, kept by their leading fields: %s", market.BAD_ROWS)
    counts = {k: len(v) for k, v in f.items()}
    pd.Series(counts | {"latest_quarters": ", ".join(last_q)}).to_csv(OUT / "records.csv", header=["value"])
    log.info("records after cleaning: %s", counts)


if __name__ == "__main__":
    main()
