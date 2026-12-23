"""Households and people by age group and town, from the open API of the household registration office.

    uv run python -m atlas.population

One row per town and month in data/staged/population_town.csv: ym (ROC year and month), code (8-digit
town code), site, hh, pop, p65, p014, p2544. December of each year from 2018, and the newest month.
The API serves villages by single year of age, four pages a month and about 330 MB in all; pages
already in data/raw/household_registration/ are not downloaded again.
"""

from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from atlas import catalog

log = logging.getLogger(__name__)

STAGED = catalog.ROOT / "data" / "staged" / "population_town.csv"
MONTHS = ("10712", "10812", "10912", "11012", "11112", "11212", "11312", "11412", "11511")
PAGES = range(1, 5)
COLUMNS = ["ym", "code", "site", "hh", "pop", "p65", "p014", "p2544"]


def rows(path: Path) -> list[tuple]:
    """The villages of one API page, ages summed into the three groups the data items use."""
    out = []
    for r in json.loads(path.read_text(encoding="utf-8")).get("responseData") or []:
        ages: dict[int, int] = {}
        for k, v in r.items():
            if k.startswith("people_age_"):                          # people_age_034_m, people_age_100up_f
                a = int(k.split("_")[2][:3])
                ages[a] = ages.get(a, 0) + int(v or 0)
        groups = [sum(n for a, n in ages.items() if lo <= a <= hi) for lo, hi in ((65, 200), (0, 14), (25, 44))]
        ym = r.get("statistic_yyymm") or r["\ufeffstatistic_yyymm"]  # the API puts a byte order mark in the first key
        site = r["site_id"].replace("\u3000", "")
        out.append((ym, r["district_code"][:8], site, int(r["household_no"]), int(r["people_total"]), *groups))
    return out


def towns(files: list[Path]) -> pd.DataFrame:
    d = pd.DataFrame([r for f in files for r in rows(f)], columns=COLUMNS)
    return d.groupby(["ym", "code", "site"], as_index=False).sum()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ds = catalog.load()["household_registration"]
    wanted = [{"ym": ym, "page": str(p)} for ym in MONTHS for p in PAGES]
    with ThreadPoolExecutor(4) as pool:
        files = list(pool.map(lambda w: catalog.newest(ds, **w) or catalog.download(ds, **w), wanted))
    d = towns(files)
    d.to_csv(STAGED, index=False, lineterminator="\n")
    log.info("%d towns and months in %s", len(d), STAGED)


if __name__ == "__main__":
    main()
