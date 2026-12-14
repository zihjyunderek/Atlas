"""The NT$10 million ceiling: bunching of home prices at mortgage-policy thresholds.

Run from the repository root (after `uv run python -m atlas.panel`):

    uv run python studies/2026-12_Price-Thresholds/build.py

Two thresholds in Taiwan's mortgage rules can move where prices settle:

1. The youth home-loan cap. The 2023-08-01 youth loan (新青安) lends up to NT$10 million at
   up to 80% of the price, so a home up to NT$12.5 million is financed in full at the
   subsidised rate. NT$10 million is also the round number buyers search by.
2. The high-priced-home line (高價住宅). A home priced at or above NT$70 million in Taipei,
   NT$60 million in New Taipei or NT$40 million elsewhere gets a lower loan-to-value cap:
   40% until 2024-09-19, 30% from 2024-09-20 (the seventh round of credit controls). A
   price one dollar above the line cuts the loan by about half: a notch.

Method: bunching estimation (Chetty, Friedman, Olsen & Pistaferri, 2011; Kleven & Waseem,
2013; Kleven, 2016). Counts of transactions per NT$200,000 price bin are fitted with a
7th-degree polynomial outside a window around the threshold, with a dummy for bins that
start on a round million; the excess mass is the count in the window below the threshold
over the counterfactual, in units of the counterfactual count per bin. Standard errors from
a residual bootstrap (500 draws). Placebo thresholds at NT$9, 11 and 12 million.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from atlas import panel

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"
START, END = "2013-01-01", "2026-07-31"
PERIODS = {  # name: (first day, last day)
    "P0 before youth loan": ("2021-01-01", "2023-07-31"),
    "P1 youth loan, LTV 40%": ("2023-08-01", "2024-09-19"),
    "P2 seventh round, LTV 30%": ("2024-09-20", "2026-07-31"),
}
LUXURY = {"Taipei": 70e6, "New Taipei": 60e6}  # every other market: NT$40 million
LUXURY_OTHER = 40e6
BIN = 200_000
DEGREE = 7
REPS = 500
SEED = 20261215

log = logging.getLogger("price-thresholds")


def records() -> pd.DataFrame:
    """Residential sales and presale contracts, arm's length, cancelled contracts out."""
    df = panel.load(["kind", "city", "date", "price", "special", "presale_note", "cancelled"])
    df = df[~df["special"] & ~df["cancelled"] & (df["date"] >= START) & (df["date"] <= END)]
    df = df[~((df["kind"] == "sale") & df["presale_note"])]  # a delivery is not a new price
    return df.assign(year=df["date"].dt.year)


def shares(df: pd.DataFrame) -> pd.DataFrame:
    """Share of transactions at or below NT$10 and 12.5 million, by city and year."""
    lux = df["city"].map(LUXURY).fillna(LUXURY_OTHER)
    g = df.assign(le10=df["price"] <= 10e6, le125=df["price"] <= 12.5e6, luxury=df["price"] >= lux)
    out = (
        g.groupby(["city", "year"])
        .agg(
            n=("price", "size"),
            share_le_10m=("le10", "mean"),
            share_le_12_5m=("le125", "mean"),
            share_luxury=("luxury", "mean"),
            median_price=("price", "median"),
        )
        .reset_index()
    )
    total = (
        g.groupby("year")
        .agg(
            n=("price", "size"),
            share_le_10m=("le10", "mean"),
            share_le_12_5m=("le125", "mean"),
            share_luxury=("luxury", "mean"),
            median_price=("price", "median"),
        )
        .reset_index()
        .assign(city="Seven markets")
    )
    return pd.concat([out, total], ignore_index=True)


