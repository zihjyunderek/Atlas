# ruff: noqa: E501  (HTML templates read best as whole lines)
"""千萬天花板 / The NT$10 million ceiling."""

from __future__ import annotations

from collections.abc import Sequence

from atlas.web import figures as f
from atlas.web.articles.parts import Article, fig, found, hyp, price_files, ref, table, three, views
from atlas.web.charts import Series, columns_svg, interval_svg
from atlas.web.lang import t

EY = "https://www.ey.gov.tw/Page/448DE008087A1971/1cb37b62-d127-4876-9cce-95016f49bcbe"      # Executive Yuan on the youth loan 3.0, 2026-07-16
CBC = "https://www.cbc.gov.tw/tw/cp-302-197347-b0c83-1.html"      # the central bank's announcement of 2026-12-17


def article() -> Article:
    b = f.read(f.CEILING, "bunching.csv")
    h = f.read(f.CEILING, "histograms.csv")
    p0, p1, p2 = b["period"].unique()
    at = b.set_index(["threshold", "period"])
    s = f.shares.assign(le10=100 * f.shares["share_le_10m"], le125=100 * f.shares["share_le_12_5m"], lux=100 * f.shares["share_luxury"]).set_index(["city", "year"])
    years = [str(y) for y in f.share10.index]
    seven = "Seven markets"
    wide = lambda c, k: list(s.loc[c, k])                                          # noqa: E731
    one = f.responsive(years, [Series("d2", t("Up to NT$12.5M", "1,250 萬元以下"), wide(seven, "le125")), Series("d1", t("Up to NT$10M", "1,000 萬元以下"), wide(seven, "le10"))], (290, 280, 280), {"all": 0}, fmt=lambda v: f"{v:.0f}%", zero=True, xname=str,
                       label=t("Share of transactions up to NT$10 million and NT$12.5 million, seven markets", "七大市場總價 1,000 萬元與 1,250 萬元以下的交易占比"))
    each = f.responsive(years, [Series(f.KEY[c], f.city(c), wide(c, "le10")) for c in f.SIX], (310, 300, 300), {"all": 0}, fmt=lambda v: f"{v:.0f}%", zero=True, xname=str, label=t("Share of transactions up to NT$10 million by market", "各市場總價 1,000 萬元以下的交易占比"))
    switch, body = views("c-1", [(f.city(seven), one), (t("Six municipalities, up to NT$10M", "六都，1,000 萬元以下"), each)])
    f1 = fig(t("Share of transactions priced below each limit, 2013 to 2026", "總價落在門檻以下的交易占比，2013 至 2026 年"), body,
             t("NT$12.5 million is the highest price at which the youth loan can finance 80%. 2026 covers January to July.", "1,250 萬元是新青安可以貸足八成的最高總價。2026 年為 1 至 7 月。"), switch, "views per-all")

    def hist(kind: str, window: float, ticks: Sequence[float], mark: str) -> str:
        g = h[(h["period"] == p2) & (h["threshold"] == kind)]
        x, n = [v / 1e4 for v in g["bin_start"]], [int(v) for v in g["count"]]
        tick = lambda v: t("Line", "門檻") if v == 0 else t(f"{v / 100:+g}M", f"{v:+,.0f} 萬")   # noqa: E731
        return three(lambda w, cls: columns_svg(x, n, 20, w, 290, window, ticks, tick, mark, cls, t(f"Transactions per NT$200,000 around the {mark}", f"{mark}附近每 20 萬元的交易筆數")))

    line, ten_m = t("High-priced line", "高價住宅門檻"), t("NT$10 million", "1,000 萬元")
    switch, body = views("c-2", [(line, hist("luxury", 200, (-1000, -500, 0, 500, 1000), line)), (ten_m, hist("10M", 60, (-400, -200, 0, 200, 400), ten_m))])
    f2 = fig(t("Transactions per NT$200,000 around each limit, 20 September 2024 to July 2026", "門檻附近每 20 萬元區間的交易筆數，2024 年 9 月 20 日至 2026 年 7 月"), body,
             t("The horizontal axis is the distance of the total price from the limit, in NT$ million. Dark bars are the range just below it used in the estimate: NT$2 million for the high-priced line, NT$600,000 for NT$10 million. The high-priced line differs by market; the markets are aligned at their own line and added up.",
               "橫軸為總價與門檻的差距。深色為門檻正下方的估計範圍：高價住宅門檻為 200 萬元，1,000 萬元為 60 萬元。各市場的高價住宅門檻不同，已對齊後合併。"), switch, "views")
    label = {p0: t("before the youth loan", "新青安前"), p1: t("youth loan", "新青安後"), p2: t("seventh round", "第七波後")}
    rows = []
    for thr, name, key in (("High-priced line", t("High-priced", "高價住宅"), "d1"), ("Another market's line", t("Placebo", "安慰劑門檻"), "d2"), ("NT$10M", t("NT$10M", "1,000 萬元"), "d3")):
        for p in (p0, p1, p2):
            r = at.loc[(thr, p)]
            rows.append((key, t(f"{name}, {label[p]}", f"{name}，{label[p]}"), r["excess_bins"], r["excess_bins"] - 1.96 * r["excess_se"], r["excess_bins"] + 1.96 * r["excess_se"]))
    f3 = fig(t("Excess mass just below each limit, in bins", "門檻正下方的超額集中量，區間數"),
             three(lambda w, cls: interval_svg(rows, w, lambda v: f"{v:.0f}" if v % 1 == 0 else f"{v:.1f}".replace("-0.0", "0.0"), (0, 5, 10, 15, 20), 150, cls, t("Excess mass below each limit", "各門檻的超額集中量"))),
             t("Bars are 95% confidence intervals. The placebo is the high-priced line of another market, such as NT$60 million and NT$70 million in Taichung.", "橫線為 95% 信賴區間。安慰劑門檻為其他市場的高價住宅門檻，例如台中的 6,000 萬與 7,000 萬元。"))
    names = [("NT$9M", t("NT$9M, placebo", "900 萬元，安慰劑")), ("NT$10M", t("NT$10M", "1,000 萬元")), ("NT$11M", t("NT$11M, placebo", "1,100 萬元，安慰劑")), ("NT$12M", t("NT$12M, placebo", "1,200 萬元，安慰劑")), ("NT$12.5M", t("NT$12.5M", "1,250 萬元")),
             ("Another market's line", t("Another market's high-priced line, placebo", "其他市場的高價住宅門檻，安慰劑")), ("High-priced line", line)]
    t1 = table(t("Excess mass just below each limit, in bins", "各門檻正下方的超額集中量，區間數"), [t("Limit", "門檻"), t("2021/01 to 2023/07", "2021/01 至 2023/07"), t("2023/08 to 2024/09", "2023/08 至 2024/09"), t("2024/09 to 2026/07", "2024/09 至 2026/07")],
               [[n, *(f"{at.loc[(k, p), 'excess_bins']:.1f} ({at.loc[(k, p), 'excess_se']:.1f})".replace("-0.0 ", "0.0 ") for p in (p0, p1, p2))] for k, n in names],
               cap=t("Standard errors in brackets, from 500 residual bootstrap draws.", "括號內為標準誤，以殘差拔靴法抽樣 500 次計算。"))
    lux = [at.loc[("High-priced line", p)] for p in (p0, p1, p2)]
    ten = [at.loc[("NT$10M", p), "excess_bins"] for p in (p0, p1, p2)]
    others = b[b["threshold"] != "High-priced line"]
    s13, s21, s24, s26 = (s.loc[(seven, y), "le10"] for y in (2013, 2021, 2024, 2026))
    tp13, tp26 = s.loc[("Taipei", 2013), "le10"], s.loc[("Taipei", 2026), "le10"]
    w13, w26 = s.loc[(seven, 2013), "le125"], s.loc[(seven, 2026), "le125"]
    l13, l26 = s.loc[(seven, 2013), "lux"], s.loc[(seven, 2026), "lux"]
    assert others["excess_t"].abs().max() < 1.96 and max(abs(v) for v in ten) < 0.1 and lux[2]["excess_bins"] < lux[0]["excess_bins"] and min(r["excess_t"] for r in lux) > 5 and s26 < s13 / 2 and s24 == s.loc[seven, "le10"].min()
    n_all = f.shares[f.shares["city"] == seven]["n"].sum()
    give = [20 * r["excess_bins"] for r in lux]
    low, high = min(r["excess_bins"] for r in lux), max(r["excess_bins"] for r in lux)

    return Article(
        abstract=t(
            f"From August 2023 to July 2026 the youth home loan lent up to NT$10 million. In the seven markets the share of transactions priced at NT$10 million or less went from {s13:.0f}% in 2013 to {s26:.0f}% in 2026; in Taipei it is down to {tp26:.0f}%. Prices do not bunch near NT$10 million. They bunch clearly just below the high-priced-home line, where the extra transactions equal the normal volume of {low:.0f} to {high:.0f} price bins.",
            f"2023 年 8 月到 2026 年 7 月的新青安貸款，額度最高 1,000 萬元。七大市場總價 1,000 萬元以下的交易占比，從 2013 年的 {s13:.0f}% 降到 2026 年的 {s26:.0f}%，台北只剩 {tp26:.0f}%。價格沒有聚集在 1,000 萬元附近；明顯的聚集出現在高價住宅門檻正下方，多出的交易相當於 {low:.0f} 到 {high:.0f} 個價格區間的正常交易量。"),
        background=t(
            f"""<p>Two lines in Taiwan's mortgage rules are drawn in money. The first is the youth home loan: from 1 August 2023 to 31 July 2026 it lent up to NT$10 million at a loan-to-value ratio of up to 80%, so a home priced at NT$12.5 million or less could be financed at the full 80%. The second is the high-priced home: at NT$70 million in Taipei, NT$60 million in New Taipei and NT$40 million elsewhere, the loan-to-value cap was 40%, and 30% from the seventh round of credit controls on 20 September 2024.</p>
<p>Both lines have moved since. On 1 August 2026 a new version of the youth loan took over: the limit stays at NT$10 million, rises to NT$12 million for newly married couples and NT$15 million for families with children under age, and new conditions apply on age, income and total price. On 18 December the central bank raised the cap on high-priced homes back to 40% and moved each of the three lines up by NT$10 million. The data here end in July 2026 and reflect the rules before both changes.</p>
<p>The two lines work differently. The youth loan limited the amount lent, and the rest could still be borrowed at ordinary rates. The high-priced line is a notch: once the total price crosses it, the loan available drops at once. This study asks how much of the market NT$10 million can still buy, and whether buyers and sellers keep prices under the lines.</p>
{hyp("Hypotheses: (1) after the youth loan began, transactions pile up just below NT$10 million; (2) the pile just below the high-priced line is larger than at placebo limits, and grows after the cap fell to 30%. They were set before estimation.")}""",
            f"""<p>台灣的房貸規定有兩條以金額劃定的界線。第一條是新青安貸款：2023 年 8 月 1 日到 2026 年 7 月 31 日，額度最高 1,000 萬元，成數最高八成，所以總價 1,250 萬元以下的房子可以貸足八成。第二條是高價住宅：台北 7,000 萬元、新北 6,000 萬元、其他縣市 4,000 萬元以上的房子，貸款成數上限原為四成，2024 年 9 月 20 日第七波信用管制起降為三成。</p>
<p>兩條界線後來都調整過。2026 年 8 月 1 日起由青安 3.0 接續，一般額度維持 1,000 萬元，新婚家庭提高到 1,200 萬元，育有未成年子女的家庭提高到 1,500 萬元，並新增年齡、所得與房屋總價的條件；12 月 18 日起，央行把高價住宅的成數上限調回四成，三條門檻也各提高 1,000 萬元。本文的資料到 2026 年 7 月，反映的是這兩次調整之前的規定。</p>
<p>兩條界線的性質不同。新青安限制的是貸款額度，超過的部分仍可用一般利率借款；高價住宅門檻則是斷層，總價一旦越過，可貸金額立刻減少。本文回答兩個問題：1,000 萬元的額度還買得到多少市場，以及買賣雙方會不會把價格壓在界線之下。</p>
{hyp("研究假說：一、新青安上路後，1,000 萬元正下方出現超額集中。二、高價住宅門檻正下方的集中量大於安慰劑門檻，並在成數降到三成後進一步上升。假說在估計之前訂定。")}"""),
        analysis=[
            ("data", t("Data and estimation", "資料與估計方式"), t(
                f"""<p>The data are {n_all:,.0f} existing-home sales and presale contracts from January 2013 to July 2026 in the actual price registration, for the six municipalities and Hsinchu City and County, without special-relationship deals and cancelled contracts.</p>
<p>Bunching is estimated as in Chetty et al. (2011), Kleven and Waseem (2013) and Kleven (2016). Transactions are counted in total-price bins of NT$200,000; a smooth distribution is fitted to the bins away from the limit, and the transactions just below the limit are compared with it. Excess mass is given in bins: 10 means that the extra transactions equal the normal volume of ten bins.</p>
<p>There are three periods: before the youth loan (January 2021 to July 2023), under the youth loan (August 2023 to 19 September 2024), and under the seventh round (20 September 2024 to July 2026). Prices with no meaning in policy serve as placebo limits, to check that the method does not find bunching where there is none.</p>""",
                f"""<p>資料為實價登錄 2013 年 1 月至 2026 年 7 月的 {n_all:,.0f} 筆中古屋買賣與預售屋契約，範圍是六都與新竹縣市，排除特殊關係交易與已解約的契約。</p>
<p>價格聚集以 bunching 方法估計（Chetty et al., 2011; Kleven and Waseem, 2013; Kleven, 2016）。交易依總價分成每 20 萬元一個區間，以門檻附近以外的區間擬合平滑的分布，再計算門檻正下方比這個分布多出多少交易。超額集中量以區間數表示：10 代表多出的交易相當於 10 個區間的正常交易量。</p>
<p>估計分成三段期間：新青安上路前（2021 年 1 月至 2023 年 7 月）、新青安上路後（2023 年 8 月至 2024 年 9 月 19 日）、第七波管制後（2024 年 9 月 20 日至 2026 年 7 月）。沒有政策意義的金額作為安慰劑門檻，用來確認估計方法不會憑空產生聚集。</p>""")),
            ("market", t("What the loan can buy", "額度買得到的市場"), t(
                f"""<p>In the seven markets, transactions priced at NT$10 million or less were {s13:.0f}% of the total in 2013 and {s21:.0f}% in 2021, reached a low of {s24:.0f}% in 2024, and stand at {s26:.0f}% in 2026. Those up to NT$12.5 million, which the youth loan can finance at 80%, went from {w13:.0f}% to {w26:.0f}%. In Taipei the share up to NT$10 million went from {tp13:.0f}% to {tp26:.0f}%.</p>{f1}""",
                f"""<p>七大市場總價 1,000 萬元以下的交易占比，2013 年為 {s13:.0f}%，2021 年為 {s21:.0f}%，2024 年降到最低的 {s24:.0f}%，2026 年為 {s26:.0f}%。可以貸足八成的 1,250 萬元以下交易，則從 {w13:.0f}% 降到 {w26:.0f}%。台北 1,000 萬元以下的交易占比從 {tp13:.0f}% 降到 {tp26:.0f}%。</p>{f1}""")),
            ("bunching", t("Bunching below the lines", "門檻下方的價格聚集"), t(
                f"""<p>Just below the high-priced line there are clearly more transactions, and above it there is a gap. Around NT$10 million the distribution is smooth.</p>{f2}
<p>Under the seventh round, the excess mass just below the high-priced line is {lux[2]['excess_bins']:.1f} bins, with a standard error of {lux[2]['excess_se']:.1f}. At NT$10 million it is {ten[2]:.2f} bins, with a standard error of {at.loc[('NT$10M', p2), 'excess_se']:.2f}, no different from zero. None of the placebo estimates is statistically significant.</p>{f3}""",
                f"""<p>高價住宅門檻的正下方明顯多出交易，門檻以上則出現缺口；1,000 萬元附近的分布則是平滑的。</p>{f2}
<p>第七波管制以來，高價住宅門檻正下方的超額集中量為 {lux[2]['excess_bins']:.1f} 個區間，標準誤為 {lux[2]['excess_se']:.1f}；1,000 萬元為 {ten[2]:.2f} 個區間，標準誤為 {at.loc[('NT$10M', p2), 'excess_se']:.2f}，與零沒有差別。所有安慰劑門檻的估計值在統計上都不顯著。</p>{f3}""")),
        ],
        findings=found(t(
            [f"The market that NT$10 million can buy has shrunk by more than half, from {s13:.0f}% to {s26:.0f}% of transactions.",
             "Prices do not bunch at NT$10 million, so the first hypothesis fails. The estimates are close to zero in all three periods, and at NT$12.5 million as well.",
             f"The high-priced line shows clear bunching, far more than the placebo limits. After the cap fell from 40% to 30%, however, the excess mass went from {lux[0]['excess_bins']:.1f} to {lux[2]['excess_bins']:.1f} bins and did not rise. Only the first half of the second hypothesis holds."],
            [f"1,000 萬元的額度買得到的市場縮小了一半以上，占比從 {s13:.0f}% 降到 {s26:.0f}%。",
             "1,000 萬元附近沒有價格聚集，第一個假說不成立。三段期間的估計值都接近零，1,250 萬元也是如此。",
             f"高價住宅門檻有明顯的聚集，遠大於安慰劑門檻；但成數從四成降到三成之後，集中量從 {lux[0]['excess_bins']:.1f} 降到 {lux[2]['excess_bins']:.1f} 個區間，沒有上升。第二個假說只有前半成立。"])) + t1 + t(
            f"""<p>The youth loan caps the amount lent, and buyers can cover the difference at ordinary rates, so it leaves no mark on the price distribution; for these buyers the real limit is that prices are already well above the loan. The high-priced line acts like a tax notch (Best and Kleven, 2018) and moves the price itself: to stay under it, buyers and sellers give up about NT${min(give) / 100:.1f} to {max(give) / 100:.1f} million of price range.</p>
<p>That bunching weakened after the cap fell may mean that buyers above the line rely more on their own money, so the loan-to-value ratio does not bind them. The share of transactions at or above the high-priced line also rose, from {l13:.1f}% in 2013 to {l26:.1f}% in 2026. The registration has no loan information, so this study cannot test the explanation.</p>""",
            f"""<p>新青安限制的是貸款額度，買方可以用一般利率補足差額，所以價格分布上看不到痕跡；對這群買方而言，真正的限制是房價已經遠高於額度。高價住宅門檻則和稅制上的斷層一樣（Best and Kleven, 2018），會直接影響成交價：買賣雙方為了留在門檻之下，放棄了約 {min(give):.0f} 萬到 {max(give):.0f} 萬元的價格空間。</p>
<p>成數降低之後聚集反而減少，一種可能是門檻以上的買方更多以自有資金購屋，貸款成數對他們沒有約束；達到高價住宅門檻的交易占比也從 2013 年的 {l13:.1f}% 升到 2026 年的 {l26:.1f}%。實價登錄沒有貸款資訊，本文無法驗證這個解釋。</p>"""),
        sources=[price_files(), (t("Rules", "政策規定"), t(
            f'Youth home loan from 1 August 2023 to 31 July 2026, and <a href="{EY}" target="_blank" rel="noopener">the version that followed</a>; loan-to-value cap on high-priced homes from 40% to 30% on 20 September 2024; the change of 18 December 2026 in the <a href="{CBC}" target="_blank" rel="noopener">central bank\'s announcement</a> of the day before',
            f'新青安貸款為 2023 年 8 月 1 日至 2026 年 7 月 31 日，之後由<a href="{EY}" target="_blank" rel="noopener">青安 3.0</a> 接續；高價住宅貸款成數自 2024 年 9 月 20 日起由四成降為三成；2026 年 12 月 18 日起的調整見<a href="{CBC}" target="_blank" rel="noopener">中央銀行 12 月 17 日的公告</a>'))],
        items=[("SALE.U10M", t("Share up to NT$10 million", "千萬元以下占比")), ("SALE.TOTAL", t("Existing-home total price", "中古屋總價"))],
        refs=[ref("Best, M. C., and Kleven, H. J.", 2018, "Housing market responses to transaction taxes: Evidence from notches and stimulus in the UK", "Review of Economic Studies", "85(1), 157–193"),
              ref("Chetty, R., Friedman, J. N., Olsen, T., and Pistaferri, L.", 2011, "Adjustment costs, firm responses, and micro vs. macro labor supply elasticities", "Quarterly Journal of Economics", "126(2), 749–804"),
              ref("Kleven, H. J.", 2016, "Bunching", "Annual Review of Economics", "8, 435–464"),
              ref("Kleven, H. J., and Waseem, M.", 2013, "Using notches to uncover optimization frictions and structural elasticities", "Quarterly Journal of Economics", "128(2), 669–723")])
