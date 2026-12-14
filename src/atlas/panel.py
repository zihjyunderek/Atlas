"""Transaction panel: every residential sale and presale contract, one row each, all seasons.

The studies that need transaction-level detail (volumes by month, total-price bands,
presale cancellations, project-level price changes) read this panel instead of the season
zips. One staged Parquet file per season, `data/staged/real_price/{season}.parquet`, holds
the existing-home sales (`kind = "sale"`) and presale contracts (`kind = "presale"`) of the
six special municipalities plus Hsinchu County and Hsinchu City, the seven markets where
presale building concentrates.

Compared with `atlas.market`, this panel keeps more and filters less: special-relationship
deals, presale completions in the existing-sales file and cancelled presale contracts stay
in, each with a flag, and each study decides what to drop. Units follow `atlas.market`:
NT$, m2, NT$ per ping with parking taken out.

Cancellations are a snapshot: each season's zip carries the cancellation status known when
the publisher last wrote it (column `written`), so later cancellations of older contracts are
missing until that season is rewritten. Studies treat `written` as a censoring date.

Formats: seasons before 2019 name one column `車位移轉總面積(平方公尺)`; it is renamed to the
current spelling. Presale cancellations (`解約情形`) exist from the 2021 reform onward.
"""

from __future__ import annotations

import logging
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from atlas import catalog, market
from atlas.realprice import M2_PER_PING, SPECIAL, roc_to_date

log = logging.getLogger(__name__)

STAGED = catalog.ROOT / "data" / "staged" / "real_price"
CITIES = market.CITIES | {"j": "Hsinchu County", "o": "Hsinchu City"}
HOME_TYPES = market.HOME_TYPES | {"套房": "Studio"}
FIRST, LAST = (101, 4), (115, 3)  # 2012 Q4, the first season published, to 2026 Q3
PRESALE_NOTE = re.compile(r"預售屋|分件登記")
CANCEL_DATE = re.compile(r"^(\d{6,7})")
COLUMNS = [
    "鄉鎮市區",
    "交易標的",
    "交易年月日",
    "總樓層數",
    "建物型態",
    "主要用途",
    "建築完成年月",
    "建物移轉總面積平方公尺",
    "建物現況格局-房",
    "總價元",
    "車位移轉總面積平方公尺",
    "車位總價元",
    "備註",
    "編號",
]


def _frame(zf: zipfile.ZipFile, letter: str, kind: str, season: str, city: str) -> pd.DataFrame:
    name = f"{letter}_lvr_land_{'b' if kind == 'presale' else 'a'}.csv"
    raw = market._read_csv(zf, name)
    raw.columns = [c.replace("(平方公尺)", "平方公尺") for c in raw.columns]
    market._require(raw, COLUMNS, f"{season}/{name}")
    note = raw["備註"].fillna("")
    num = market._num
    df = pd.DataFrame(
        {
            "kind": kind,
            "season": season,
            "city": city,
            "district": raw["鄉鎮市區"].str.strip(),
            "date": raw["交易年月日"].map(roc_to_date),
            "home_type": pd.Series(pd.NA, index=raw.index, dtype="object"),
            "floors": num(raw["總樓層數"]),
            "rooms": num(raw["建物現況格局-房"]),
            "completed": raw["建築完成年月"].map(roc_to_date),
            "area_m2": num(raw["建物移轉總面積平方公尺"]),
            "price": num(raw["總價元"]),
            "parking_m2": num(raw["車位移轉總面積平方公尺"]).fillna(0.0),
            "parking_price": num(raw["車位總價元"]).fillna(0.0),
            "serial": raw["編號"].str.strip(),
            "project": raw["建案名稱"].str.strip() if "建案名稱" in raw else pd.NA,
            "special": note.str.contains(SPECIAL),
            "presale_note": note.str.contains(PRESALE_NOTE),
            "cancel_note": raw["解約情形"].fillna("").str.strip() if "解約情形" in raw else "",
        }
    )
    label = raw["建物型態"].fillna("")
    for prefix, value in HOME_TYPES.items():
        df.loc[label.str.startswith(prefix), "home_type"] = value
    keep = (
        raw["交易標的"].fillna("").str.contains("建物")
        & raw["主要用途"].fillna("").str.contains("住家用")
        & df["home_type"].notna()
        & df["date"].notna()
        & (df["price"] > 0)
    )
    return df.loc[keep]


def read_season(path: Path, season: str, cities: dict[str, str] = CITIES) -> pd.DataFrame:
    """Residential sales and presale contracts of `cities` (default: the seven markets) in one
    season's zip.

    Raises:
        ValueError: A required column is missing (the publisher changed the format).
    """
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        # the date the publisher last wrote the files: cancellations are known up to about then
        written = max(pd.Timestamp(*i.date_time[:3]) for i in zf.infolist() if i.filename.endswith(".csv"))
        parts = []
        for letter, city in cities.items():
            parts.append(_frame(zf, letter, "sale", season, city))
            if f"{letter}_lvr_land_b.csv" in names:
                parts.append(_frame(zf, letter, "presale", season, city))
    df = pd.concat(parts, ignore_index=True)
    floor = df["area_m2"] - df["parking_m2"]
    split = (df["parking_m2"] <= 0) | (df["parking_price"] > 0)  # parking priced, or none
    df["price_per_ping"] = np.where(
        split & (floor >= 10) & (df["price"] > df["parking_price"]),
        (df["price"] - df["parking_price"]) / (floor / M2_PER_PING),
        np.nan,
    )
    df["age_years"] = (df["date"] - df["completed"]).dt.days / 365.25
    df["cancelled"] = df["cancel_note"].str.len() > 0
    df["cancel_date"] = df["cancel_note"].str.extract(CANCEL_DATE, expand=False).map(roc_to_date)
    df["written"] = written
    return df


def build(raw_files: dict[str, Path], force: bool = False) -> list[Path]:
    """Write one staged Parquet per season; seasons already staged are skipped unless `force`."""
    STAGED.mkdir(parents=True, exist_ok=True)
    out = []
    for season, path in raw_files.items():
        target = STAGED / f"{season}.parquet"
        if force or not target.exists():
            df = read_season(path, season)
            df.to_parquet(target, index=False)
            log.info("%s: %d rows", season, len(df))
        out.append(target)
    return out


def load(columns: list[str] | None = None) -> pd.DataFrame:
    """Every staged season in one frame.

    Raises:
        FileNotFoundError: Nothing is staged yet (run `uv run python -m atlas.panel`).
    """
    files = sorted(STAGED.glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"no staged seasons in {STAGED}; run `uv run python -m atlas.panel`")
    return pd.concat((pd.read_parquet(f, columns=columns) for f in files), ignore_index=True)


def seasons(first: tuple[int, int] = FIRST, last: tuple[int, int] = LAST) -> list[str]:
    """ROC seasons from `first` to `last`, e.g. ['101S4', '102S1', ...]."""
    out, (y, q) = [], first
    while (y, q) <= last:
        out.append(f"{y}S{q}")
        y, q = (y, q + 1) if q < 4 else (y + 1, 1)
    return out


def main() -> None:
    """Download the seasons that are missing into data/raw/ and stage every season."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ds = catalog.load()["real_price"]
    files = {}
    for s in seasons():
        found = sorted(catalog.RAW.glob(f"{ds.key}/*/{ds.key}_season{s}.bin"))
        files[s] = found[-1] if found else catalog.download(ds, season=s)
    build(files)
    log.info("%d seasons staged in %s", len(files), STAGED)


if __name__ == "__main__":
    main()
