"""Housing sales, presale contracts and rents from the real-price files, ready to summarise.

One season of the actual price registration is a zip with three files per city: existing
sales (`{c}_lvr_land_a.csv`), presale contracts (`_b`) and rents (`_c`). This module reads
them for the six special municipalities, keeps arm's-length residential records and puts
every price on one footing: NT$ per ping of floor area, parking excluded.

Parking: when a record lists a parking space with its own price, the space's price and area
are taken out before the unit price is computed. A record with parking area but no parking
price cannot be split, so it is dropped.
"""

from __future__ import annotations

import csv
import io
import re
import warnings
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from atlas.realprice import M2_PER_PING, SPECIAL, roc_to_date

# City letter in the file names -> name used in every output (six special municipalities).
CITIES = {
    "a": "Taipei",
    "f": "New Taipei",
    "h": "Taoyuan",
    "b": "Taichung",
    "d": "Tainan",
    "e": "Kaohsiung",
}
# Residential building types, by the publisher's label prefix.
HOME_TYPES = {"住宅大樓": "High-rise", "華廈": "Mid-rise", "公寓": "Walk-up", "透天厝": "House"}
# Notes that mark a record as not an ordinary sale of an existing home.
NOT_ORDINARY = re.compile(r"預售屋|分件登記|僅車位|毛胚")


# Rows of the last files read that had more fields than the header, by file name.
BAD_ROWS: dict[str, int] = {}


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def _read_csv(zf: zipfile.ZipFile, name: str) -> pd.DataFrame:
    # The files do not quote fields, and a few rows carry a stray quote or comma in free text
    # (a building number typed as `B棟"1-9F號`): quotes are read as text, and a row with too
    # many fields keeps its leading ones, where every column this module reads sits except
    # the presale cancellation note. Such rows are counted in BAD_ROWS.
    def keep_leading(fields: list[str]) -> list[str]:
        BAD_ROWS[name] = BAD_ROWS.get(name, 0) + 1
        return fields

    with zf.open(name) as fh:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", pd.errors.ParserWarning)
            return pd.read_csv(io.TextIOWrapper(fh, encoding="utf-8-sig"), dtype=str, skiprows=[1],
                               quoting=csv.QUOTE_NONE, engine="python", on_bad_lines=keep_leading)


def _home_type(label: pd.Series) -> pd.Series:
    out = pd.Series(pd.NA, index=label.index, dtype="object")
    for prefix, name in HOME_TYPES.items():
        out[label.fillna("").str.startswith(prefix)] = name
    return out


def _require(df: pd.DataFrame, cols: list[str], where: str) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError(f"{where}: columns missing {missing}; the publisher changed the format")


def sales(zf: zipfile.ZipFile, letter: str, presale: bool = False) -> pd.DataFrame:
    """Arm's-length residential sales of one city in one season, NT$ per ping without parking.

    Raises:
        ValueError: A required column is missing (the file format changed).
    """
    name = f"{letter}_lvr_land_{'b' if presale else 'a'}.csv"
    raw = _read_csv(zf, name)
    cols = ["鄉鎮市區", "交易標的", "交易年月日", "建物型態", "主要用途", "建築完成年月",
            "建物移轉總面積平方公尺", "總價元", "車位移轉總面積平方公尺", "車位總價元", "備註"]
    _require(raw, cols, name)
    note = raw["備註"].fillna("")
    df = pd.DataFrame({
        "city": CITIES[letter],
        "district": raw["鄉鎮市區"].str.strip(),
        "date": raw["交易年月日"].map(roc_to_date),
        "home_type": _home_type(raw["建物型態"]),
        "completed": raw["建築完成年月"].map(roc_to_date),
        "area_m2": _num(raw["建物移轉總面積平方公尺"]),
        "price": _num(raw["總價元"]),
        "parking_m2": _num(raw["車位移轉總面積平方公尺"]).fillna(0.0),
        "parking_price": _num(raw["車位總價元"]).fillna(0.0),
    })
    keep = (
        raw["交易標的"].fillna("").str.contains("建物")
        & raw["主要用途"].fillna("").str.contains("住家用")
        & df["home_type"].notna()
        & ~note.str.contains(SPECIAL)
        & df["date"].notna()
        & ~((df["parking_m2"] > 0) & (df["parking_price"] <= 0))
    )
    if presale:
        keep &= raw.get("解約情形", pd.Series("", index=raw.index)).fillna("").eq("")
    else:
        keep &= ~note.str.contains(NOT_ORDINARY)
    df = df.loc[keep].copy()
    floor = df["area_m2"] - df["parking_m2"]
    df["price_per_ping"] = (df["price"] - df["parking_price"]) / (floor / M2_PER_PING)
    df["age_years"] = (df["date"] - df["completed"]).dt.days / 365.25
    df["presale"] = presale
    ok = (floor >= 10) & (df["price"] > df["parking_price"]) & np.isfinite(df["price_per_ping"])
    return df.loc[ok].reset_index(drop=True)


