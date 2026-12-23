# ruff: noqa: E501  (HTML templates read best as whole lines)
"""量先崩、價未動 / Volume falls first."""

from __future__ import annotations

import math

from atlas.web import figures as f
from atlas.web.articles.parts import (
    Article,
    bounds,
    fig,
    found,
    hyp,
    per_label,
    pick_one,
    price_files,
    ref,
    second_home,
    signed,
    src_map,
    table,
    three,
    views,
)
from atlas.web.charts import Series, dumbbell_svg, ok
from atlas.web.lang import join, t


def article() -> Article:
    m, change, dchange = f.monthly, f.change, f.dchange
    tot = m[(m["month"] >= "2021-07") & (m["month"] <= "2026-07")].groupby("month")["presale_n"].sum()
    x = list(tot.index)
    per = f.periods(x, 12)
    total = f.responsive(x, [Series("d1", t("Contracts", "契約"), list(tot))], (300, 290, 290), per, zero=True, mark=("2024-09", f.seventh()), xname=str, label=t("Presale contracts signed per month, seven markets", "七大市場每月簽訂的預售屋契約數"))
    qs, vol = f.quarterly_contracts()
    idx = f.index_[f.index_.index >= "2023-01"]
    per2 = f.periods(list(idx.index), 12)
    ix = f.responsive(list(idx.index), [Series(f.KEY[c], f.city(c), list(idx[c])) for c in f.SIX], (310, 300, 300), per2, fmt=lambda v: f"{v:.0f}", ref=(100, t("2024 H1", "2024 上半年")), xname=str, label=t("Quality-adjusted presale price index", "品質調整後預售屋價格指數"))
    rows = [(f.city(c), change.loc[c, "presale_volume_chg_pct"], change.loc[c, "presale_index_chg_pct"]) for c in f.EIGHT]
    trs = []
    for c in [*f.EIGHT, "Seven markets"]:
        r = change.loc[c]
        trs.append([f.city(c), f'{r["presale_n_2024h1"]:,.0f}', f'{r["presale_n_2026h1"]:,.0f}', signed(r["presale_volume_chg_pct"]), signed(r["presale_index_chg_pct"], 1) if ok(r["presale_index_chg_pct"]) else "", signed(r["sale_volume_chg_pct"])])
    more = dchange[dchange["volume_chg_pct"] > 0].sort_values("volume_chg_pct", ascending=False)
    up = join([t(f"{f.DISTRICTS[f.CODE[(r.city, r.district)]]['en']} ({r.city})", f"{f.city(r.city)}{r.district}") for r in more.itertuples()])
    summ = f.read(f.VOLUME, "summary.csv", index_col=0)["value"]
    fall, sale, pc, by = f.FALL_PRE, f.FALL_SALE, f.RISE, change.loc[f.EIGHT, "presale_volume_chg_pct"]
    all_, tp, kh = change.loc["Seven markets"], change.loc["Taipei"], change.loc["Kaohsiung"]
    late = 100 * (f.index_[f.EIGHT].loc["2026-01":"2026-06"].mean() / f.index_[f.EIGHT].loc["2024-10":"2024-12"].mean() - 1)
    north = lambda k: 100 * (tp[k] + change.loc["New Taipei", k]) / all_[k]       # noqa: E731
    assert tot["2024-06"] == tot[:"2024-12"].max() and tot["2024-10":].max() < 4000 and by.idxmax() == "Taipei" and by.idxmin() == "Kaohsiung" and pc.min() > 0
    assert 70 < fall < 80, "the text says three quarters"
    lo, hi, half = f"{pc.min():.0f}", f"{pc.max():.0f}", 100 * summ["share_volume_down_50"]

    monthly = f'<div class="tools" style="margin:0 0 .4rem">{per_label(t("Contracts signed per month", "每月簽約數"))}{f.period_buttons("v-per1", list(per))}</div>{total}'
    each = f'<p class="meta" style="margin-bottom:.6rem">{t("Contracts per quarter, quarterly average of 2024 H1 = 100", "每季簽約數，2024 上半年的季平均 = 100")}</p>{f.multiples(qs, vol)}'
    switch, body = views("v-1", [(t("All seven markets", "七大市場合計"), monthly), (t("Each market", "各市場"), each)])
    f1 = fig(t("Presale contracts since July 2021", "預售屋契約數，2021 年 7 月以來"), body, t("The dashed line marks the seventh round of selective credit controls, September 2024.", "虛線為 2024 年 9 月的第七波選擇性信用管制。"), switch, "views per-all")
    f2 = fig(t("Change in presale contracts by district, 2024 H1 to 2026 H1", "各行政區預售屋契約數變化，2024 上半年至 2026 上半年"),
             f'<div class="mapbox" data-map>{f.region_maps(t("Change in presale contracts by district", "各行政區預售屋契約數變化"))}</div>',
             t("Each patch is one district and the three frames share one scale; hover for the values. The registration does not split Hsinchu City into districts.", "一個色塊是一個行政區，三個區塊使用相同比例尺；滑鼠停留可看數值。實價登錄的新竹市不分區。"),
             f.map_legends(["vol"]), "mapset fixed-vol", src_map())
    f3 = fig(t("Quality-adjusted presale price index, project fixed effects, 2024 H1 = 100", "品質調整後預售屋價格指數，建案固定效果，2024 上半年 = 100"), ix, pick_one(),
             f'<div class="tools">{f.pick_buttons("v-pick", f.SIX)}{f.period_buttons("v-per2", list(per2))}</div>', "pick-all per-all")
    names = (t("contracts", "契約數"), t("price index", "價格指數"))
    f4 = fig(t("Change in contracts and in the price index, 2024 H1 to 2026 H1", "契約數與價格指數的變化，2024 上半年至 2026 上半年"),
             three(lambda w, cls: dumbbell_svg(rows, w, names, cls, t("Change in presale contracts and in the price index by market", "各市場預售屋契約數與價格指數變化"))),
             t("One market per row, volume at the left and price at the right; the distance between the two dots is the gap between volume and price.", "每一列是一個市場，左點為量、右點為價；兩點的距離就是價量背離的幅度。"),
             f'<ul class="fig-legend"><li><i class="dot" style="--k:var(--neg-3)"></i>{t("Presale contracts", "預售屋契約數")}</li><li><i class="dot" style="--k:var(--data-1)"></i>{t("Quality-adjusted presale price index", "品質調整後預售屋價格指數")}</li></ul>')
    t1 = table(t("Volume and price by market, 2024 H1 against 2026 H1", "各市場的量與價，2024 上半年對 2026 上半年"),
               t(["Market", "Presale contracts, 2024 H1", "Presale contracts, 2026 H1", "Change in contracts", "Change in price index", "Change in existing-home sales"],
                 ["市場", "預售屋契約 2024 H1", "預售屋契約 2026 H1", "契約數變化", "價格指數變化", "中古屋買賣變化"]), trs, total=True)

    return Article(
        abstract=t(
            f"In August 2024 the central bank asked banks to manage their property lending, and in September it introduced a seventh round of selective credit controls. From the first half of 2024 to the first half of 2026, presale contracts in the seven markets fell by {fall:.0f}%. Compared with itself, the same project did not become cheaper: prices rose {lo}% to {hi}% by market.",
            f"2024 年 8 月央行道德勸說銀行控管不動產放款，9 月再推出第七波選擇性信用管制。從 2024 年上半年到 2026 年上半年，七大市場的預售屋契約減少 {fall:.0f}%；同一個建案和自己相比，價格沒有下跌，各市場還上漲 {lo}% 到 {hi}%。"),
        background=t(
            f"""<p>After the youth home loan began in August 2023, presale contracts signed in the seven markets rose from {tot['2023-08']:,.0f} a month to {tot['2024-06']:,.0f} in June 2024, and {all_['presale_n_2024h1']:,.0f} were signed in the first half of that year. In August the central bank asked banks to manage their property lending; on 20 September it introduced the seventh round of selective credit controls, and the market cooled at once.</p>
<p>Buyers, developers and banks all ask whether prices follow when volume falls. The median price per ping is easy to misread here: over these two years the presale median of the seven markets rose {all_['presale_median_chg_pct']:.0f}%, mostly because contracts moved towards Taipei and New Taipei, whose share went from {north('presale_n_2024h1'):.0f}% to {north('presale_n_2026h1'):.0f}%. This study therefore compares each project with itself, and measures the adjustment in volume and in price separately.</p>
{hyp("Hypothesis: after the credit tightening, presale contracts fall by more than half and quality-adjusted prices by less than 5%. It was set before estimation.")}""",
            f"""<p>2023 年 8 月新青安貸款上路後，七大市場每月簽訂的預售屋契約從 {tot['2023-08']:,.0f} 份增加到 2024 年 6 月的 {tot['2024-06']:,.0f} 份，上半年合計 {all_['presale_n_2024h1']:,.0f} 份。同年 8 月央行道德勸說銀行控管不動產放款，9 月 20 日再推出第七波選擇性信用管制，市場隨即降溫。</p>
<p>成交量下滑之後，價格會不會跟著下跌，是買方、建商與銀行都在問的問題。直接看每坪單價的中位數容易誤判：七大市場的預售屋單價中位數在這兩年上漲 {all_['presale_median_chg_pct']:.0f}%，主要是因為成交移向雙北，雙北占契約的比例從 {north('presale_n_2024h1'):.0f}% 升到 {north('presale_n_2026h1'):.0f}%。因此本文把同一個建案和自己比較，分開衡量量與價的調整。</p>
{hyp("研究假說：信用緊縮後，預售屋契約量減少一半以上，品質調整後的價格下跌不到 5%。假說在估計之前訂定。")}"""),
        analysis=[
            ("data", t("Data and comparison", "資料與比較方式"), t(
                f"""<p>The data are {summ['presale_records']:,.0f} presale contracts and {summ['sale_records']:,.0f} existing-home sales since January 2019 from the actual price registration, for the six municipalities and Hsinchu City and County. The two periods compared are the first halves of 2024 and 2026; both run from January to June, so seasonal effects cancel out.</p>
<p>The log price per ping is regressed on month, floor area and number of rooms with project fixed effects, which compares earlier and later contracts of the same project. Contracts cancelled later are left out of the price estimate and kept in the count of contracts signed.</p>""",
                f"""<p>資料為實價登錄 2019 年 1 月以來的 {summ['presale_records']:,.0f} 份預售屋契約與 {summ['sale_records']:,.0f} 筆中古屋買賣，範圍是六都與新竹縣市。比較期間取 2024 年上半年與 2026 年上半年，兩段都是一到六月，季節因素可以抵銷。</p>
<p>價格以每坪單價取對數，對月份、坪數與房數做迴歸，並加入建案固定效果，等於只比較同一個建案前後期的契約。已解約的契約不列入價格，但列入簽約量。</p>""")),
            ("contracts", t("Contracts", "契約量"), t(
                f"""<p>From the first half of 2024 to the first half of 2026, presale contracts in the seven markets fell by {fall:.0f}% and existing-home sales by {sale:.0f}%. The fall came after the seventh round: contracts peaked in June 2024, and from October they stayed below 4,000 a month.</p>
{f1}<p>The fall was broad. Of the {len(dchange)} districts with 100 contracts or more in the first half of 2024, {half:.0f}% lost over half of them; contracts rose only in {up}. Among the markets, Taipei fell least, by {-tp['presale_volume_chg_pct']:.0f}%, and Kaohsiung most, by {-kh['presale_volume_chg_pct']:.0f}%.</p>{f2}""",
                f"""<p>從 2024 年上半年到 2026 年上半年，七大市場的預售屋契約減少 {fall:.0f}%，中古屋買賣減少 {sale:.0f}%。減少集中在第七波管制之後：2024 年 6 月契約量達到高點，10 月起每月不到 4,000 份。</p>
{f1}<p>減少的範圍很廣。2024 年上半年簽約 100 份以上的 {len(dchange)} 個行政區中，{half:.0f}% 少了一半以上；只有{up}簽約數增加。各市場之中，台北減少 {-tp['presale_volume_chg_pct']:.0f}%，減幅最小；高雄減少 {-kh['presale_volume_chg_pct']:.0f}%，減幅最大。</p>{f2}""")),
            ("prices", t("Prices", "價格"), t(
                f"""<p>Over the same period, quality-adjusted presale prices moved between {pc.min():+.1f}% and {pc.max():+.1f}% by market; no market fell. Most of the rise came before the end of 2024: from the fourth quarter of 2024 to the first half of 2026, the indices moved only between {late.min():+.1f}% and {late.max():+.1f}%.</p>{f3}""",
                f"""<p>同一段期間，各市場品質調整後的預售屋價格變動介於 {pc.min():+.1f}% 與 {pc.max():+.1f}% 之間，沒有一個市場下跌。漲幅集中在 2024 年底之前：從 2024 年第 4 季到 2026 年上半年，各市場的指數變動只在 {late.min():+.1f}% 與 {late.max():+.1f}% 之間。</p>{f3}""")),
        ],
        findings=found(t(
            ["Volume took the adjustment. Contracts fell by three quarters and prices did not follow, so the hypothesis holds.",
             f"The rise in prices slowed. Since the fourth quarter of 2024 no index has moved by more than {math.ceil(late.abs().max()):.0f}%.",
             f"Districts that lost more volume also had weaker prices, with a rank correlation of {summ['spearman_volume_vs_price_change']:.2f}. The original price level explains almost none of the fall in volume, at {summ['spearman_volume_vs_price_level']:.2f}."],
            ["調整由量承擔。契約量少了四分之三，價格沒有跟著下跌，假說成立。",
             f"價格漲勢放慢。2024 年第 4 季之後，各市場指數的累計變動都不到 {math.ceil(late.abs().max()):.0f}%。",
             f"量減得多的行政區，價格也較弱，等級相關係數為 {summ['spearman_volume_vs_price_change']:.2f}；原本房價高低則幾乎無法解釋量的減幅，相關係數為 {summ['spearman_volume_vs_price_level']:.2f}。"])) + f4 + t1 + t(
            """<p>The pattern fits the theory of credit constraints. Limits on down payments and loan-to-value ratios leave fewer buyers able to close (Stein, 1995), while sellers in no hurry hold their asking prices (Genesove and Mayer, 2001). In the presale market the seller is a developer with a launch schedule and a construction loan, so prices stop rising first, and the adjustment appears in volume, postponed launches and cancellations.</p>
<p>Two limits apply. Developers often raise prices as a project is built, and a project fixed-effect index includes that drift, so it may overstate prices a little. This tightening worked through the quantity of credit: from the second quarter of 2024 to the end of the sample the central bank's policy rate stayed at 2%. The first half of 2026 already includes one small loosening, on 20 March, when the cap on second homes went from 50% to 60%; the next, in September, and the rate rise and further loosening of 18 December came after these data.</p>""",
            """<p>這個型態符合信用限制的理論。頭期款與貸款成數的限制減少了能夠成交的買方（Stein, 1995），不急著賣的賣方則守住開價（Genesove and Mayer, 2001）。預售市場的賣方是有推案時程與建築融資的建商，所以價格先停漲，調整最先出現在成交量、延後推案與解約。</p>
<p>解讀時有兩點限制。建案後期的戶別常隨工程進度調高定價，建案固定效果的指數包含這個漂移，可能略為高估價格。這一波緊縮限制的是信用數量，從 2024 年第 2 季到樣本結束，央行政策利率維持 2%。2026 年上半年已經包含一次小幅放寬，3 月 20 日起第二戶貸款成數由五成調為六成；9 月的再次放寬，以及 12 月 18 日的升息與進一步放寬，都晚於本文資料。</p>"""),
        sources=[price_files(), second_home(), bounds()],
        items=[("PRE.VOL", t("Presale contracts", "預售屋契約數")), ("PRE.PRICE", t("Presale price", "預售屋單價"))],
        refs=[ref("Genesove, D., and Mayer, C.", 2001, "Loss aversion and seller behavior: Evidence from the housing market", "Quarterly Journal of Economics", "116(4), 1233–1260"),
              ref("Stein, J. C.", 1995, "Prices and trading volume in the housing market: A model with down-payment effects", "Quarterly Journal of Economics", "110(2), 379–406")])
