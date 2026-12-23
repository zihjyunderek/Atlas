"""The 22 counties and cities, and their transactions in one place.

    uv run python -m atlas.counties

Reads the season files in data/raw/real_price/ (downloaded by `atlas.panel`) for every county and
city, not only the seven markets of `atlas.panel`, and keeps the arm's-length residential sales,
presale contracts and whole-unit leases: one Parquet per season in data/staged/market_tw/ (rebuilt,
not in git). `atlas.items` turns them into the data items of the web pages.
"""

from __future__ import annotations

import logging
import zipfile
from pathlib import Path

import pandas as pd

from atlas import catalog, market, panel

log = logging.getLogger(__name__)

STAGED = catalog.ROOT / "data" / "staged" / "market_tw"
# the publisher's file letter -> the official name
LETTERS = {
    "a": "臺北市", "b": "臺中市", "c": "基隆市", "d": "臺南市", "e": "高雄市", "f": "新北市",
    "g": "宜蘭縣", "h": "桃園市", "i": "嘉義市", "j": "新竹縣", "k": "苗栗縣", "m": "南投縣",
    "n": "彰化縣", "o": "新竹市", "p": "雲林縣", "q": "嘉義縣", "t": "屏東縣", "u": "花蓮縣",
    "v": "臺東縣", "w": "金門縣", "x": "澎湖縣", "z": "連江縣",
}
# down the west coast from north to south, then the east coast from north to south, then the islands
NORTH_TO_SOUTH = [
    "基隆市", "臺北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣", "臺中市", "彰化縣", "南投縣", "雲林縣",
    "嘉義市", "嘉義縣", "臺南市", "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "臺東縣", "澎湖縣", "金門縣", "連江縣",
]
KEEP = [
    "kind", "city", "district", "date", "home_type", "price", "price_per_ping", "floor_m2", "age_years", "cancelled",
]


def rents(path: Path) -> pd.DataFrame | None:
    """Whole-unit leases of every county that names the rental type in this season, or None."""
    with zipfile.ZipFile(path) as zf:
        names = [f"{c}_lvr_land_c.csv" for c in LETTERS]
        have = [n[0] for n in names if n in zf.namelist() and market._has(zf, n, "出租型態")]
        if not have:
            return None
        r = pd.concat([market.rents(zf, c, LETTERS) for c in have], ignore_index=True)
    return r.assign(kind="rent", price_per_ping=r["rent_per_ping"], price=r["rent"], age_years=float("nan"),
                    floor_m2=r["area_m2"] - r["parking_m2"], cancelled=False)[KEEP]


def read_season(path: Path, season: str) -> pd.DataFrame:
    """Sales, presale contracts and leases of all counties in one season's zip."""
    d = panel.read_season(path, season, LETTERS)
    d = d[~d["special"] & ~d["presale_note"]].assign(floor_m2=lambda x: x["area_m2"] - x["parking_m2"])[KEEP]
    r = rents(path)
    return d if r is None else pd.concat([d, r], ignore_index=True)


def load() -> pd.DataFrame:
    """Every staged season in one frame.

    Raises:
        FileNotFoundError: Nothing is staged yet (run `uv run python -m atlas.counties`).
    """
    files = [STAGED / f"{s}.parquet" for s in panel.seasons()]
    missing = [f.stem for f in files if not f.exists()]
    if missing:
        raise FileNotFoundError(f"seasons not staged in {STAGED}: {missing}; run `uv run python -m atlas.counties`")
    return pd.concat((pd.read_parquet(f) for f in files), ignore_index=True)


def main() -> None:
    """Stage every season that is missing; one file per season, so an interrupted run resumes."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    STAGED.mkdir(parents=True, exist_ok=True)
    ds = catalog.load()["real_price"]
    for s in panel.seasons():
        target = STAGED / f"{s}.parquet"
        if not target.exists():
            d = read_season(catalog.newest(ds, season=s) or catalog.download(ds, season=s), s)
            d.to_parquet(target, index=False)
            log.info("%s: %d rows", s, len(d))


if __name__ == "__main__":
    main()
