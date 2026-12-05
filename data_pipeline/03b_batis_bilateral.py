#!/usr/bin/env python3
"""Download bilateral BaTIS (balanced exports) year by year.

Keeps partner codes of length 3. Drops world aggregates (W) as partners
only when writing the gravity file; world totals stay in the exporter-world
file from 03_services_trade.py.
"""

from __future__ import annotations

import csv
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DEST = OUT / "batis_bilateral.csv"

YEARS = range(2015, 2026)
SERVICES = "SI2+SJ+SI+SK+SC+SD+SG"
BASE = (
    "https://sdmx.oecd.org/public/rest/data/"
    "OECD.SDD.TPS,DSD_BATIS@DF_BATIS/"
    f"..X.S.{SERVICES}.A.USD_EXC.B"
    "?startPeriod={year}&endPeriod={year}&format=csvfile"
)


def fetch(year: int) -> list[dict]:
    url = BASE.format(year=year)
    req = urllib.request.Request(url, headers={"User-Agent": "language-tax/0.1"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        body = resp.read().decode("utf-8", errors="replace")
    lines = [ln for ln in body.splitlines() if ln.strip()]
    if len(lines) < 2 or "OBS_VALUE" not in lines[0]:
        raise RuntimeError(f"{year}: unexpected payload ({len(body)} bytes)")
    rows = []
    for row in csv.DictReader(lines):
        exp = (row.get("REF_AREA") or "").strip()
        imp = (row.get("COUNTERPART_AREA") or "").strip()
        if len(exp) != 3 or len(imp) != 3:
            continue
        if exp == imp:
            continue
        try:
            val = float(row["OBS_VALUE"])
            y = int(row["TIME_PERIOD"])
        except (KeyError, TypeError, ValueError):
            continue
        rows.append(
            {
                "exporter": exp,
                "importer": imp,
                "year": y,
                "ebops": row.get("SERVICE") or "",
                "value_mn_usd": val,
            }
        )
    return rows


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    all_rows = []
    for year in YEARS:
        print(f"BaTIS bilateral {year} ...", flush=True)
        try:
            rows = fetch(year)
        except urllib.error.HTTPError as exc:
            print(f"  HTTP {exc.code}, retry in 5s", flush=True)
            time.sleep(5)
            rows = fetch(year)
        print(f"  {len(rows)} country-pair rows", flush=True)
        all_rows.extend(rows)
        time.sleep(0.5)
    if not all_rows:
        print("no bilateral rows", file=sys.stderr)
        raise SystemExit(2)
    fields = ["exporter", "importer", "year", "ebops", "value_mn_usd"]
    with DEST.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(all_rows)
    n_exp = len({r["exporter"] for r in all_rows})
    n_imp = len({r["importer"] for r in all_rows})
    years = sorted({r["year"] for r in all_rows})
    print(
        f"wrote {DEST}: {len(all_rows)} rows, {n_exp} exporters, "
        f"{n_imp} importers, {years[0]}-{years[-1]}"
    )


if __name__ == "__main__":
    main()
