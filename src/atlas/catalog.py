"""The dataset catalogue (data/catalog.yaml) and the downloader that follows it."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "data" / "catalog.yaml"
RAW = ROOT / "data" / "raw"
REQUIRED = ("title", "provider", "landing", "download", "frequency", "licence", "unit", "url_checked")


@dataclass(frozen=True)
class Dataset:
    key: str
    title: str
    provider: str
    landing: str
    download: str | None
    frequency: str
    licence: str
    unit: str
    url_checked: str | None


def load(path: Path = CATALOG) -> dict[str, Dataset]:
    """Every dataset in the catalogue; fails fast on a missing field."""
    with path.open(encoding="utf-8") as fh:
        entries = yaml.safe_load(fh)["datasets"]
    out = {}
    for key, d in entries.items():
        missing = [f for f in REQUIRED if f not in d]
        if missing:
            raise ValueError(f"catalogue entry {key!r} lacks {missing}")
        out[key] = Dataset(key=key, **{f: (None if d[f] is None else str(d[f])) for f in REQUIRED})
    return out


def _name(ds: Dataset, fmt: dict[str, str]) -> str:
    suffix = "-".join(f"{k}{v}" for k, v in sorted(fmt.items())) or "file"
    return f"{ds.key}_{suffix}.bin"


def newest(ds: Dataset, **fmt: str) -> Path | None:
    """The newest copy of one file already in data/raw/, or None."""
    found = sorted((RAW / ds.key).glob(f"*/{_name(ds, fmt)}"))
    return found[-1] if found else None


def download(ds: Dataset, timeout: int = 120, **fmt: str) -> Path:
    """Fetch one file of `ds` into data/raw/<key>/<today>/ with a provenance record.

    Args:
        ds: Catalogue entry with a download URL template.
        **fmt: Values for the URL template, e.g. season="113S2".

    Raises:
        ValueError: The entry has no download URL yet.
        requests.HTTPError: The server refused the request.
    """
    if not ds.download:
        raise ValueError(f"{ds.key}: no download URL in the catalogue yet (see its landing page {ds.landing})")
    url = ds.download.format(**fmt)
    target = RAW / ds.key / date.today().isoformat()
    target.mkdir(parents=True, exist_ok=True)
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    out = target / _name(ds, fmt)
    out.write_bytes(resp.content)
    meta = {"url": url, "bytes": len(resp.content), "sha256": hashlib.sha256(resp.content).hexdigest(),
            "provider": ds.provider, "licence": ds.licence, "downloaded": date.today().isoformat()}
    out.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return out
