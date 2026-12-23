# ruff: noqa: E501  (HTML templates read best as whole lines)
"""六都房價、租金與租金收益率 / Prices, rents and yields."""

from __future__ import annotations

from atlas.web import figures as f
from atlas.web.articles.parts import (
    Article,
    bounds,
    fig,
    found,
    hyp,
    pct,
    pick_one,
    price_files,
    signed,
    src_map,
    table,
    three,
)
from atlas.web.charts import Series, bars_svg, cells_svg
from atlas.web.lang import t


def article() -> Article:
    cy = f.cyear.set_index(["city", "year"])
    cq = f.read(f.PRICES, "city_quarter.csv").pivot(index="quarter", columns="city", values="existing")
    age = f.read(f.PRICES, "age_profile.csv").pivot(index="city", columns="age", values="vs_newest_pct").loc[f.SIX]
    prem = f.read(f.PRICES, "presale_premium.csv").set_index("city")["presale_premium_pct"].sort_values(ascending=False)
    n = f.read(f.PRICES, "records.csv", index_col=0)["value"].loc[["sales", "presale", "rents"]].astype(int)
    six = [f.city(c) for c in f.SIX]
    x = list(cq.index)
    per = f.periods(x, 4)
    lines = f.responsive(x, [Series(f.KEY[c], f.city(c), list(cq[c])) for c in f.SIX], (330, 310, 320), per, fmt=lambda v: f"{v / 1000:,.0f}", change=True, mark=(f.MARK_QUARTER, f.seventh()), label=t("Median price per ping of existing homes by quarter, six municipalities", "六都各季中古屋每坪單價中位數"))
    f1 = fig(t("Median price per ping of existing homes by quarter, NT$ thousand", "各季中古屋每坪單價中位數，千元"), lines, t("Each line ends with the last quarter's price and its change over the period picked.", "線尾為最後一季的單價，以及所選期間的漲跌幅。"),
             f'<div class="tools">{f.pick_buttons("p-pick", f.SIX)}{f.period_buttons("p-per", list(per))}</div>', "pick-all per-all")
    chg = f.cyear.pivot(index="city", columns="year", values="existing_vs_2019_pct").loc[f.SIX, 2020:]
    f2 = fig(t("Price per ping of existing homes against 2019, %", "中古屋每坪單價較 2019 年的漲幅，%"),
             three(lambda w, cls: cells_svg(six, [str(y) for y in chg.columns], chg.to_numpy().tolist(), (10, 25, 40, 55), ("k1", "k2", "k3", "k4", "k5"), lambda v: f"{v:+.0f}", w, cls, t("Price per ping against 2019, six municipalities", "六都每坪單價較 2019 年的漲幅"))), t("2026 is the first half of the year.", "2026 年為上半年。"))
    ys = [str(y) for y in f.yield_.index]
    yl = f.responsive(ys, [Series(f.KEY[c], f.city(c), list(f.yield_[c])) for c in f.SIX], (290, 280, 290), {"all": 0}, fmt=lambda v: f"{v:.2f}%", xname=str, label=t("Gross rental yield, six municipalities", "六都毛租金收益率"))
    f3 = fig(t("Gross rental yield, 2023 to the first half of 2026", "毛租金收益率，2023 至 2026 年上半年"), yl, pick_one(), f'<div class="tools">{f.pick_buttons("p-pick2", f.SIX)}</div>', "pick-all per-all")
    keys = ["yield", "price"]
    f4 = fig(t("Gross rental yield and price per ping by district, 2025 Q3 to 2026 Q2", "各行政區的毛租金收益率與單價，2025 年第 3 季至 2026 年第 2 季"),
             f'<div class="mapbox" data-map>{f.region_maps(t("Gross rental yield and price per ping by district", "各行政區的毛租金收益率與單價"))}</div>', t("Each patch is one district; hover for the values.", "一個色塊是一個行政區；滑鼠停留可看數值。"),
             f'<div class="tools">{f.measure_buttons("p-meas", keys)}</div>{f.map_legends(keys)}', "mapset", src_map())
    f5 = fig(t("Presale price per ping above existing homes up to five years old", "預售屋每坪單價高於屋齡五年內中古屋的幅度"),
             three(lambda w, cls: bars_svg([(f.city(c), v) for c, v in prem.items()], w, lambda v: f"{v:.0f}%", 46, cls, t("Presale premium over new existing homes", "預售屋相對新中古屋的溢價"))), t("Medians of 2025 Q3 to 2026 Q2.", "2025 年第 3 季至 2026 年第 2 季的中位數相比。"))
    cols = ["5-10", "10-20", "20-30", "30-40", "40+"]
    heads = t(["5 to 10", "10 to 20", "20 to 30", "30 to 40", "Over 40"], ["5 至 10 年", "10 至 20", "20 至 30", "30 至 40", "40 以上"])
    f6 = fig(t("Price per ping by building age in years, against homes up to five years old, %", "各屋齡的每坪單價，與屋齡五年內相比，%"),
             three(lambda w, cls: cells_svg(six, heads, age[cols].to_numpy().tolist(), (-40, -30, -20, -10), ("n5", "n4", "n3", "n2", "n1"), lambda v: f"{v:+.0f}", w, cls, t("Price gap by building age", "各屋齡的單價差距"))), t("2025 Q3 to 2026 Q2.", "2025 年第 3 季至 2026 年第 2 季。"))
    up = chg[2026].sort_values(ascending=False)
    rent = lambda c: 100 * (cy.loc[(c, 2026), "rent"] / cy.loc[(c, 2023), "rent"] - 1)       # noqa: E731
    px = lambda c: 100 * (cy.loc[(c, 2026), "existing"] / cy.loc[(c, 2023), "existing"] - 1)  # noqa: E731
    kpeak, kdrop = cy.loc[("Kaohsiung", 2024), "existing"], -100 * (cy.loc[("Kaohsiung", 2025), "existing"] / cy.loc[("Kaohsiung", 2024), "existing"] - 1)
    tpe = f.dlatest[f.dlatest["city"] == "Taipei"].dropna(subset=["gross_yield_pct"]).sort_values("gross_yield_pct")
    (lo, lo_y), (hi, hi_y) = ((f.CODE[("Taipei", r["district"])], r["gross_yield_pct"]) for r in (tpe.iloc[0], tpe.iloc[-1]))
    lo, hi = (f.DISTRICTS[c][t("en", "name")] for c in (lo, hi))
    y3, y4, y6 = (f.yield_.loc[y] for y in (2023, 2024, 2026))
    others = [c for c in f.SIX if c != "Taipei"]
    old = age["30-40"]
    assert (y6[others] > y4[others]).all() and y6["Taipei"] < f.yield_.loc[2025, "Taipei"] < y4["Taipei"] and (f.yield_[others].idxmin() == 2024).all() and (y6 < y3)[f.SIX].all() and y6[f.SIX].idxmin() == "Taipei"
    assert list(up.index[:2]) == ["Tainan", "Kaohsiung"] and up.index[-1] in ("Taipei", "Taichung") and all(rent(c) < px(c) for c in f.SIX) and prem.min() > 0 and prem.index[0] == "Taichung" and prem.index[-1] == "Taipei"
    assert old.max() < -33 and all(cy.loc[("Kaohsiung", 2024), "existing"] >= cy.loc[("Kaohsiung", y), "existing"] for y in range(2019, 2027))
    t1 = table(t("Prices, rents and presale premium of the six municipalities", "六都的房價、租金與預售屋溢價"),
               t(["City", "Price, 2019", "Price, 2026 H1", "Change", "Rent, 2026 H1", "Yield, 2023", "Yield, 2026", "Presale premium"], ["城市", "2019 年單價", "2026 上半年單價", "漲幅", "2026 上半年租金", "收益率 2023", "收益率 2026", "預售屋溢價"]),
               [[f.city(c), f"{cy.loc[(c, 2019), 'existing'] / 1000:,.0f}", f"{cy.loc[(c, 2026), 'existing'] / 1000:,.0f}", signed(chg.loc[c, 2026]), f"{cy.loc[(c, 2026), 'rent']:,.0f}", pct(y3[c], 2), pct(y6[c], 2), pct(prem[c])] for c in f.SIX],
               cap=t("Prices are NT$ thousand per ping and rents NT$ per ping a month; all are medians.", "單價為每坪千元，租金為每坪每月元，皆為中位數。"))
    u = {c: f"{up[c]:.0f}%" for c in f.SIX}

    return Article(
        abstract=t(
            f"From 2019 to the first half of 2026, the median price per ping of existing homes rose {u['Tainan']} in Tainan, {u['Kaohsiung']} in Kaohsiung and {u['Taipei']} in Taipei. Rents rose more slowly than prices, and gross yields have fallen in all six municipalities since 2023, to {y6['Taipei']:.2f}% in Taipei. Over the last four quarters presale homes cost {prem.min():.0f}% to {prem.max():.0f}% more per ping than existing homes up to five years old.",
            f"從 2019 年到 2026 年上半年，中古屋每坪單價中位數在台南上漲 {u['Tainan']}，高雄上漲 {u['Kaohsiung']}，台北上漲 {u['Taipei']}。租金漲得比房價慢，2023 年以來六都的毛租金收益率全部下降，台北降到 {y6['Taipei']:.2f}%。最近四季，預售屋單價比屋齡五年內的中古屋高 {prem.min():.0f}% 到 {prem.max():.0f}%。"),
        background=t(
            f"""<p>Home prices have risen in all six municipalities since 2019, by different amounts; the gaps between prices and rents, and between new and old homes, differ as well. Prices alone cannot say how much dearer buying has become compared with renting; rents, presale contracts and building age show which homes the rise fell on.</p>
<p>This study reads the sales, presale and lease files of the actual price registration with one set of cleaning rules, for figures that can be compared across the six municipalities and serve as the baseline of the studies that follow.</p>
{hyp("Research questions: how far has each municipality's price risen since 2019, have rents kept up, and how wide are the price gaps between presale homes and existing homes of different ages? The study is descriptive and tests no hypothesis.")}""",
            f"""<p>2019 年之後六都房價普遍上漲，但各城市的漲幅不同，租金與新舊屋的價差也不同。只看房價，無法判斷買房相對於租房變得多貴；把租金、預售屋與屋齡放在一起，才能看出漲幅落在哪些房子上。</p>
<p>本文讀取實價登錄的買賣、預售屋與租賃三種登錄，用同一套清理規則算出六都可以互相比較的數字，作為後續專題的基準。</p>
{hyp("研究問題：六都房價自 2019 年以來各漲多少，租金有沒有跟上，以及預售屋和不同屋齡的房子價差有多大。本文為描述性研究，沒有預設假說。")}"""),
        analysis=[
            ("data", t("Data and cleaning", "資料與清理方式"), t(
                f"""<p>The data are {n['sales']:,.0f} existing-home sales, {n['presale']:,.0f} presale contracts and {n['rents']:,.0f} whole-unit leases signed from January 2019 to June 2026. Ordinary residential deals are kept; special-relationship deals, parking sold alone and cancelled presale contracts are left out, and the highest and lowest 1% of unit prices are cut by city and year.</p>
<p>The price per ping takes out the price and area of parking and divides by the registered floor area. Gross yield is twelve months of the median rent per ping over the median price per ping. Lease files before 2021 do not state the type of letting, and whole units are numerous enough only from 2023, so rents and yields start in 2023. Medians from fewer than 30 records are not shown.</p>""",
                f"""<p>資料為 2019 年 1 月至 2026 年 6 月簽約的 {n['sales']:,.0f} 筆中古屋買賣、{n['presale']:,.0f} 份預售屋契約與 {n['rents']:,.0f} 筆整戶租賃。保留一般買賣的住宅，排除特殊關係交易、單獨的車位買賣與已解約的預售屋契約，並依城市與年度剔除單價最高與最低各 1%。</p>
<p>單價先扣除車位的價格與面積，再除以登記面積，以每坪計算。毛租金收益率為十二個月的每坪租金中位數除以每坪單價中位數。2021 年以前的租賃登錄沒有標示出租型態，整戶租賃到 2023 年才有足夠筆數，所以租金與收益率從 2023 年開始。少於 30 筆的中位數不列出。</p>""")),
            ("price", t("Prices", "房價"), t(
                f"""<p>From 2019 to the first half of 2026 prices rose {u['Tainan']} in Tainan and {u['Kaohsiung']} in Kaohsiung, against {u['Taoyuan']} in Taoyuan, {u['New Taipei']} in New Taipei, {u['Taipei']} in Taipei and {u['Taichung']} in Taichung. Kaohsiung peaked at NT${kpeak / 1000:,.0f} thousand per ping in 2024 and fell {kdrop:.0f}% in 2025.</p>{f1}{f2}""",
                f"""<p>從 2019 年到 2026 年上半年，台南上漲 {u['Tainan']}，高雄上漲 {u['Kaohsiung']}，高於桃園的 {u['Taoyuan']}、新北的 {u['New Taipei']}、台北的 {u['Taipei']} 與台中的 {u['Taichung']}。高雄在 2024 年達到每坪 {kpeak / 1000:,.0f} 千元的高點，2025 年回落 {kdrop:.0f}%。</p>{f1}{f2}""")),
            ("rent", t("Rents and yields", "租金與收益率"), t(
                f"""<p>From 2023 to the first half of 2026 the median rent in Taipei rose {rent('Taipei'):.1f}% and prices {px('Taipei'):.0f}%; in the other five municipalities too, prices rose more than rents. Gross yields therefore fell in all six: from {y3['Taipei']:.2f}% to {y6['Taipei']:.2f}% in Taipei, and from {y3['Taichung']:.2f}% to {y6['Taichung']:.2f}% in Taichung. Most reached their low in 2024 and have since recovered a little, except Taipei, where the yield kept falling.</p>{f3}
<p>The gaps within one city are wide as well. Across Taipei's districts the yield runs from {lo_y:.2f}% in {lo} to {hi_y:.2f}% in {hi}.</p>{f4}""",
                f"""<p>2023 年到 2026 年上半年，台北的租金中位數上漲 {rent('Taipei'):.1f}%，房價上漲 {px('Taipei'):.0f}%；其他五個城市也都是房價漲得比租金多。六都的毛租金收益率因此全部下降，台北從 {y3['Taipei']:.2f}% 降到 {y6['Taipei']:.2f}%，台中從 {y3['Taichung']:.2f}% 降到 {y6['Taichung']:.2f}%。低點多在 2024 年，之後除了台北持續下降，其他城市都略有回升。</p>{f3}
<p>同一個城市內的差距也很大。台北各行政區的收益率，從{lo}的 {lo_y:.2f}% 到{hi}的 {hi_y:.2f}%。</p>{f4}""")),
            ("age", t("Presale homes and building age", "預售屋與屋齡"), t(
                f"""<p>Over the last four quarters presale homes cost more per ping than existing homes up to five years old in every municipality: {prem['Taichung']:.0f}% more in Taichung and {prem['Taipei']:.0f}% more in Taipei. Price falls with age almost everywhere: homes 30 to 40 years old sell for {-old.max():.0f}% to {-old.min():.0f}% less than those up to five years old.</p>{f5}{f6}""",
                f"""<p>最近四季，每個城市的預售屋單價都高於屋齡五年內的中古屋，台中高 {prem['Taichung']:.0f}%，台北高 {prem['Taipei']:.0f}%。屋齡越高，單價大致越低：屋齡 30 到 40 年的房子，比五年內的房子低 {-old.max():.0f}% 到 {-old.min():.0f}%。</p>{f5}{f6}""")),
        ],
        findings=found(t(
            [f"The south rose most. Tainan and Kaohsiung are up {u['Tainan']} and {u['Kaohsiung']} since 2019; Kaohsiung has come down since 2024.",
             f"Rents did not keep up. Gross yields are below 2023 in all six municipalities; since 2024 only Taipei's has kept falling, to {y6['Taipei']:.2f}%, the lowest of the six.",
             "Presale homes are priced above new existing homes, most of all in Taichung, and homes over 30 years old sell for about a third less than new ones, or lower still."],
            [f"南部漲幅最大。台南與高雄自 2019 年以來分別上漲 {u['Tainan']} 與 {u['Kaohsiung']}，高雄在 2024 年之後回落。",
             f"租金沒有跟上房價，六都的毛租金收益率都低於 2023 年；2024 年之後只有台北繼續下降，為 {y6['Taipei']:.2f}%，也是六都最低。",
             "預售屋的定價高於新中古屋，台中的差距最大；屋齡 30 年以上的房子，價格比新屋低三分之一左右或更多。"])) + t1 + t(
            """<p>A lower yield means that buyers pay more for the same rent, and that the return on a home depends more on later prices. The presale premium shows how much more buyers pay for a new home still being built and paid for over a longer time; it also includes differences in location and product between projects.</p>
<p>Three limits apply. Medians move with the mix of places and home types sold, so they are not the change in value of one home; no adjustment for quality is made here. Gross yields are before tax, repairs and vacancy. The lease files mostly hold cases handled by agents and rental companies, and cover only part of the rental market.</p>""",
            """<p>收益率下降代表買方為同樣的租金付出更高的價格，買房的報酬更依賴日後的房價。預售屋的溢價則反映買方願意為付款期長、尚未完工的新屋多付多少，也包含建案地點與產品的差異。</p>
<p>解讀時有三點限制。中位數會隨成交地區與房型的組成變動，不等於同一間房子的漲幅，本文也沒有做品質調整。毛租金收益率未扣除稅費、修繕與空置。租賃登錄以仲介與租賃住宅服務業經手的案件為主，只涵蓋部分租屋市場。</p>"""),
        sources=[price_files("2019 Q1", 31), bounds()],
        items=[("SALE.PRICE", t("Existing-home price", "中古屋單價")), ("RENT.PING", t("Whole-unit rent", "整戶租金")), ("RENT.YIELD", t("Gross rental yield", "毛租金收益率")), ("SALE.AGE", t("Building age at sale", "成交屋齡"))],
        refs=[])
