#!/usr/bin/env python3
"""Probe services-trade sources and write a coverage note.

The gravity specification needs WTO-OECD BaTIS at EBOPS 2010.
That file is not a stable anonymous CSV. This script:

1. Tries the OECD SDMX REST API for BaTIS.
2. If that fails, pulls World Bank WDI commercial-service exports
   and ICT-service exports as a coverage check (not the estimation sample).
3. Writes data/processed/COVERAGE.md. Never invents a trade flow.
"""

from __future__ import annotations

import csv
import json
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

OECD_URLS = [
    # OECD Data API v1-style guesses. Any 200 with SDMX JSON is a hit.
    "https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_TIS@DF_TIS/all?startPeriod=2015&endPeriod=2024&format=jsondata",
    "https://stats.oecd.org/SDMX-JSON/data/BATIS/all/all",
]

WB_URL = (
    "https://api.worldbank.org/v2/country/all/indicator/{indicator}"
    "?format=json&date=2015:2024&per_page=20000"
)
WB_INDICATORS = {
    "TX.VAL.SERV.CD.WT": "Commercial service exports, current USD (BPM6)",
    "BX.GSR.CCIS.CD": "ICT service exports, current USD",
    "NY.GDP.PCAP.KD": "GDP per capita, constant 2015 USD",
    "IT.NET.USER.ZS": "Individuals using the Internet, percent of population",
}


def get(url: str, timeout: int = 60):
    req = urllib.request.Request(url, headers={"User-Agent": "language-tax/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()


def try_oecd() -> str:
    notes = []
    RAW.mkdir(parents=True, exist_ok=True)
    for url in OECD_URLS:
        try:
            status, body = get(url)
            dest = RAW / "oecd_probe.bin"
            dest.write_bytes(body[:2000])
            notes.append(f"OECD probe {url} -> HTTP {status}, {len(body)} bytes")
            if status == 200 and len(body) > 500 and b"error" not in body[:200].lower():
                (RAW / "oecd_batis_or_tis.json").write_bytes(body)
                notes.append("Saved OECD payload to data/raw/oecd_batis_or_tis.json")
                return "\n".join(notes)
        except urllib.error.HTTPError as exc:
            notes.append(f"OECD probe {url} -> HTTP {exc.code}")
        except Exception as exc:
            notes.append(f"OECD probe {url} -> {type(exc).__name__}: {exc}")
    notes.append(
        "BaTIS was not downloaded. Manual step: OECD Data Explorer, "
        "Balanced International Trade in Services, EBOPS 2010, 2015 onward, "
        "save as data/raw/batis.csv."
    )
    return "\n".join(notes)


def pull_wdi() -> tuple[str, dict]:
    RAW.mkdir(parents=True, exist_ok=True)
    notes = []
    coverage = {}
    for code, label in WB_INDICATORS.items():
        url = WB_URL.format(indicator=code)
        dest = RAW / f"wdi_{code}.json"
        try:
            status, body = get(url)
            dest.write_bytes(body)
            payload = json.loads(body.decode("utf-8"))
            if not isinstance(payload, list) or len(payload) < 2:
                notes.append(f"WDI {code}: unexpected JSON")
                continue
            rows = [r for r in payload[1] if r.get("value") is not None]
            years = sorted({int(r["date"]) for r in rows})
            countries = sorted(
                {
                    r["countryiso3code"]
                    for r in rows
                    if r.get("countryiso3code") and len(r["countryiso3code"]) == 3
                }
            )
            coverage[code] = {
                "label": label,
                "n_obs": len(rows),
                "n_countries": len(countries),
                "year_min": years[0] if years else None,
                "year_max": years[-1] if years else None,
            }
            notes.append(
                f"WDI {code} ({label}): {len(rows)} observations, "
                f"{len(countries)} countries, {years[0]}-{years[-1]}"
            )
            # Flatten a CSV for inspection.
            csv_path = OUT / f"wdi_{code}.csv"
            OUT.mkdir(parents=True, exist_ok=True)
            with csv_path.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(
                    f,
                    fieldnames=["iso3", "country", "year", "value"],
                )
                w.writeheader()
                for r in rows:
                    iso = r.get("countryiso3code") or ""
                    if len(iso) != 3:
                        continue
                    w.writerow(
                        {
                            "iso3": iso,
                            "country": r["country"]["value"],
                            "year": r["date"],
                            "value": r["value"],
                        }
                    )
        except Exception as exc:
            notes.append(f"WDI {code} failed: {type(exc).__name__}: {exc}")
    return "\n".join(notes), coverage


def write_coverage(oecd_note: str, wdi_note: str, coverage: dict):
    kappa_langs = 0
    kappa_path = OUT / "kappa_by_language.csv"
    if kappa_path.exists():
        with kappa_path.open(encoding="utf-8") as f:
            kappa_langs = sum(1 for _ in f) - 1
    n_countries = 0
    ck = OUT / "country_kappa.csv"
    if ck.exists():
        with ck.open(encoding="utf-8") as f:
            n_countries = sum(1 for _ in f) - 1

    serv = coverage.get("TX.VAL.SERV.CD.WT", {})
    ict = coverage.get("BX.GSR.CCIS.CD", {})
    lines = [
        "# Coverage (written by the pipeline, 2 December 2026)",
        "",
        "## Language tax",
        f"- Languages with kappa: {kappa_langs}",
        f"- Countries with a CLDR-weighted kappa: {n_countries}",
        "",
        "## Services trade",
        "",
        "### OECD / BaTIS",
        oecd_note,
        "",
        "### World Bank WDI (coverage check, not the gravity sample)",
        wdi_note,
        "",
        "## Gravity sample status",
        "",
        "The main specification needs bilateral exporter-importer-sector-year",
        "exports at EBOPS 2010. That panel is **not** in this repository yet.",
        "WDI ICT service exports are a country-year total. They cannot identify",
        "a kappa x beta x Post triple difference.",
        "",
        "Sectors that the paper will treat as high-beta once BaTIS is in:",
        "computer services (EBOPS SI3 / SI21), other business services",
        "(professional, BPO), telecommunications, and personal/cultural",
        "services that include translation. Low-beta placebos: transport,",
        "travel, construction, insurance, financial services.",
        "",
        "Do not quote a regression coefficient until `data/raw/batis.csv`",
        "exists and `data_pipeline/06_estimate.py` has been run.",
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "COVERAGE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print((OUT / "COVERAGE.md").read_text(encoding="utf-8"))


def main():
    oecd_note = try_oecd()
    print(oecd_note)
    wdi_note, coverage = pull_wdi()
    print(wdi_note)
    write_coverage(oecd_note, wdi_note, coverage)


if __name__ == "__main__":
    main()
