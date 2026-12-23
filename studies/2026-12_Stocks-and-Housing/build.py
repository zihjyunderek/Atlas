"""Stocks up, homes down: does the stock market pull money out of housing?

Run from the repository root (after `uv run python -m atlas.panel`):

    uv run python studies/2026-12_Stocks-and-Housing/build.py

Monthly presale contracts and existing-home sales in the seven markets (the real-price
files) against the TAIEX (Taiwan Stock Exchange; a copy in `data/inputs/`). Local
projections (Jorda, 2005): the change in log housing volume from month t-1 to t+h on the
TAIEX return over the three months to t, with three lags of the volume change, calendar-month
dummies, a linear trend and dummies for the youth-loan period (2023-08 to 2026-07) and the
seventh round of credit controls (from 2024-09-20); Newey-West standard errors with h + 3
lags. Estimated over 2013-01 to the last complete month, and separately for the districts
around the three science parks, where stock wealth is concentrated in technology employees.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from atlas import panel

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"
INPUTS = OUT / "inputs"
START = "2013-01-01"
END = {"presale": "2026-07-31", "sale": "2026-06-30"}
HORIZONS = range(0, 7)
LAGS = 3
YOUTH = ("2023-08", "2026-07")
SEVENTH = "2024-09"
# districts within commuting reach of the Hsinchu, Central and Southern Taiwan Science Parks
TECH = {
    "Hsinchu City": None,  # the whole city
    "Hsinchu County": ["竹北市", "寶山鄉", "竹東鎮"],
    "Taichung": ["西屯區", "大雅區", "南屯區"],
    "Tainan": ["善化區", "新市區", "安定區", "永康區"],
    "Kaohsiung": ["楠梓區", "橋頭區", "路竹區", "岡山區"],
}

log = logging.getLogger("stocks-and-housing")


def is_tech(df: pd.DataFrame) -> pd.Series:
    out = pd.Series(False, index=df.index)
    for city, districts in TECH.items():
        sel = df["city"] == city
        out |= sel if districts is None else sel & df["district"].isin(districts)
    return out


def volumes() -> pd.DataFrame:
    """Monthly counts: presale contracts and existing-home sales, all and tech districts."""
    df = panel.load(["kind", "city", "district", "date", "special", "presale_note"])
    df = df[~df["special"] & (df["date"] >= START)]
    df = df[~((df["kind"] == "sale") & df["presale_note"])]
    df = df[df["date"] <= df["kind"].map(END)]
    df = df.assign(month=df["date"].dt.to_period("M"), tech=is_tech(df))
    total = df.groupby(["month", "kind"]).size().unstack()
    tech = df[df["tech"]].groupby(["month", "kind"]).size().unstack().add_suffix("_tech")
    rest = df[~df["tech"]].groupby(["month", "kind"]).size().unstack().add_suffix("_rest")
    out = pd.concat([total, tech, rest], axis=1)
    out.index = out.index.to_timestamp()
    return out


def taiex() -> pd.DataFrame:
    """Month-end TAIEX close and the month's traded value (NT$ billion)."""
    d = pd.read_csv(INPUTS / "taiex_twse.csv", parse_dates=["date"]).set_index("date")
    m = pd.DataFrame({"taiex": d["close"].resample("MS").last(), "value_bn": d["value_twd"].resample("MS").sum() / 1e9})
    m["ret_1m"] = np.log(m["taiex"]).diff()
    m["ret_3m"] = np.log(m["taiex"]).diff(3)
    m["ret_12m"] = np.log(m["taiex"]).diff(12)
    return m


def local_projection(y: pd.Series, x: pd.Series, h: int) -> tuple[float, float, int]:
    """Coefficient on `x` of log(y[t+h]) - log(y[t-1]); Newey-West standard error."""
    ly = np.log(y)
    dep = ly.shift(-h) - ly.shift(1)
    lags = pd.concat({f"dly_{k}": ly.diff().shift(k) for k in range(1, LAGS + 1)}, axis=1)
    month = pd.get_dummies(y.index.month, prefix="m", drop_first=True, dtype=float)
    month.index = y.index
    trend = pd.Series(np.arange(len(y)) / 12.0, index=y.index, name="trend")
    ym = y.index.to_period("M").astype(str)
    policy = pd.DataFrame(
        {"youth": ((ym >= YOUTH[0]) & (ym <= YOUTH[1])).astype(float), "seventh": (ym >= SEVENTH).astype(float)},
        index=y.index,
    )
    data = pd.concat([dep.rename("dep"), x.rename("x"), lags, month, trend, policy], axis=1).dropna()
    fit = sm.OLS(data["dep"], sm.add_constant(data.drop(columns="dep"))).fit(
        cov_type="HAC", cov_kwds={"maxlags": h + LAGS}
    )
    return float(fit.params["x"]), float(fit.bse["x"]), int(fit.nobs)


