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

The split by later prices looks ahead: most early cancellations came before those prices
existed. `after_price_news` puts the order right: contracts are split by the project's price
in the quarter after signing and followed only from the end of that quarter.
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


def project_id(df: pd.DataFrame) -> pd.Series:
    return df["city"] + "|" + df["district"] + "|" + df["project"].fillna("")


def project_quarters(df: pd.DataFrame) -> pd.DataFrame:
    """Median price per ping by project (rows) and quarter (columns), five or more contracts each."""
    p = df.dropna(subset=["project", "price_per_ping"]).assign(
        pid=lambda d: d["city"] + "|" + d["district"] + "|" + d["project"]
    )
    p = market.trim(p.assign(year=p["date"].dt.year), "price_per_ping", ["city", "year"])
    q = p.groupby(["pid", p["date"].dt.to_period("Q")])["price_per_ping"].agg(["median", "size"])
    return q[q["size"] >= 5]["median"].unstack()


def project_move(df: pd.DataFrame, q: pd.DataFrame) -> pd.Series:
    """How the project's later contracts were priced against this contract's quarter.

    Median of the project's quarterly prices from the second quarter after the quarter of
    signing on (three to six months after the contract at the earliest), against its price
    in the quarter of signing. Ex post by construction: a descriptive split, not a forecast.
    """
    out = pd.Series(np.nan, index=df.index)
    pid = project_id(df)
    quarter = df["date"].dt.to_period("Q")
    cols = list(q.columns)
    later = {}
    for i, c in enumerate(cols):
        future = [k for k in cols[i + 2 :]]
        later[c] = q[future].median(axis=1) if future else pd.Series(np.nan, index=q.index)
    for c in cols:
        sel = (quarter == c) & pid.isin(q.index)
        if sel.any():
            now = q[c].reindex(pid[sel]).to_numpy()
            fut = later[c].reindex(pid[sel]).to_numpy()
            out[sel] = fut / now - 1
    return out


def timing(df: pd.DataFrame) -> pd.DataFrame:
    """Of the contracts cancelled within 180 days, how many were cancelled before the first
    quarter that enters the later prices had begun."""
    first = (df["date"].dt.to_period("Q") + 2).dt.start_time
    ev = df[df["event"] & (df["days"] <= 180)]
    before = (ev["cancel_date"] < first[ev.index]).groupby(ev["project_move"])
    out = before.agg(cancelled_180d="size", before_later_prices="sum")
    out["before_pct"] = 100 * out["before_later_prices"] / out["cancelled_180d"]
    return out


def after_price_news(df: pd.DataFrame, q: pd.DataFrame) -> pd.DataFrame:
    """Contracts split by what was known before they are followed: the project's price in the
    quarter after signing against the quarter of signing. Follow-up starts at the end of that
    quarter, for contracts still in force and still observed then; days count from there."""
    long = q.stack()
    pid, quarter = project_id(df), df["date"].dt.to_period("Q")
    at = lambda k: long.reindex(pd.MultiIndex.from_arrays([pid, quarter + k])).to_numpy()  # noqa: E731
    move = at(1) / at(0) - 1
    known = (quarter + 1).dt.end_time.dt.normalize()
    left = df["date"] + pd.to_timedelta(df["days"], unit="D")
    out = df.assign(days=(left - known).dt.days)
    out["next_quarter_price"] = np.select([move < -MOVE, move > MOVE], ["lower", "higher"], "flat")
    return out[(out["days"] > 0) & ~np.isnan(move)]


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


def news_gaps(s: pd.DataFrame, horizon: int = 180, draws: int = 500) -> pd.DataFrame:
    """Gaps between the groups of `after_price_news` in the share cancelled within `horizon`
    days, with standard errors and 95% intervals from redrawing whole projects, because
    contracts of one project are cancelled together more often than chance would have it."""
    code, projects = pd.factorize(project_id(s))
    groups = {}
    for k, g in s.assign(code=code).sort_values("days").groupby("next_quarter_price"):
        d, e = g["days"].to_numpy(), g["event"].to_numpy()
        hit = np.flatnonzero(e & (d <= horizon))
        groups[k] = (g["code"].to_numpy(), hit, np.searchsorted(d, d[hit]))

    def shares(weight: np.ndarray) -> dict:
        out = {}
        for k, (c, hit, first) in groups.items():
            w = weight[c]
            at_risk = w[::-1].cumsum()[::-1]
            dead = pd.Series(w[hit]).groupby(first).sum()
            out[k] = 100 * (1 - np.prod(1 - dead.to_numpy() / at_risk[dead.index]))
        return out

    rng = np.random.default_rng(20261223)
    n = len(projects)
    point = shares(np.ones(n))
    boot = pd.DataFrame([shares(np.bincount(rng.integers(0, n, n), minlength=n).astype(float)) for _ in range(draws)])
    rows = []
    for a, b in (("lower", "higher"), ("flat", "higher")):
        gap = boot[a] - boot[b]
        lo, hi = np.percentile(gap, [2.5, 97.5])
        rows.append({"gap": f"{a} less {b}", "points": point[a] - point[b], "se": gap.std(), "low": lo, "high": hi})
    return pd.DataFrame(rows)


def table(df: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = [{by: k, **km(g["days"].to_numpy(), g["event"].to_numpy())} for k, g in df.groupby(by)]
    rows.append({by: "All", **km(df["days"].to_numpy(), df["event"].to_numpy())})
    return pd.DataFrame(rows)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    OUT.mkdir(exist_ok=True)
    df = contracts()
    log.info("contracts %d, cancellations observed %d", len(df), df["event"].sum())
    prices = project_quarters(df)
    move = project_move(df, prices)
    df["project_move"] = np.select(
        [move < -MOVE, move > MOVE, move.notna()],
        ["later prices lower", "later prices higher", "later prices flat"],
        "no later prices",
    )

    tables = {by: table(df, by) for by in ("vintage", "city", "band", "before_seventh", "project_move")}
    for by, t in tables.items():
        t.round(3).to_csv(OUT / f"km_by_{by}.csv", index=False)

    timing(df).round(1).to_csv(OUT / "timing_of_later_prices.csv")
    followed = after_price_news(df, prices)
    news, gaps = table(followed, "next_quarter_price"), news_gaps(followed)
    news.round(3).to_csv(OUT / "km_after_price_news.csv", index=False)
    gaps.round(3).to_csv(OUT / "km_after_price_news_gaps.csv", index=False)
    log.info("after the price news:\n%s\n%s", news.round(2).to_string(), gaps.round(2).to_string())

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
