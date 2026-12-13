"""Sales, presale contracts and rents read from a one-city season zip built in the test."""

import zipfile

import pytest

from atlas import market
from atlas.realprice import M2_PER_PING

SALE_HEAD = ("鄉鎮市區,交易標的,土地位置建物門牌,交易年月日,建物型態,主要用途,建築完成年月,"
             "建物移轉總面積平方公尺,總價元,單價元平方公尺,車位移轉總面積平方公尺,車位總價元,備註")
SALES = [
    # parking priced separately: taken out of price and area
    "大安區,房地(土地+建物)+車位,x,1150115,住宅大樓(11層含以上有電梯),住家用,1100101,130,32000000,0,30,2000000,",
    # parking area without a price: cannot be split, dropped
    "大安區,房地(土地+建物)+車位,x,1150115,住宅大樓(11層含以上有電梯),住家用,1100101,130,32000000,0,30,0,",
    # special relationship: dropped
    "大安區,房地(土地+建物),x,1150115,公寓(5樓含以下無電梯),住家用,0700101,80,20000000,0,0,0,親友間之交易",
    # shop: dropped
    "大安區,房地(土地+建物),x,1150115,店面(店鋪),商業用,0700101,80,20000000,0,0,0,",
    # a presale completion in the existing-sales file: dropped
    "大安區,房地(土地+建物),x,1150115,華廈(10層含以下有電梯),住家用,1140101,80,20000000,0,0,0,預售屋、或土地及建物分件登記案件；",
]
PRESALE_HEAD = SALE_HEAD + ",建案名稱,棟及號,解約情形"
PRESALE = [
    "信義區,房地(土地+建物),x,1150210,住宅大樓(11層含以上有電梯),住家用,,100,40000000,0,0,0,,A案,B棟\"3F,",
    "信義區,房地(土地+建物),x,1150210,住宅大樓(11層含以上有電梯),住家用,,100,40000000,0,0,0,,A案,C棟,1150301全部解約",
]
RENT_HEAD = ("鄉鎮市區,交易標的,租賃年月日,建物型態,主要用途,建物總面積平方公尺,總額元,"
             "車位面積平方公尺,車位總額元,備註,出租型態")
RENTS = [
    "中山區,租賃房屋,1150301,華廈(10層含以下有電梯),住家用,66.1157,30000,0,0,,整棟(戶)出租",
    "中山區,租賃房屋,1150301,公寓(5樓含以下無電梯),住家用,20,12000,0,0,,分租套房",
]


def _csv(head: str, rows: list[str]) -> str:
    english = ",".join(f"c{i}" for i in range(head.count(",") + 1))     # the publisher's second header row
    return "\n".join([head, english, *rows]) + "\n"


@pytest.fixture
def season(tmp_path):
    path = tmp_path / "season.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("a_lvr_land_a.csv", _csv(SALE_HEAD, SALES))
        zf.writestr("a_lvr_land_b.csv", _csv(PRESALE_HEAD, PRESALE))
        zf.writestr("a_lvr_land_c.csv", _csv(RENT_HEAD, RENTS))
    return path


def test_sales_net_out_parking(season):
    with zipfile.ZipFile(season) as zf:
        df = market.sales(zf, "a")
    assert len(df) == 1
    row = df.iloc[0]
    assert row["city"] == "Taipei" and row["home_type"] == "High-rise"
    assert row["price_per_ping"] == pytest.approx(30_000_000 / (100 / M2_PER_PING))
    assert row["age_years"] == pytest.approx(5.04, abs=0.01)


def test_presale_reads_stray_quote_and_drops_cancelled(season):
    with zipfile.ZipFile(season) as zf:
        df = market.sales(zf, "a", presale=True)
    assert len(df) == 1 and df["presale"].all()


def test_rents_keep_whole_units(season):
    with zipfile.ZipFile(season) as zf:
        df = market.rents(zf, "a")
    assert len(df) == 1
    assert df.iloc[0]["rent_per_ping"] == pytest.approx(30_000 / 20, rel=1e-4)


def test_missing_column_fails_fast(tmp_path):
    path = tmp_path / "bad.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("a_lvr_land_a.csv", _csv("鄉鎮市區,總價元", ["大安區,1"]))
    with zipfile.ZipFile(path) as zf, pytest.raises(ValueError, match="columns missing"):
        market.sales(zf, "a")