def level_model(y: pd.Series, m: pd.DataFrame) -> pd.DataFrame:
    """Log volume on the past-year TAIEX return and the two policy periods, with calendar-month
    dummies and a linear trend; Newey-West standard errors with 12 lags. The policy
    coefficients are log points against the rest of the sample."""
    ym = y.index.to_period("M").astype(str)
    month = pd.get_dummies(y.index.month, prefix="m", drop_first=True, dtype=float)
    month.index = y.index
    x = pd.DataFrame(
        {
            "ret_12m": m["ret_12m"].reindex(y.index),
            "youth": ((ym >= YOUTH[0]) & (ym <= YOUTH[1])).astype(float),
            "seventh": (ym >= SEVENTH).astype(float),
            "trend": np.arange(len(y)) / 12.0,
        },
        index=y.index,
    ).join(month)
    data = pd.concat([np.log(y).rename("dep"), x], axis=1).dropna()
    fit = sm.OLS(data["dep"], sm.add_constant(data.drop(columns="dep"))).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    keep = ["ret_12m", "youth", "seventh"]
    return pd.DataFrame(
        {
            "coef": fit.params[keep],
            "se": fit.bse[keep],
            "t": fit.tvalues[keep],
            "pct_effect": 100 * (np.exp(fit.params[keep]) - 1),
            "n": int(fit.nobs),
        }
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    OUT.mkdir(exist_ok=True)
    m = volumes().join(taiex(), how="left")
    m.index.name = "month"
    m.round(4).to_csv(OUT / "monthly.csv")

    rows = []
    for series in ("presale", "sale", "presale_tech", "presale_rest", "sale_tech", "sale_rest"):
        y = m[series].dropna()
        y = y[y > 0]
        if series.startswith("presale"):
            y = y[y.index >= "2021-07-01"]  # presale contracts are filed within 30 days only since the 2021 reform
        for h in HORIZONS:
            b, se, n = local_projection(y, m["ret_3m"].reindex(y.index), h)
            rows.append({"series": series, "h": h, "beta": b, "se": se, "t": b / se, "n": n})
    lp = pd.DataFrame(rows)
    lp.round(4).to_csv(OUT / "local_projections.csv", index=False)

    # the return over the twelve months to t runs to the end of the month the homes were sold in;
    # the lagged version ends a month earlier, so all of it was known when the month began
    for name, x in (("level_model", m), ("level_model_lagged", m.assign(ret_12m=m["ret_12m"].shift(1)))):
        levels = []
        for series, start in (("sale", START), ("presale", "2021-07-01")):
            y = m[series].dropna()
            levels.append(level_model(y[y.index >= start], x).assign(series=series))
        pd.concat(levels).rename_axis("term").reset_index().round(4).to_csv(OUT / f"{name}.csv", index=False)

    # rolling two-year correlation of the monthly TAIEX return with the volume change
    corr = pd.DataFrame({s: np.log(m[s]).diff().rolling(24).corr(m["ret_1m"]) for s in ("presale", "sale")})
    corr.round(3).to_csv(OUT / "rolling_correlation.csv")

    # the seesaw years: TAIEX change against volume change, calendar years
    # (first halves, so that 2026 compares like with like: its later months are still being filed)
    h1 = m[m.index.month <= 6]
    yr = h1.groupby(h1.index.year).agg(
        taiex_june=("taiex", "last"), presale_h1=("presale", "sum"), sale_h1=("sale", "sum")
    )
    yr["taiex_chg_pct"] = 100 * yr["taiex_june"].pct_change()
    yr["presale_chg_pct"] = 100 * yr["presale_h1"].pct_change()
    yr["sale_chg_pct"] = 100 * yr["sale_h1"].pct_change()
    yr.index.name = "year"
    yr.round(2).to_csv(OUT / "first_half_by_year.csv")
    log.info("local projections:\n%s", lp.round(3).to_string())


if __name__ == "__main__":
    main()
