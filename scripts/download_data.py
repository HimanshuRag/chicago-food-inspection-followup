#!/usr/bin/env python3
"""Download Chicago food inspections for 2023-2025 from Chicago Data Portal.

Source : City of Chicago, "Food Inspections" (dataset 4ijn-s7e5)
         https://data.cityofchicago.org/Health-Human-Services/Food-Inspections/4ijn-s7e5
Scope  : inspections dated 1 January 2023 through 31 December 2025.

The script requests only the columns used in this project, orders by inspection_id,
checks the row count against the source count(*) for the same filter, and writes
data/raw/chicago_food_inspections_2023_2025.csv.gz plus data/reference/source_manifest.json.

Usage: python scripts/download_data.py
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "chicago_food_inspections_2023_2025.csv.gz"
MANIFEST = ROOT / "data" / "reference" / "source_manifest.json"
BASE = "https://data.cityofchicago.org/resource/4ijn-s7e5"
COLUMNS = [
    "inspection_id", "dba_name", "aka_name", "license_", "facility_type", "risk",
    "address", "zip", "inspection_date", "inspection_type", "results", "latitude", "longitude",
]
WHERE = "inspection_date >= '2023-01-01T00:00:00' AND inspection_date < '2026-01-01T00:00:00'"
EXPECTED_COLUMNS = set(COLUMNS)


def get(url: str, params: dict[str, str]) -> bytes:
    full = url + "?" + urllib.parse.urlencode(params)
    last: Exception | None = None
    for attempt in range(1, 7):
        try:
            req = urllib.request.Request(full, headers={"User-Agent": "chicago-food-inspection-ba/1.0"})
            with urllib.request.urlopen(req, timeout=180) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            last = exc
            wait = min(60, 2 ** attempt)
            print(f"attempt {attempt}/6 failed: {exc}; retrying in {wait}s", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"Giving up after 6 attempts: {last}")


def main() -> None:
    count_body = get(BASE + ".json", {"$select": "count(*) as n", "$where": WHERE})
    source_count = int(json.loads(count_body)[0]["n"])
    print(f"source count for scope: {source_count}", flush=True)

    body = get(
        BASE + ".csv",
        {
            "$select": ",".join(COLUMNS),
            "$where": WHERE,
            "$order": "inspection_id",
            "$limit": "200000",
        },
    )
    text = body.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        raise SystemExit("download returned no rows")
    if set(rows[0].keys()) != EXPECTED_COLUMNS:
        raise SystemExit(f"unexpected columns: {sorted(rows[0].keys())}")
    ids = {r["inspection_id"] for r in rows}
    if len(rows) != source_count or len(ids) != source_count:
        raise SystemExit(
            f"row check failed: downloaded {len(rows)} rows, {len(ids)} distinct inspection_id, source {source_count}"
        )

    RAW.parent.mkdir(parents=True, exist_ok=True)
    tmp = RAW.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", newline="") as fh:
        fh.write(text if text.endswith("\n") else text + "\n")
    tmp.replace(RAW)

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "dataset": "Food Inspections",
        "dataset_id": "4ijn-s7e5",
        "publisher": "City of Chicago",
        "portal": "https://data.cityofchicago.org/Health-Human-Services/Food-Inspections/4ijn-s7e5",
        "scope": "inspection_date from 2023-01-01 through 2025-12-31",
        "source_count": source_count,
        "downloaded_rows": len(rows),
        "distinct_inspection_id": len(ids),
        "columns": COLUMNS,
        "downloaded_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": "violations text is not downloaded; it is not used in this analysis.",
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {RAW} ({RAW.stat().st_size} bytes)", flush=True)


if __name__ == "__main__":
    main()
