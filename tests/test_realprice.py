"""Real-price parsing against a four-row sample in the publisher's format."""

from pathlib import Path

import pandas as pd
import pytest

from atlas import catalog, realprice

SAMPLE = Path(__file__).parent / "fixtures" / "a_lvr_land_a_sample.csv"


@pytest.mark.parametrize(
    "roc,expected", [("1130515", "2024-05-15"), ("990101", "2010-01-01"), ("0850101", "1996-01-01")]
)
def test_roc_dates(roc, expected):
    assert realprice.roc_to_date(roc) == pd.Timestamp(expected)


@pytest.mark.parametrize("bad", ["abc", "", "11305", "1131345"])
def test_bad_roc_dates_are_missing(bad):
    assert pd.isna(realprice.roc_to_date(bad))


def test_read_and_clean_sample():
    df = realprice.read(SAMPLE, city="taipei")
    assert len(df) == 4
    assert df.loc[1, "special_relationship"]
    assert not df.loc[2, "has_building"]
    assert df.loc[0, "price_per_ping"] == pytest.approx(300000 * 400 / 121)
    age = (pd.Timestamp("2024-05-15") - pd.Timestamp("2011-03-12")).days / 365.25
    assert df.loc[0, "building_age_years"] == pytest.approx(age)
    clean = realprice.clean(df)
    assert list(clean["address"]) == ["臺北市大安區範例路一段1號"]   # special, land-only and bad-date rows dropped


def test_missing_column_fails_fast(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("鄉鎮市區,總價元\nx,y\n大安區,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns missing"):
        realprice.read(bad, city="taipei")


def test_catalogue_is_complete():
    ds = catalog.load()
    assert "real_price" in ds
    assert all(d.licence == "OGDL-Taiwan-1.0" for d in ds.values())
    with pytest.raises(ValueError, match="no download URL"):
        catalog.download(ds["village_boundary"])
