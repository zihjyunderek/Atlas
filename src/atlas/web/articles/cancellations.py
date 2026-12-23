# ruff: noqa: E501  (HTML templates read best as whole lines)
"""解約世代 / The cancellation cohorts."""

from __future__ import annotations

from collections.abc import Sequence

import pandas as pd

from atlas.web import figures as f
from atlas.web.articles.parts import Article, fig, found, hyp, pct, price_files, ref, table, three, views
from atlas.web.charts import interval_svg, ok
from atlas.web.lang import t


def plot(d: pd.DataFrame, names: Sequence[tuple[str, str, str]], days: int, axis: Sequence[float], left: int, label: str) -> str:
    rows = [(key, n, r[f"cum_{days}d_pct"], max(0.0, r[f"cum_{days}d_pct"] - 1.96 * r[f"se_{days}d_pct"]), r[f"cum_{days}d_pct"] + 1.96 * r[f"se_{days}d_pct"])
            for k, n, key in names for r in [d.loc[k]] if ok(r[f"cum_{days}d_pct"])]
    return three(lambda w, cls: interval_svg(rows, w, lambda x: f"{x:.2f}%" if x % 0.5 else f"{x:g}%", axis, left, cls, label))


def article() -> Article:
    vint, city = f.km_vint, f.km_city
    band = f.read(f.CANCEL, "km_by_band.csv").set_index("band")
    move = f.read(f.CANCEL, "km_by_project_move.csv").set_index("project_move")
    news = f.read(f.CANCEL, "km_after_price_news.csv").set_index("next_quarter_price")
    gaps = f.read(f.CANCEL, "km_after_price_news_gaps.csv").set_index("gap")
    early = f.read(f.CANCEL, "timing_of_later_prices.csv").set_index("project_move")["before_pct"]
    seventh = f.read(f.CANCEL, "km_by_before_seventh.csv").set_index("before_seventh")
    delay = f.read(f.CANCEL, "delay_days.csv", index_col=0)["value"]
    all_ = city.loc["All"]
    v = lambda d, k, days=180: d.loc[k, f"cum_{days}d_pct"]                        # noqa: E731
    in180, in365 = t("Within 180 days", "180 天內"), t("Within a year", "一年內")
    bars95 = t("Bars are 95% confidence intervals.", "橫線為 95% 信賴區間。")

    vs = [(q, f.qname(q), "d1") for q in vint.index if q != "All"]
    switch, body = views("k-1", [(in180, plot(vint, vs, 180, (0, 0.5, 1), 74, t("Cancelled within 180 days by quarter of signing", "各簽約季的 180 天內解約率"))),
                                 (in365, plot(vint, vs, 365, (0, 0.5, 1, 1.5), 74, t("Cancelled within a year by quarter of signing", "各簽約季的一年內解約率")))])
    f1 = fig(t("Cumulative share cancelled after signing, by quarter of signing", "簽約後的累計解約率，依簽約季"), body,
             bars95 + t(" Quarters with fewer than 100 contracts still followed are left out.", "仍在追蹤的契約不足 100 份的簽約季不列出。"), switch, "views")
    ms = [("lower", t("Price fell", "降價"), "d3"), ("flat", t("Price held", "持平"), "d2"), ("higher", t("Price rose", "漲價"), "d1")]
    switch, body = views("k-2", [(in180, plot(news, ms, 180, (0, 0.5, 1), 74, t("Cancelled within 180 days by the project's price in the quarter after signing", "依簽約次一季的建案價格，180 天內的解約率"))),
                                 (in365, plot(news, ms, 365, (0, 0.5, 1, 1.5, 2), 74, t("Cancelled within a year by the project's price in the quarter after signing", "依簽約次一季的建案價格，一年內的解約率")))])
    f2 = fig(t("Cumulative share cancelled, by the project's price in the quarter after signing", "累計解約率，依簽約次一季的建案價格"), body,
             t("Counted from the end of the quarter after signing, contracts still in force. Fell and rose mean by 3% or more. ", "從簽約次一季結束日起算，只計當時仍有效的契約。降價與漲價的界線為 3%。") + bars95, switch, "views")
    order = city.drop("All").sort_values("cum_180d_pct", ascending=False).index
    cs = [*((c, f.city(c), "d1") for c in order), ("All", f.city("All"), "d2")]
    bs = [("up to 10M", t("Up to NT$10M", "1,000 萬元以下"), "d1"), ("10-20M", t("NT$10M to 20M", "1,000 至 2,000 萬元"), "d1"), ("20-40M", t("NT$20M to 40M", "2,000 至 4,000 萬元"), "d1"),
          ("40M+", t("NT$40M and over", "4,000 萬元以上"), "d1"), ("All", f.city("All"), "d2")]
    switch, body = views("k-3", [(t("By market", "依市場"), plot(city, cs, 180, (0, 0.5, 1, 1.5), 74, t("Cancelled within 180 days by market", "各市場的 180 天內解約率"))),
                                 (t("By total price", "依總價"), plot(band, bs, 180, (0, 0.5, 1), 140, t("Cancelled within 180 days by total price", "各總價帶的 180 天內解約率")))])
    f3 = fig(t("Share cancelled within 180 days of signing, by market and total price", "簽約後 180 天內的解約率，依市場與總價"), body, bars95, switch, "views")
    cell = lambda r, days: pct(r[f"cum_{days}d_pct"], 2) if ok(r[f"cum_{days}d_pct"]) else ""   # noqa: E731
    keep = [q for q in vint.index if q != "All" and ok(vint.loc[q, "cum_180d_pct"])]
    t1 = table(t("Contracts and cumulative share cancelled, by quarter of signing", "各簽約季的契約數與累計解約率"),
               t(["Signed in", "Contracts", "Cancellations seen", "Within 180 days", "Within 365 days", "Within 540 days"], ["簽約季", "契約數", "已觀察到的解約", "180 天內", "365 天內", "540 天內"]),
               [[f.qname(q), f'{r["contracts"]:,.0f}', f'{r["cancelled"]:,.0f}', cell(r, 180), cell(r, 365), cell(r, 540)] for q in keep for r in [vint.loc[q]]]
               + [[t("All since 2023 Q3", "2023 Q3 以來全部"), f'{all_["contracts"]:,.0f}', f'{all_["cancelled"]:,.0f}', cell(all_, 180), cell(all_, 365), cell(all_, 540)]],
               total=True, cap=t("Blank where fewer than 100 contracts have been followed that long.", "空白代表追蹤滿這個天數的契約不足 100 份。"))
    low, flat, high = (v(news, k) for k in ("lower", "flat", "higher"))
    n_low, seen_low = news.loc["lower", "contracts"], news.loc["lower", "cancelled"]
    early_low, early_high = early["later prices lower"], early["later prices higher"]
    assert low > flat > high and gaps.loc["flat less higher", "low"] > 0 > gaps.loc["lower less higher", "low"] and min(early_low, early_high) > 50
    kh, base = v(city, "Kaohsiung"), all_["cum_180d_pct"]
    assert order[0] == "Kaohsiung" and order[-1] == "New Taipei" and kh > 2 * base and v(vint, "2024Q4") < v(vint, "2024Q3") and v(vint, "2025Q1") == vint["cum_180d_pct"].max()
    assert v(band, "up to 10M") == band["cum_180d_pct"].max() and v(band, "20-40M") == band["cum_180d_pct"].min()
    assert f.change.loc[f.EIGHT, "presale_volume_chg_pct"].idxmin() == "Kaohsiung", "the text says Kaohsiung lost most volume"
    lost = -f.change.loc["Kaohsiung", "presale_volume_chg_pct"]
    n, seen = f"{all_['contracts']:,.0f}", f"{all_['cancelled']:,.0f}"
    q1, q2, q3, q4, q5 = (f"{v(vint, q):.2f}" for q in ("2024Q1", "2024Q2", "2024Q3", "2024Q4", "2025Q1"))
    after, before = v(seventh, "signed after"), v(seventh, "signed before 2024-09-20")
    assert after > before
    weekly = '<a href="https://www.businessweekly.com.tw/business/blog/3022285" target="_blank" rel="noopener">'

    return Article(
        abstract=t(
            f"This study follows {n} presale contracts signed since July 2023. Contracts signed later are cancelled sooner: {q1}% of those signed in the first quarter of 2024 were cancelled within 180 days, and {q5}% of those signed a year later. Kaohsiung has the highest rate among the markets, {kh:.2f}%. Contracts in projects whose price rose after signing are cancelled less often; projects that got cheaper are too few for a clear answer.",
            f"追蹤 2023 年 7 月以來簽訂的 {n} 份預售屋契約，越晚簽約的契約解約越快：2024 年第 1 季簽約者有 {q1}% 在 180 天內解約，2025 年第 1 季升到 {q5}%。各市場以高雄最高，為 {kh:.2f}%。簽約後建案漲價的契約較少解約；降價的建案不多，還看不出明確的差別。"),
        background=t(
            f"""<p>Several years often pass between signing a presale contract and taking over the home, and the buyer takes out the mortgage only at handover. If the same project later sells for less, or the loan at handover falls short of what was expected, a buyer may cancel and give up part of the money already paid. After the seventh round of credit controls in September 2024, the loan available at handover became less certain.</p>
<p>Since 1 July 2023 presale cancellations have had to be filed within 30 days, and the actual price registration marks every cancelled contract, so it is possible to see who cancels and how soon. This study asks which contracts are cancelled, and whether those signed around the 2024 peak are cancelled sooner.</p>
{hyp("Hypotheses: (1) during 2024, contracts signed later have a higher cumulative cancellation rate; (2) contracts in projects with lower later prices are cancelled more often. They were set before estimation.")}""",
            f"""<p>預售屋從簽約到交屋往往相隔數年，買方到交屋時才辦理房貸。如果簽約之後同一建案賣得更便宜，或交屋時貸不到預期的成數，買方可能選擇解約，放棄部分已付的款項。2024 年 9 月第七波信用管制之後，交屋時能貸多少變得更不確定。</p>
<p>2023 年 7 月 1 日起，預售屋解約必須在 30 日內申報，實價登錄也開始標示每一份解約的契約，因此可以逐筆觀察誰解約、多久之後解約。本文要回答：哪些契約會解約，以及在 2024 年高點前後簽約的契約，是否解約得更快。</p>
{hyp("研究假說：一、2024 年間，簽約越晚的契約累計解約率越高。二、建案後續價格較低的契約，解約率較高。假說在估計之前訂定。")}"""),
        analysis=[
            ("data", t("Data and estimation", "資料與估計方式"), t(
                f"""<p>The data are the {n} presale contracts signed from July 2023 to July 2026 in the six municipalities and Hsinchu City and County, with {seen} cancellations seen so far. The quarterly files were last updated at different times: those of the second quarter of 2024 to the second quarter of 2025 were rewritten in October 2025, while those of the second half of 2023 stop in early 2024. A plain share of cancelled contracts would mix contracts followed for three months with contracts followed for eighteen.</p>
<p>The study therefore uses survival analysis (Kaplan and Meier, 1958). Each contract is followed from signing to 30 days before its file was last updated, and the cumulative share cancelled is estimated at 180, 365 and 540 days. Gaps by project price are tested by redrawing whole projects 500 times.</p>""",
                f"""<p>資料為六都與新竹縣市 2023 年 7 月至 2026 年 7 月簽訂的 {n} 份預售屋契約，其中觀察到 {seen} 件解約。各季資料檔最後更新的時間不同：2024 年第 2 季到 2025 年第 2 季的檔案在 2025 年 10 月更新過，2023 年下半年的檔案則停在 2024 年初。直接計算解約占比，會把只追蹤 3 個月的契約和追蹤 18 個月的契約混在一起。</p>
<p>因此本文採用存活分析（Kaplan and Meier, 1958）：每份契約從簽約日追蹤到所屬檔案最後更新日的前 30 天，再估計簽約後 180 天、365 天與 540 天的累計解約率。依建案價格分組的差距，以建案為單位重複抽樣 500 次檢定。</p>""")),
            ("vintage", t("When it was signed", "簽約時間"), t(
                f"""<p>The share cancelled within 180 days rises from {q1}% for contracts signed in the first quarter of 2024 to {q2}% in the second and {q3}% in the third, eases to {q4}% in the fourth, and reaches {q5}% in the first quarter of 2025. Split at the seventh round, contracts signed after it have a rate of {after:.2f}%, against {before:.2f}% before.</p>{f1}""",
                f"""<p>180 天內的解約率，從 2024 年第 1 季簽約的 {q1}%，升到第 2 季的 {q2}% 與第 3 季的 {q3}%，第 4 季略降為 {q4}%，2025 年第 1 季再升到 {q5}%。以第七波管制劃分，管制後簽約者的解約率為 {after:.2f}%，高於管制前的 {before:.2f}%。</p>{f1}""")),
            ("price", t("The project's price after signing", "簽約後的建案價格"), t(
                f"""<p>Do buyers cancel more once the project gets cheaper? To keep the prices ahead of the cancellations, each contract is first placed by the project's median price per ping in the quarter after signing, against the quarter of signing, and is followed only from the end of that next quarter, if it is still in force. Over the following 180 days, {low:.2f}% were cancelled where the price had fallen by 3% or more, {flat:.2f}% where it had held, and {high:.2f}% where it had risen by 3% or more. The gap between held and risen is significant at 5%. The gap between fallen and risen is not: only {n_low:,.0f} contracts are in projects that got cheaper, and {seen_low:.0f} of them were cancelled.</p>{f2}
<p>Grouping by every later price, from the second quarter after signing on, gives a much wider gap: {v(move, "later prices lower"):.2f}% against {v(move, "later prices higher"):.2f}% within 180 days of signing. But {early_low:.0f}% and {early_high:.0f}% of those cancellations came before the first of the later prices, so that gap is no evidence that lower prices lead to cancellation.</p>""",
                f"""<p>簽約之後建案降價，買方會不會更常解約？為了讓價格走在解約之前，本文先比較建案在簽約次一季與簽約當季的單價中位數，把契約分組，再從次一季結束那天起，追蹤當時仍然有效的契約。之後的 180 天內，降價 3% 以上的建案有 {low:.2f}% 的契約解約，價格持平的建案為 {flat:.2f}%，漲價 3% 以上的建案為 {high:.2f}%。持平與漲價的差距達 5% 顯著水準；降價與漲價的差距則未達，因為降價建案的契約只有 {n_low:,.0f} 份，其中 {seen_low:.0f} 份解約。</p>{f2}
<p>如果改用簽約後第二季起的所有後續價格分組，差距看起來大得多：簽約後 180 天內的解約率，後續價格較低者為 {v(move, "later prices lower"):.2f}%，較高者為 {v(move, "later prices higher"):.2f}%。但這些解約分別有 {early_low:.0f}% 與 {early_high:.0f}% 發生在後續價格出現之前，所以這個差距不能當作降價導致解約的證據。</p>""")),
            ("market", t("Market and total price", "市場與總價"), t(
                f"""<p>Kaohsiung's rate is {kh:.2f}%, more than twice the {base:.2f}% of the seven markets together; New Taipei's is the lowest, {v(city, 'New Taipei'):.2f}%. Kaohsiung is also where presale contracts fell most from the first half of 2024 to the first half of 2026, by {lost:.0f}%. By total price, contracts up to NT$10 million are cancelled most often, at {v(band, 'up to 10M'):.2f}%, and those from NT$20 to 40 million least, at {v(band, '20-40M'):.2f}%.</p>{f3}""",
                f"""<p>高雄的解約率為 {kh:.2f}%，是七大市場整體 {base:.2f}% 的兩倍以上，新北最低，為 {v(city, 'New Taipei'):.2f}%。從 2024 年上半年到 2026 年上半年，高雄的預售屋契約也減少最多，達 {lost:.0f}%。依總價來看，1,000 萬元以下的契約解約率最高，為 {v(band, 'up to 10M'):.2f}%；2,000 至 4,000 萬元最低，為 {v(band, '20-40M'):.2f}%。</p>{f3}""")),
        ],
        findings=found(t(
            [f"The later the signing, the sooner the cancellation. The first hypothesis broadly holds; only the fourth quarter of 2024 is slightly below the quarter before. Within a year the rate also rises, from {v(vint, '2024Q1', 365):.2f}% for the first quarter of 2024 to {v(vint, '2024Q3', 365):.2f}% for the third.",
             "Contracts are cancelled less often where the project's price rose after signing. Where it fell the rate is the highest of the three groups, but the gap is not significant at 5%, so the second hypothesis has support in direction only.",
             f"Cancellations take time to appear. Half of those seen so far came more than {delay['50%']:.0f} days after signing."],
            [f"越晚簽約，解約越快。第一個假說大致成立，只有 2024 年第 4 季略低於前一季。一年內的解約率也從 2024 年第 1 季的 {v(vint, '2024Q1', 365):.2f}% 升到第 3 季的 {v(vint, '2024Q3', 365):.2f}%。",
             "簽約後建案漲價的契約，解約率較低。降價建案的解約率在三組中最高，但差距未達 5% 顯著水準，第二個假說只得到方向上的支持。",
             f"解約需要時間才會浮現。已觀察到的解約，一半發生在簽約 {delay['50%']:.0f} 天之後。"])) + t1 + t(
            """<p>The direction agrees with cancellation under negative equity, the presale form of strategic default (Guiso, Sapienza, and Zingales, 2013): when the project's price falls below what the buyer paid, and the loan at handover is uncertain, some buyers give the contract up. These data do not yet prove it.</p>
<p>The rates here are lower bounds. They count only cancellations in files already updated, and will rise with later updates; most contracts have been followed for less than a year, and the handovers from 2026 on have not reached the files yet. For scale, Sinyi Realty counts 3,619 presale cancellations nationwide in 2025 from Ministry of the Interior data.</p>""",
            """<p>這個方向與負資產解約一致，也就是預售屋版本的策略性違約（Guiso, Sapienza, and Zingales, 2013）：當建案的售價跌破自己的買價，而交屋時的貸款又不確定，買方選擇放棄契約；以目前的資料還不能證實。</p>
<p>本文的解約率是下限，只計入資料檔已經更新的解約，會隨後續更新上升；多數契約的追蹤時間不到一年，2026 年起的交屋也還沒有反映在資料檔裡。作為規模的參考，信義房屋依內政部資料統計，2025 年全國預售屋解約共 3,619 件。</p>"""),
        sources=[price_files(), (t("National count", "全國件數"), t(f"Sinyi Realty, from the actual price registration, as reported by {weekly}Business Weekly</a>", f"信義房屋依內政部實價登錄統計，{weekly}商業周刊報導</a>"))],
        items=[("PRE.VOL", t("Presale contracts", "預售屋契約數")), ("PRE.PRICE", t("Presale price", "預售屋單價"))],
        refs=[ref("Guiso, L., Sapienza, P., and Zingales, L.", 2013, "The determinants of attitudes toward strategic default on mortgages", "Journal of Finance", "68(4), 1473–1515"),
              ref("Kaplan, E. L., and Meier, P.", 1958, "Nonparametric estimation from incomplete observations", "Journal of the American Statistical Association", "53(282), 457–481")])