def bunching(
    x: np.ndarray, below: float, above: float, span: float, rng: np.random.Generator, offset: float = 0.0
) -> dict:
    """Excess mass just below zero in `x` (price minus threshold, NT$).

    Args:
        x: Distances to the threshold.
        below: Width of the bunching window below the threshold (NT$).
        above: Width of the window above it where mass may be missing (NT$).
        span: Half-width of the fitted range (NT$).
        offset: The threshold in NT$, to find the bins that start on a round million in price
            terms (0 when every pooled threshold is itself a round million).
    """
    edges = np.arange(-span, span + BIN, BIN)
    counts, _ = np.histogram(x, bins=edges)
    left = edges[:-1]
    z = (left + BIN / 2) / span
    excluded = (left >= -below) & (left < above)
    # a bin that starts on a round million in price terms is a round-number spike, not policy
    round_bin = np.isclose(np.mod(left + offset, 1_000_000), 0)
    design = np.column_stack([z**k for k in range(DEGREE + 1)] + [round_bin.astype(float)])

    def fit(c: np.ndarray) -> tuple[float, float, np.ndarray]:
        beta, *_ = np.linalg.lstsq(design[~excluded], c[~excluded], rcond=None)
        cf = design @ beta
        win_below = excluded & (left < 0)
        win_above = excluded & (left >= 0)
        per_bin = cf[win_below].mean()
        b = (c[win_below].sum() - cf[win_below].sum()) / per_bin
        m = (c[win_above].sum() - cf[win_above].sum()) / per_bin
        return b, m, cf

    b, m, cf = fit(counts.astype(float))
    resid = counts - cf
    draws = []
    for _ in range(REPS):
        c = cf + rng.choice(resid[~excluded], size=len(resid), replace=True)
        draws.append(fit(c)[:2])
    draws = np.array(draws)
    return {
        "n": int(counts.sum()),
        "excess_bins": b,
        "excess_se": draws[:, 0].std(ddof=1),
        "missing_bins": m,
        "missing_se": draws[:, 1].std(ddof=1),
        "count_below": int(counts[excluded & (left < 0)].sum()),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    OUT.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED)
    df = records()
    shares(df).round(4).to_csv(OUT / "price_band_shares.csv", index=False)

    rows, hist = [], []
    for period, (a, b) in PERIODS.items():
        p = df[(df["date"] >= a) & (df["date"] <= b)]
        # the youth-loan and round-number thresholds, with placebos, all seven markets pooled
        for t in (9e6, 10e6, 11e6, 12e6, 12.5e6):
            r = bunching((p["price"] - t).to_numpy(), below=600_000, above=200_000, span=4e6, rng=rng, offset=t)
            rows.append(
                {
                    "period": period,
                    "threshold": f"NT${t / 1e6:g}M",
                    "kind": "youth loan / round" if t in (10e6, 12.5e6) else "placebo",
                    **r,
                }
            )
        # the high-priced-home notch, distance to each market's own line, pooled
        lux = p["city"].map(LUXURY).fillna(LUXURY_OTHER)
        r = bunching((p["price"] - lux).to_numpy(), below=2e6, above=2e6, span=15e6, rng=rng)
        rows.append({"period": period, "threshold": "High-priced line", "kind": "LTV notch", **r})
        # placebo: the other markets' lines (e.g. NT$60 and 70 million in Taichung), equally round
        lines = (40e6, 60e6, 70e6)
        other = np.concatenate([(p["price"] - t)[lux != t].to_numpy() for t in lines])
        r = bunching(other, below=2e6, above=2e6, span=15e6, rng=rng)
        rows.append({"period": period, "threshold": "Another market's line", "kind": "placebo", **r})
        # the histogram around the lines, for the figure
        for name, x in (("10M", p["price"] - 10e6), ("luxury", p["price"] - lux)):
            span = 4e6 if name == "10M" else 15e6
            c, e = np.histogram(x, bins=np.arange(-span, span + BIN, BIN))
            hist.append(pd.DataFrame({"period": period, "threshold": name, "bin_start": e[:-1], "count": c}))
        log.info("%s done (%d records)", period, len(p))
    res = pd.DataFrame(rows)
    res["excess_t"] = res["excess_bins"] / res["excess_se"]
    res.round(3).to_csv(OUT / "bunching.csv", index=False)
    pd.concat(hist).to_csv(OUT / "histograms.csv", index=False)
    log.info(
        "bunching:\n%s",
        res[["period", "threshold", "n", "excess_bins", "excess_se", "missing_bins"]].round(2).to_string(),
    )


if __name__ == "__main__":
    main()
