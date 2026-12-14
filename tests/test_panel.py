"""The transaction panel read from a one-city season zip built in the test."""

import zipfile

import pandas as pd
import pytest

from atlas import panel
from atlas.realprice import M2_PER_PING

HEAD = (
    "鄉鎮市區,交易標的,交易年月日,總樓層數,建物型態,主要用途,建築完成年月,建物移轉總面積平方公尺,"
    "建物現況格局-房,總價元,車位移轉總面積(平方公尺),車位總價元,備註,編號"
)
SALES = [
    # parking priced separately: taken out of price and area
    "大安區,房地(土地+建物)+車位,1150115,12,住宅大樓(11層含以上有電梯),住家用,1100101,130,3,32000000,30,2000000,,S1",
    # special relationship: kept, flagged
    "大安區,房地(土地+建物),1150115,5,公寓(5樓含以下無電梯),住家用,0700101,80,2,20000000,0,0,親友間之交易,S2",
    # shop: dropped
    "大安區,房地(土地+建物),1150115,3,店面(店鋪),商業用,0700101,80,0,20000000,0,0,,S3",
    # studio: kept as its own type
    "大安區,房地(土地+建物),1150115,12,套房(1房1廳1衛),住家用,1100101,40,1,9000000,0,0,,S4",
]
PRESALE_HEAD = HEAD.replace("(平方公尺)", "平方公尺") + ",建案名稱,棟及號,解約情形"
PRESALE = [
    "信義區,房地(土地+建物),1150210,20,住宅大樓(11層含以上有電梯),住家用,,100,3,40000000,0,0,,P1,A案,B棟,",
    "信義區,房地(土地+建物),1150210,20,住宅大樓(11層含以上有電梯),住家用,,100,3,40000000,0,0,,P2,A案,C棟,1150301全部解約",
]


def _csv(head: str, rows: list[str]) -> str:
    english = ",".join(f"c{i}" for i in range(head.count(",") + 1))
    return "\n".join([head, english, *rows]) + "\n"


@pytest.fixture
def season(tmp_path):
    path = tmp_path / "season.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(zipfile.ZipInfo("a_lvr_land_a.csv", date_time=(2026, 12, 7, 0, 0, 0)), _csv(HEAD, SALES))
        zf.writestr(zipfile.ZipInfo("a_lvr_land_b.csv", date_time=(2026, 12, 7, 0, 0, 0)), _csv(PRESALE_HEAD, PRESALE))
    return path


TAIPEI = {"a": "Taipei"}


def test_old_header_and_flags(season):
    df = panel.read_season(season, "115S1", TAIPEI)
    sales = df[df["kind"] == "sale"].set_index("serial")
    assert list(sales.index) == ["S1", "S2", "S4"]  # the shop is dropped
    assert sales.loc["S1", "price_per_ping"] == pytest.approx(30_000_000 / (100 / M2_PER_PING))
    assert bool(sales.loc["S2", "special"]) and sales.loc["S4", "home_type"] == "Studio"
    assert (df["written"] == pd.Timestamp("2026-12-07")).all()


def test_cancellation_date(season):
    pre = panel.read_season(season, "115S1", TAIPEI).query("kind == 'presale'").set_index("serial")
    assert not pre.loc["P1", "cancelled"] and pre.loc["P2", "cancelled"]
    assert pre.loc["P2", "cancel_date"] == pd.Timestamp("2026-03-01")
    assert pre.loc["P2", "project"] == "A案"


def test_seasons():
    assert panel.seasons((114, 3), (115, 2)) == ["114S3", "114S4", "115S1", "115S2"]
