"""Home prices in Taiwan and the six municipalities, quarter by quarter, 2013-2026.

Run from the repository root:

    uv run python -m atlas.panel                                 # once: download the seasons
    uv run python studies/2026-12_Price-Trend/build.py

The trend line on the Atlas home page. Reads the existing-home sales of every city and
county in every season (stages them once into data/staged/real_price_tw/, not in git),
keeps arm's-length residential sales with a unit price (parking taken out, as in
`atlas.panel`), cuts the 1% tails by place and year, and writes the median price per ping
by quarter for Taiwan as a whole and for each of the six municipalities. Contracts count
from 2013-01-01 to 2026-06-30 (later contracts are still being filed).
"""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from atlas import catalog, market, panel

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"
CACHE = catalog.ROOT / "data" / "staged" / "real_price_tw"
START, END = "2013-01-01", "2026-06-30"
MIN_N = 30
BUDGET = 150  # seconds per run: staging resumes where it stopped
# Every city and county letter of the real-price files (the publisher's codes).
ALL = {
    "a": "Taipei",
    "b": "Taichung",
    "c": "Keelung",
    "d": "Tainan",
    "e": "Kaohsiung",
    "f": "New Taipei",
    "g": "Yilan",
    "h": "Taoyuan",
    "i": "Chiayi City",
    "j": "Hsinchu County",
    "k": "Miaoli",
    "m": "Nantou",
    "n": "Changhua",
    "o": "Hsinchu City",
    "p": "Yunlin",
    "q": "Chiayi County",
    "t": "Pingtung",
    "u": "Hualien",
    "v": "Taitung",
    "w": "Kinmen",
    "x": "Penghu",
    "z": "Lienchiang",
}
SIX = ["Taipei", "New Taipei", "Taoyuan", "Taichung", "Tainan", "Kaohsiung"]

log = logging.getLogger("price-trend")


def stage() -> bool:
    """Existing-home sales of every place, one compact Parquet per season; True when complete."""
    CACHE.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for s in panel.seasons():
        target = CACHE / f"{s}.parquet"
        if target.exists():
            continue
        if time.time() - t0 > BUDGET:
            log.info("time budget used; run again to stage the rest")
            return False
        path = sorted(catalog.RAW.glob(f"real_price/*/real_price_season{s}.bin"))[-1]
        df = panel.read_season(path, s, ALL)
        df = df[(df["kind"] == "sale") & ~df["special"] & ~df["presale_note"] & df["price_per_ping"].notna()]
        df[["city", "date", "price_per_ping"]].to_parquet(target, index=False)
        log.info("%s: %d sales", s, len(df))
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    if not stage():
        return
    df = pd.concat(pd.read_parquet(p) for p in sorted(CACHE.glob("*.parquet")))
    df = df[(df["date"] >= START) & (df["date"] <= END)]
    df = df.assign(year=df["date"].dt.year, quarter=df["date"].dt.to_period("Q").astype(str))
    df = market.trim(df, "price_per_ping", ["city", "year"])
    rows = []
    for name, part in [("Taiwan", df), *((c, df[df["city"] == c]) for c in SIX)]:
        g = part.groupby("quarter")["price_per_ping"].agg(["median", "size"])
        g.loc[g["size"] < MIN_N, "median"] = np.nan
        rows.append(g.rename(columns={"median": "price", "size": "n"}).assign(place=name).reset_index())
    out = pd.concat(rows)[["place", "quarter", "price", "n"]]
    OUT.mkdir(exist_ok=True)
    out.round(1).to_csv(OUT / "quarterly.csv", index=False)
    log.info("records %d; quarters %s to %s", len(df), out["quarter"].min(), out["quarter"].max())


if __name__ == "__main__":
    main()
