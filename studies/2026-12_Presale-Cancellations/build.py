"""The cancellation cohorts: survival of presale contracts after the credit freeze.

Run from the repository root (after `uv run python -m atlas.panel`):

    uv run python studies/2026-12_Presale-Cancellations/build.py

Since 2023-07-01 a cancelled presale contract must be reported within 30 days, and the
real-price files mark it (`解約情形`, with the cancellation date). Each season's file carries
the cancellations known when the publisher last wrote it, so a contract is followed from
signing until that date less 30 days (its censoring date). Kaplan-Meier estimates of the
cumulative cancellation share, with Greenwood standard errors, by quarter of signing, city,
price band, whether the contract was signed before the seventh round of credit controls
(2024-09-20) and how the project's later prices moved.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from atlas import market, panel

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"
START, END = "2023-07-01", "2026-07-31"
REPORT_LAG = pd.Timedelta(days=30)
SEVENTH = pd.Timestamp("2024-09-20")
HORIZONS = (180, 365, 540)  # days after signing
BANDS = [0, 10e6, 20e6, 40e6, np.inf]
BAND_LABELS = ["up to 10M", "10-20M", "20-40M", "40M+"]
MOVE = 0.03  # project price moved by more than 3%

log = logging.getLogger("presale-cancellations")


def contracts() -> pd.DataFrame:
    """Presale contracts signed in the reporting era, with time at risk and the event."""
    df = panel.load()
    df = df[(df["kind"] == "presale") & ~df["special"] & (df["date"] >= START) & (df["date"] <= END)].copy()
    censor = df["written"] - REPORT_LAG
    event = df["cancelled"] & df["cancel_date"].notna() & (df["cancel_date"] <= censor)
    end = np.where(event, df["cancel_date"], censor)
    df["days"] = (pd.to_datetime(end) - df["date"]).dt.days
    df["event"] = event
    df = df[df["days"] >= 0]
    df["vintage"] = df["date"].dt.to_period("Q").astype(str)
    df["before_seventh"] = np.where(df["date"] < SEVENTH, "signed before 2024-09-20", "signed after")
    df["band"] = pd.cut(df["price"], BANDS, labels=BAND_LABELS, right=True).astype(str)
    return df


def project_move(df: pd.DataFrame) -> pd.Series:
    """How the project's later contracts were priced against this contract's quarter.

    Median price per ping of the project's contracts signed six months or more after the
    contract, against the median of its contracts in the contract's own quarter (five or
    more contracts each). Ex post by construction: a descriptive split, not a forecast.
    """
    p = df.dropna(subset=["project", "price_per_ping"]).assign(
        pid=lambda d: d["city"] + "|" + d["district"] + "|" + d["project"]
    )
    p = market.trim(p.assign(year=p["date"].dt.year), "price_per_ping", ["city", "year"])
    q = p.groupby(["pid", p["date"].dt.to_period("Q")])["price_per_ping"].agg(["median", "size"])
    q = q[q["size"] >= 5]["median"].unstack()
    out = pd.Series(np.nan, index=df.index)
    pid = df["city"] + "|" + df["district"] + "|" + df["project"].fillna("")
    quarter = df["date"].dt.to_period("Q")
    cols = list(q.columns)
    later = {}
    for i, c in enumerate(cols):
        future = [k for k in cols[i + 2 :]]  # two quarters on = six months or more
        later[c] = q[future].median(axis=1) if future else pd.Series(np.nan, index=q.index)
    for c in cols:
        sel = (quarter == c) & pid.isin(q.index)
        if sel.any():
            now = q[c].reindex(pid[sel]).to_numpy()
            fut = later[c].reindex(pid[sel]).to_numpy()
            out[sel] = fut / now - 1
    return out


def km(days: np.ndarray, event: np.ndarray, horizons=HORIZONS) -> dict:
    """Kaplan-Meier cumulative incidence 1 - S(t) at `horizons`, Greenwood standard errors."""
    order = np.argsort(days)
    d, e = days[order], event[order]
    times = np.unique(d[e])
    at_risk = len(d) - np.searchsorted(d, times, side="left")
    deaths = np.array([np.sum((d == t) & e) for t in times])
    s = np.cumprod(1 - deaths / at_risk)
    with np.errstate(divide="ignore", invalid="ignore"):
        gw = np.cumsum(deaths / (at_risk * (at_risk - deaths)))
    out = {"contracts": len(d), "cancelled": int(e.sum())}
    for h in horizons:
        k = np.searchsorted(times, h, side="right") - 1
        surv, var = (1.0, 0.0) if k < 0 else (s[k], s[k] ** 2 * gw[k])
        followed = int(np.sum(d >= h))
        out[f"cum_{h}d_pct"] = 100 * (1 - surv) if followed >= 100 else np.nan
        out[f"se_{h}d_pct"] = 100 * np.sqrt(var) if followed >= 100 else np.nan
        out[f"at_risk_{h}d"] = followed
    return out


def table(df: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = [{by: k, **km(g["days"].to_numpy(), g["event"].to_numpy())} for k, g in df.groupby(by)]
    rows.append({by: "All", **km(df["days"].to_numpy(), df["event"].to_numpy())})
    return pd.DataFrame(rows)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    OUT.mkdir(exist_ok=True)
    df = contracts()
    log.info("contracts %d, cancellations observed %d", len(df), df["event"].sum())
    move = project_move(df)
    df["project_move"] = np.select(
        [move < -MOVE, move > MOVE, move.notna()],
        ["later prices lower", "later prices higher", "later prices flat"],
        "no later prices",
    )

    tables = {by: table(df, by) for by in ("vintage", "city", "band", "before_seventh", "project_move")}
    for by, t in tables.items():
        t.round(3).to_csv(OUT / f"km_by_{by}.csv", index=False)

    # monthly count of cancellations by the month they happened (observed, a lower bound)
    ev = df[df["event"]]
    monthly = ev.groupby(ev["cancel_date"].dt.to_period("M")).size().rename("cancellations")
    monthly.index = monthly.index.astype(str)
    monthly.to_csv(OUT / "cancellations_by_month.csv")
    # the delay from signing to cancellation
    delay = ev["days"].describe(percentiles=[0.25, 0.5, 0.75]).round(1)
    delay.to_csv(OUT / "delay_days.csv", header=["value"])
    log.info("vintage table:\n%s", tables["vintage"].round(2).to_string())


if __name__ == "__main__":
    main()
