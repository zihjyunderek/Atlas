"""Actual price registration (實價登錄) files: parse, clean and standardise.

The open-data CSV of each city and transaction type has two header rows: Chinese names,
then English names. This module reads the Chinese row (the stable one), keeps building
transactions, converts ROC dates and units, and flags special-relationship sales.

Units: prices in NT$, areas in m2; `price_per_ping` uses 1 ping = 400/121 m2.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

M2_PER_PING = 400.0 / 121.0          # 1 ping = 3.30579 m2

COLUMNS = {
    "鄉鎮市區": "district",
    "交易標的": "subject",
    "土地位置建物門牌": "address",
    "交易年月日": "trade_date_roc",
    "建物型態": "building_type",
    "建築完成年月": "completed_roc",
    "建物移轉總面積平方公尺": "building_area_m2",
    "總價元": "total_price",
    "單價元平方公尺": "unit_price_m2",
    "車位總價元": "parking_price",
    "備註": "note",
}
SPECIAL = re.compile(r"親友|員工|特殊關係|二親等|關係人")


def roc_to_date(value) -> pd.Timestamp | pd.NaT:
    """ROC date 'YYYMMDD' or 'YYMMDD' (e.g. '1130515' -> 2024-05-15); NaT if malformed."""
    s = str(value).strip()
    if not s.isdigit() or len(s) not in (6, 7):
        return pd.NaT
    year, month, day = int(s[:-4]) + 1911, int(s[-4:-2]), int(s[-2:])
    try:
        return pd.Timestamp(year=year, month=month, day=day)
    except ValueError:
        return pd.NaT


def read(path: Path, city: str) -> pd.DataFrame:
    """One raw CSV (Chinese header row, English row second) as a clean frame.

    Raises:
        ValueError: A required column is missing (the file format changed).
    """
    raw = pd.read_csv(path, dtype=str, skiprows=[1], encoding="utf-8-sig")
    missing = [c for c in COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"{path.name}: columns missing {missing}; the publisher changed the format")
    df = raw[list(COLUMNS)].rename(columns=COLUMNS)
    df.insert(0, "city", city)
    df["trade_date"] = df.pop("trade_date_roc").map(roc_to_date)
    df["completed"] = df.pop("completed_roc").map(roc_to_date)
    for col in ("building_area_m2", "total_price", "unit_price_m2", "parking_price"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["special_relationship"] = df["note"].fillna("").str.contains(SPECIAL)
    df["has_building"] = df["subject"].fillna("").str.contains("建物")
    df["building_age_years"] = (df["trade_date"] - df["completed"]).dt.days / 365.25
    df["price_per_ping"] = df["unit_price_m2"] * M2_PER_PING
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Arm's-length building sales with a valid date, area and price."""
    keep = (
        df["has_building"]
        & ~df["special_relationship"]
        & df["trade_date"].notna()
        & (df["building_area_m2"] > 0)
        & (df["total_price"] > 0)
        & np.isfinite(df["unit_price_m2"])
    )
    return df.loc[keep].reset_index(drop=True)
