"""The data items: town codes, the statistics by place, and the files the Data page reads."""

import csv
import json

import pandas as pd
import pytest
import yaml

from atlas import catalog, counties, items

WEB_DATA = catalog.ROOT / "web" / "data"
SPEC = yaml.safe_load(items.SPEC.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def places():
    return items.Places()


def test_town_codes(places):
    assert places.code("臺北市大安區") == "63000030"
    assert places.code("新竹市") == places.code("新竹市東區") == "10018000"      # the price files do not split it
    assert places.code("雲林縣台西鄉") == places.code("雲林縣臺西鄉")
    assert places.code("臺北市沒有區") is None


def test_every_county_is_listed_once_from_north_to_south():
    order = counties.NORTH_TO_SOUTH
    assert order[:4] == ["基隆市", "臺北市", "新北市", "桃園市"]
    assert sorted(order) == sorted(counties.LETTERS.values()) and len(set(order)) == 22


def test_by_place_counts_every_level_and_blanks_thin_medians():
    d = pd.DataFrame({"town": ["a"] * 40 + ["b"] * 10, "county": ["c"] * 50, "price": [1.0] * 40 + [3.0] * 10})
    n = items.by_place(d, None, "count")["value"]
    assert n.to_dict() == {"a": 40.0, "b": 10.0, "c": 50.0, "TW": 50.0}
    median = items.by_place(d, "price", "median")["value"]
    assert median["a"] == median["TW"] == 1.0
    assert pd.isna(median["b"])                                              # 10 records, under the minimum of 30


def test_rolling_covers_four_quarters():
    d = pd.DataFrame({"town": "a", "county": "c", "q": [items.quarter(2025, q) for q in (1, 2, 3, 4)]})
    r = items.rolling(d, None, "count", items.quarter(2025, 2))
    taiwan = r[r["place"] == "TW"].set_index("period")["value"]
    assert taiwan.to_dict() == {"2025Q2": 2.0, "2025Q4": 4.0, "2026Q2": 2.0}


def test_items_are_described_in_both_languages():
    for ticker in SPEC["items"]:
        zh, en = items.describe(ticker, SPEC)
        assert zh.keys() == en.keys() == {"name", "unit", "theme", "freq", "note", "src"}
        assert all(zh.values()) and all(en.values()), ticker
        assert not any("\u4e00" <= c <= "\u9fff" for c in " ".join(en.values())), ticker


@pytest.mark.parametrize("ticker", list(SPEC["items"]))
def test_page_values_equal_the_csv(ticker):
    text = (WEB_DATA / "js" / f"{ticker}.js").read_text(encoding="utf-8")
    values = json.loads(text[len(f'ATLAS.put("{ticker}",'):text.rindex(")")])
    head = (WEB_DATA / "js" / "catalog.js").read_text(encoding="utf-8").split("ATLAS.cat=", 1)[1].split(";\n", 1)[0]
    periods = next(i for i in json.loads(head) if i["t"] == ticker)["p"]
    seen = 0
    with (WEB_DATA / f"{ticker}.csv").open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            place = {"taiwan": "TW", "county": r["county"], "town": r["code"]}[r["level"]]
            assert values[place][periods.index(r["period"])] == float(r["value"])
            seen += 1
    assert seen == sum(v is not None for row in values.values() for v in row)