def rents(zf: zipfile.ZipFile, letter: str, cities: dict[str, str] = CITIES) -> pd.DataFrame:
    """Whole-unit residential leases of one city in one season, NT$ per ping per month.

    Raises:
        ValueError: A required column is missing (the file format changed).
    """
    name = f"{letter}_lvr_land_c.csv"
    raw = _read_csv(zf, name)
    cols = ["鄉鎮市區", "租賃年月日", "建物型態", "主要用途", "建物總面積平方公尺", "總額元",
            "車位面積平方公尺", "車位總額元", "備註", "出租型態"]
    _require(raw, cols, name)
    df = pd.DataFrame({
        "city": cities[letter],
        "district": raw["鄉鎮市區"].str.strip(),
        "date": raw["租賃年月日"].map(roc_to_date),
        "home_type": _home_type(raw["建物型態"]),
        "area_m2": _num(raw["建物總面積平方公尺"]),
        "rent": _num(raw["總額元"]),
        "parking_m2": _num(raw["車位面積平方公尺"]).fillna(0.0),
        "parking_rent": _num(raw["車位總額元"]).fillna(0.0),
    })
    keep = (
        raw["出租型態"].fillna("").str.startswith("整棟")
        & raw["主要用途"].fillna("").str.contains("住家用")
        & df["home_type"].notna()
        & ~raw["備註"].fillna("").str.contains(SPECIAL)
        & df["date"].notna()
        & ~((df["parking_m2"] > 0) & (df["parking_rent"] <= 0))
    )
    df = df.loc[keep].copy()
    floor = df["area_m2"] - df["parking_m2"]
    df["rent_per_ping"] = (df["rent"] - df["parking_rent"]) / (floor / M2_PER_PING)
    ok = (floor >= 10) & (df["rent"] > df["parking_rent"]) & np.isfinite(df["rent_per_ping"])
    return df.loc[ok].reset_index(drop=True)


def _has(zf: zipfile.ZipFile, name: str, column: str) -> bool:
    """Whether a file's header names `column`; leases before 2021 carry no rental type, so a
    whole unit cannot be told from a room and those seasons give no rents."""
    with zf.open(name) as fh:
        return column in fh.readline().decode("utf-8-sig")


def season(path: Path) -> dict[str, pd.DataFrame]:
    """Sales, presale contracts and rents of the six municipalities in one season's zip."""
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        out = {"sales": [], "presale": [], "rents": []}
        for letter in CITIES:
            out["sales"].append(sales(zf, letter))
            if f"{letter}_lvr_land_b.csv" in names:
                out["presale"].append(sales(zf, letter, presale=True))
            if f"{letter}_lvr_land_c.csv" in names and _has(zf, f"{letter}_lvr_land_c.csv", "出租型態"):
                out["rents"].append(rents(zf, letter))
    return {k: pd.concat(v, ignore_index=True) if v else pd.DataFrame() for k, v in out.items()}


def trim(df: pd.DataFrame, col: str, by: list[str], q: float = 0.01) -> pd.DataFrame:
    """Drop the lowest and highest `q` of `col` within each group (typing errors, odd deals)."""
    lo = df.groupby(by)[col].transform(lambda s: s.quantile(q))
    hi = df.groupby(by)[col].transform(lambda s: s.quantile(1 - q))
    return df[(df[col] >= lo) & (df[col] <= hi)]
