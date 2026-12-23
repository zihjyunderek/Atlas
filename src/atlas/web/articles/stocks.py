# ruff: noqa: E501  (HTML templates read best as whole lines)
"""股強房弱 / Stocks up, homes down?"""

from __future__ import annotations

import numpy as np

from atlas.web import figures as f
from atlas.web.articles.parts import (
    Article,
    fig,
    found,
    hyp,
    per_label,
    price_files,
    ref,
    second_home,
    src,
    table,
    three,
    views,
)
from atlas.web.charts import Series, interval_svg
from atlas.web.lang import t


def article() -> Article:
    source = src() + t(" TAIEX: Taiwan Stock Exchange.", "加權指數：臺灣證券交易所。")
    half = f.read(f.STOCKS, "first_half_by_year.csv").set_index("year").loc[2026]
    lev = f.read(f.STOCKS, "level_model.csv").set_index(["series", "term"])
    lp = f.read(f.STOCKS, "local_projections.csv").set_index(["series", "h"])
    corr = f.read(f.STOCKS, "rolling_correlation.csv").dropna(subset=["sale"])
    m = f.stocks[(f.stocks["month"] >= "2013-01") & (f.stocks["month"] <= "2026-06-30")]
    base = m[m["month"].str.startswith("2019")]
    x = [d[:7] for d in m["month"]]
    per = f.periods(x, 12)
    taiex, homes, presales = t("TAIEX", "加權指數"), t("Existing-home sales", "中古屋買賣"), t("Presale contracts", "預售屋契約")
    lines = f.responsive(x, [Series("d3", taiex, list(100 * m["taiex"] / base["taiex"].mean())), Series("d1", homes, list(100 * m["sale"] / base["sale"].mean()))], (310, 300, 300), per, zero=True, mark=("2024-09", f.seventh()), xname=str,
                         label=t("The TAIEX and existing-home sales, 2019 average = 100", "加權指數與中古屋買賣量，2019 年平均 = 100"))
    cx = [d[:7] for d in corr["month"]]
    roll = f.responsive(cx, [Series("d1", homes, list(corr["sale"]))], (290, 280, 280), {"all": 0}, fmt=lambda v: f"{v:.1f}" if abs(v * 10 - round(v * 10)) < 1e-9 else f"{v:.2f}", ref=(0, ""), xname=str,
                        label=t("Two-year rolling correlation of monthly TAIEX returns and changes in existing-home sales", "加權指數月報酬與中古屋買賣量變動的兩年滾動相關係數"))
    levels = f'<div class="tools" style="margin:0 0 .4rem">{per_label(t("2019 average = 100", "2019 年平均 = 100"))}{f.period_buttons("s-per", list(per))}</div>{lines}'
    rolling = f'<p class="meta" style="margin-bottom:.6rem">{t("Monthly TAIEX return and monthly change in sales, past 24 months", "加權指數月報酬與買賣量月變動，過去 24 個月")}</p>{roll}'
    switch, body = views("s-1", [(t("Index and volume", "指數與交易量"), levels), (t("Rolling correlation", "滾動相關係數"), rolling)])
    f1 = fig(t("The TAIEX and existing-home sales, January 2013 to June 2026", "加權指數與中古屋買賣量，2013 年 1 月至 2026 年 6 月"), body, "", switch, "views per-all", source)
    effect = lambda s, k: tuple(100 * (np.exp(lev.loc[(s, k), "coef"] + z * lev.loc[(s, k), "se"]) - 1) for z in (0, -1.96, 1.96))   # noqa: E731
    rows = [("d1", t("Seventh round, existing", "第七波管制，中古屋"), *effect("sale", "seventh")), ("d1", t("Seventh round, presale", "第七波管制，預售屋"), *effect("presale", "seventh")),
            ("d2", t("Youth loan, existing", "新青安期間，中古屋"), *effect("sale", "youth")), ("d2", t("Youth loan, presale", "新青安期間，預售屋"), *effect("presale", "youth"))]
    f2 = fig(t("Volume in each policy period, stock returns held fixed", "控制股市後，政策期間的交易量差異"),
             three(lambda w, cls: interval_svg(rows, w, lambda v: f"{v:+.0f}%" if v else "0%", (-50, 0, 50, 100, 150, 200), 136, cls, t("Volume in each policy period", "政策期間的交易量差異"))),
             t("Against the rest of the sample. Bars are 95% confidence intervals; the presale sample is shorter and its intervals wider.", "相對於樣本其他期間。橫線為 95% 信賴區間；預售屋的樣本較短，區間較寬。"), source=source)

    def path(s: str) -> str:
        rs = [("d1", t("Same month", "當月") if k == 0 else t(f"Month {k}", f"{k} 個月後"), *(lp.loc[(s, k), "beta"] + z * lp.loc[(s, k), "se"] for z in (0, -1.96, 1.96))) for k in range(7)]
        return three(lambda w, cls: interval_svg(rs, w, lambda v: f"{v:.0f}" if v % 1 == 0 else f"{v:.2f}", (-1, 0, 1) if s == "sale" else (-2, 0, 2), 78, cls, t("Response of volume in the months after a stock return", "股市報酬之後各月的交易量反應")))

    switch, body = views("s-3", [(homes, path("sale")), (presales, path("presale"))])
    f3 = fig(t("Coefficient of the past three months' stock return on volume in later months", "過去三個月的股市報酬，對之後各月交易量的係數"), body,
             t("A positive coefficient means that volume rises after stocks rise. Bars are 95% confidence intervals.", "係數為正代表股市上漲後交易量增加。橫線為 95% 信賴區間。"), switch, "views", source)
    num = lambda s, k: [f"{lev.loc[(s, k), 'coef'] + 1e-9:.2f}", f"{lev.loc[(s, k), 't']:.1f}"]   # noqa: E731
    terms = (("ret_12m", t("TAIEX return, past year", "過去一年加權指數報酬")), ("youth", t("Youth loan period, from 2023/08", "新青安期間，2023/08 起")), ("seventh", t("Seventh round, from 2024/09", "第七波管制期間，2024/09 起")))
    months = {s: f"{lev.loc[(s, 'ret_12m'), 'n']:.0f}" for s in ("sale", "presale")}
    t1 = table(t("Estimates of the volume model", "交易量模型的估計結果"), t(["Variable", "Existing homes", "t", "Presale", "t"], ["變數", "中古屋係數", "t 值", "預售屋係數", "t 值"]),
               [[n, *num("sale", k), *num("presale", k)] for k, n in terms] + [[t("Months in the sample", "樣本月數"), months["sale"], "", months["presale"], ""]], total=True,
               cap=t("The dependent variable is the log of monthly volume; month dummies and a linear trend are included. Newey–West standard errors with 12 lags. The seventh round took effect on 20 September 2024; the whole month counts.", "被解釋變數為每月交易量的對數，另控制月份虛擬變數與線性趨勢，標準誤為 Newey–West，落後 12 期。第七波管制於 2024 年 9 月 20 日生效，當月整月計入。"), source=source)
    ten = {s: 100 * (np.exp(0.1 * lev.loc[(s, "ret_12m"), "coef"]) - 1) for s in ("sale", "presale")}
    se, pe, youth = -effect("sale", "seventh")[0], -effect("presale", "seventh")[0], effect("presale", "youth")[0]
    lagged = f.read(f.STOCKS, "level_model_lagged.csv").set_index(["series", "term"])
    lagc, lagt = ({s: lagged.loc[(s, "ret_12m"), k] for s in ("sale", "presale")} for k in ("coef", "t"))
    assert min(lagt.values()) > 1.96 and all(lagged.loc[(s, "seventh"), "t"] < -1.96 for s in ("sale", "presale"))
    recent = corr[corr["month"] >= "2020-11"]
    low, last = corr.loc[corr["sale"].idxmin()], corr.iloc[-1]["sale"]
    main = lp.loc[["sale", "presale"]]
    tv = {k: lev.loc[k, "t"] for k in (("sale", "ret_12m"), ("presale", "ret_12m"), ("sale", "seventh"), ("presale", "seventh"))}
    tech, rest = lp.loc[("sale_tech", 1), "beta"], lp.loc[("sale_rest", 1), "beta"]
    assert (main["t"].abs() < 1.96).all() and min(tv[("sale", "ret_12m")], tv[("presale", "ret_12m")]) > 1.96 and (recent["sale"] < 0).mean() > 0.9 and low["month"] == "2026-03-01"
    assert (lp.loc["sale"].loc[0:3, "beta"] > 0).all() and (lp.loc["presale"].loc[1:3, "beta"] > 0).all() and round(tv[("sale", "ret_12m")], 1) == round(tv[("presale", "ret_12m")], 1)
    assert abs(tech - rest) < min(lp.loc[("sale_tech", 1), "se"], lp.loc[("sale_rest", 1), "se"]) and abs(lev.loc[("sale", "youth"), "t"]) < 1.96
    up, pre, sale = half["taiex_chg_pct"], -half["presale_chg_pct"], -half["sale_chg_pct"]

    return Article(
        abstract=t(
            f"In June 2026 the TAIEX stood {up:.0f}% above its level a year earlier, while presale contracts in the first half of 2026 were {pre:.0f}% below the same months of 2025 and existing-home sales {sale:.0f}% below. The data since 2013 do not support the view that money leaves housing for stocks: when the past year's stock return is higher, housing volume is higher too. With stock returns held fixed, existing-home sales under the seventh round of credit controls are {se:.0f}% lower and presale contracts {pe:.0f}% lower.",
            f"2026 年 6 月的加權指數比一年前高 {up:.0f}%，同年上半年的預售屋契約卻較前一年同期減少 {pre:.0f}%，中古屋買賣減少 {sale:.0f}%。2013 年以來的資料不支持資金從房市流向股市的說法：過去一年股市報酬較高時，房市交易量也較高。控制股市之後，第七波信用管制期間的中古屋買賣低 {se:.0f}%，預售屋契約低 {pe:.0f}%。"),
        background=t(
            f"""<p>From June 2025 to June 2026 the TAIEX rose {up:.0f}%, while housing stayed weak: in the first half of 2026 presale contracts were {pre:.0f}% below the same months a year earlier, and existing-home sales {sale:.0f}% below. A common reading is that money moves from housing into stocks, one end of a seesaw rising as the other falls.</p>
<p>The other view is a wealth effect. A rising stock market makes households better able to buy, so housing volume should rise with it (Case, Quigley, and Shiller, 2005). If that holds, the recent weakness has another cause, and the most direct candidate is the seventh round of credit controls that began in September 2024. This study uses monthly data since 2013 to tell the two views apart.</p>
{hyp("Hypothesis: housing volume is lower after higher TAIEX returns, so stocks and housing move like a seesaw. It was set before estimation.")}""",
            f"""<p>2025 年 6 月到 2026 年 6 月，加權指數上漲 {up:.0f}%，房市卻持續低迷：2026 年上半年的預售屋契約比前一年同期減少 {pre:.0f}%，中古屋買賣減少 {sale:.0f}%。常見的說法是資金從房市轉進股市，兩者像蹺蹺板。</p>
<p>另一種看法是財富效果：股市上漲讓家戶更有能力買房，交易量應該跟著增加（Case, Quigley, and Shiller, 2005）。如果財富效果成立，近期的低迷就另有原因，最直接的候選是 2024 年 9 月開始的第七波信用管制。本文用 2013 年以來的月資料區分這兩種說法。</p>
{hyp("研究假說：加權指數報酬較高之後，房市交易量較低，也就是股市與房市呈現蹺蹺板關係。假說在估計之前訂定。")}"""),
        analysis=[
            ("data", t("Data and models", "資料與模型"), t(
                f"""<p>Volume is the monthly number of existing-home sales (January 2013 to June 2026, {months['sale']} months) and presale contracts (July 2021 to July 2026, {months['presale']} months) in the six municipalities and Hsinchu City and County, from the actual price registration; the stock market is the month-end close of the TAIEX. The presale series starts in July 2021 because contracts were filed only after a project's sales agency ended before the new rules, and their months are not reliable.</p>
<p>The first model regresses log volume on the past year's TAIEX return, the youth-loan period and the seventh-round period, with month dummies and a trend. The second uses local projections (Jordà, 2005) to estimate how the past three months' stock return moves volume from the same month to six months later.</p>""",
                f"""<p>交易量為六都與新竹縣市每月的中古屋買賣（2013 年 1 月至 2026 年 6 月，{months['sale']} 個月）與預售屋契約（2021 年 7 月至 2026 年 7 月，{months['presale']} 個月），取自實價登錄；股市為加權指數月底收盤。預售屋從 2021 年 7 月開始，因為新制上路前，契約在代銷結束後才申報，月份並不準確。</p>
<p>第一個模型以交易量的對數，對過去一年的加權指數報酬、新青安期間與第七波管制期間做迴歸，並控制月份與趨勢。第二個模型採用局部投影法（Jordà, 2005），估計過去三個月的股市報酬對當月到六個月後交易量的影響。</p>""")),
            ("long", t("Stocks and housing in the long run", "股市與房市的長期關係"), t(
                f"""<p>Ten percentage points more return on the TAIEX over a year go with {ten['sale']:.1f}% more existing-home sales and {ten['presale']:.1f}% more presale contracts, both with a t value of {tv[('sale', 'ret_12m')]:.1f}. The sign is the opposite of a seesaw. These returns run to the end of the month in which the homes were sold; with returns that end the month before, all of them known by then, the coefficients are {lagc['sale']:.2f} and {lagc['presale']:.2f}, with t values of {lagt['sale']:.1f} and {lagt['presale']:.1f}, and the conclusion is the same.</p>{f1}
<p>Month by month the link is much weaker. The two-year rolling correlation between monthly TAIEX returns and monthly changes in sales has been mostly slightly negative since the end of 2020; it reached its low of {low['sale']:.2f} in March 2026 and stood at {last:.2f} in June. The recent divergence is there in the monthly data.</p>""",
                f"""<p>加權指數一年報酬多 10 個百分點，中古屋買賣多 {ten['sale']:.1f}%，預售屋契約多 {ten['presale']:.1f}%，兩者的 t 值都是 {tv[('sale', 'ret_12m')]:.1f}。方向與蹺蹺板相反。這裡的報酬計算到成交當月的月底；改用前一個月底為止、當時已經知道的報酬，係數為 {lagc['sale']:.2f} 與 {lagc['presale']:.2f}，t 值為 {lagt['sale']:.1f} 與 {lagt['presale']:.1f}，結論相同。</p>{f1}
<p>逐月來看，關係就弱得多。加權指數月報酬與買賣量月變動的兩年滾動相關係數，從 2020 年底起多為小幅負值，2026 年 3 月達到最低的 {low['sale']:.2f}，6 月為 {last:.2f}。近期的背離在逐月資料上確實存在。</p>""")),
            ("credit", t("Volume under the credit controls", "信用管制期間的交易量"), t(
                f"""<p>At the same stock return, existing-home sales in the seventh-round period are {se:.0f}% below the rest of the sample and presale contracts {pe:.0f}% below, with t values of {tv[('sale', 'seventh')]:.1f} and {tv[('presale', 'seventh')]:.1f}. In the youth-loan period presale contracts are {youth:.0f}% higher; existing homes show no significant difference.</p>{f2}""",
                f"""<p>在股市報酬相同的情況下，第七波管制期間的中古屋買賣比樣本其他期間低 {se:.0f}%，預售屋契約低 {pe:.0f}%，t 值分別為 {tv[('sale', 'seventh')]:.1f} 與 {tv[('presale', 'seventh')]:.1f}。新青安期間的預售屋契約則高 {youth:.0f}%，中古屋沒有顯著差異。</p>{f2}""")),
            ("dynamics", t("The months after stocks rise", "股市上漲之後的幾個月"), t(
                f"""<p>From the month stocks rise to three months later, the coefficients for existing-home sales are positive, then close to zero; for presale contracts they are positive from one to three months later. No month in either series is significant at the 5% level, and no significant negative response appears. Districts around the science parks hold more of the stock wealth of technology workers: their coefficient one month later is {tech:.2f}, against {rest:.2f} elsewhere, a difference within the standard error.</p>{f3}""",
                f"""<p>股市上漲後的當月到三個月，中古屋買賣的係數都為正，之後接近零；預售屋契約在一到三個月後為正。兩個序列的所有期數在 5% 的水準下都不顯著，沒有出現顯著的負向反應。科學園區周邊的行政區持有較多科技業員工的股票財富，一個月後的係數為 {tech:.2f}，其他地區為 {rest:.2f}，差距在標準誤之內。</p>{f3}""")),
        ],
        findings=found(t(
            ["The seesaw hypothesis fails. When the past year's stock return is higher, housing volume is higher too, and in the six months after stocks rise volume does not fall significantly.",
             f"The fall in volume lines up with the credit controls. With stock returns held fixed, existing-home sales under the seventh round are {se:.0f}% lower and presale contracts {pe:.0f}% lower.",
             "Stocks and housing were furthest apart in the first half of 2026. Districts around the science parks respond much like the rest."],
            ["蹺蹺板假說不成立。過去一年股市報酬較高時，房市交易量也較高；股市上漲後的六個月內，交易量沒有顯著減少。",
             f"交易量的下滑對應的是信用管制。控制股市之後，第七波管制期間的中古屋買賣低 {se:.0f}%，預售屋契約低 {pe:.0f}%。",
             "股市與房市的背離在 2026 年上半年最明顯，科學園區周邊的反應與其他地區相近。"])) + t1 + t(
            """<p>Taken together, strong stocks and weak housing in 2025 and 2026 look like a story of credit: stock wealth still supports buying, while loan-to-value caps and the banks' lending limits keep buyers from closing.</p>
<p>Two limits apply. The seventh-round variable takes in everything that changed after September 2024, including the banks' own tightening, market expectations and the small loosening of 20 March 2026, when the cap on second homes went from 50% to 60%, so not all of it can be put down to one policy. From the second quarter of 2024 to the end of the sample the central bank's policy rate stayed at 2%; the tightening in these data is in the quantity of credit, and the effect of a rate rise is outside this study.</p>""",
            """<p>兩項結果合在一起，2025 與 2026 年的股強房弱比較像信用的故事：股市財富仍然支持購屋，但貸款成數與銀行的放款限額讓買方無法成交。</p>
<p>解讀時有兩點限制。第七波管制期間的變數包含 2024 年 9 月以後同時發生的所有變化，銀行自行緊縮、市場預期，以及 2026 年 3 月 20 日第二戶貸款成數由五成調為六成的小幅放寬都在其中，不能全部歸因於單一政策。從 2024 年第 2 季到樣本結束，央行政策利率維持 2%，資料裡的緊縮來自信用的數量，升息的影響不在本文範圍。</p>"""),
        sources=[price_files(), (taiex, t("Taiwan Stock Exchange, daily close", "臺灣證券交易所，每日收盤指數")), second_home()],
        items=[("SALE.VOL", t("Existing-home sales", "中古屋買賣量")), ("PRE.VOL", t("Presale contracts", "預售屋契約數")), ("CRED.NEW", t("New housing loans", "新承做房貸金額"))],
        refs=[ref("Case, K. E., Quigley, J. M., and Shiller, R. J.", 2005, "Comparing wealth effects: The stock market versus the housing market", "Advances in Macroeconomics", "5(1)"),
              ref("Jordà, Ò.", 2005, "Estimation and inference of impulse responses by local projections", "American Economic Review", "95(1), 161–182")])
