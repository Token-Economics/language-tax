#!/usr/bin/env python3
"""Download WTO-OECD BaTIS (exporter-to-world) and WDI coverage.

Gravity still needs the full bilateral panel. This script pulls a
manageable OECD SDMX slice: balanced exports to the world by EBOPS
category, 2015 onward. It never invents a flow.
"""

from __future__ import annotations

import csv
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

BATIS_URL = (
    "https://sdmx.oecd.org/public/rest/data/"
    "OECD.SDD.TPS,DSD_BATIS@DF_BATIS/"
    ".W.X.S.SI+SI2+SJ+SC+SD+SG+SK.A.USD_EXC.B"
    "?startPeriod=2015&endPeriod=2025&format=csvfile"
)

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

SERVICE_LABELS = {
    "SI": "Telecom, computer, and information",
    "SI2": "Computer services",
    "SJ": "Other business services",
    "SC": "Transport",
    "SD": "Travel",
    "SG": "Financial services",
    "SK": "Personal, cultural, and recreational",
}


def get(url: str, timeout: int = 180):
    req = urllib.request.Request(url, headers={"User-Agent": "language-tax/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()


def pull_batis() -> str:
    RAW.mkdir(parents=True, exist_ok=True)
    dest = RAW / "batis_exporter_world.csv"
    try:
        status, body = get(BATIS_URL, timeout=180)
    except urllib.error.HTTPError as exc:
        return f"BaTIS SDMX HTTP {exc.code}: {BATIS_URL}"
    except Exception as exc:
        return f"BaTIS SDMX {type(exc).__name__}: {exc}"
    dest.write_bytes(body)
    text = body.decode("utf-8", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2 or "OBS_VALUE" not in lines[0]:
        return f"BaTIS SDMX HTTP {status}, unexpected payload ({len(body)} bytes)"
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    years = set()
    exporters = set()
    services = set()
    out_path = OUT / "batis_exporter_world.csv"
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["iso3", "year", "ebops", "value_mn_usd", "obs_status"],
        )
        w.writeheader()
        reader = csv.DictReader(lines)
        for row in reader:
            iso = (row.get("REF_AREA") or "").strip()
            if len(iso) != 3:
                continue
            try:
                year = int(row["TIME_PERIOD"])
                val = float(row["OBS_VALUE"])
            except (KeyError, TypeError, ValueError):
                continue
            ebops = row.get("SERVICE") or ""
            w.writerow(
                {
                    "iso3": iso,
                    "year": year,
                    "ebops": ebops,
                    "value_mn_usd": val,
                    "obs_status": row.get("OBS_STATUS") or "",
                }
            )
            n += 1
            years.add(year)
            exporters.add(iso)
            services.add(ebops)
    if n == 0:
        return (
            f"BaTIS SDMX HTTP {status}, {len(body)} bytes, no country rows. "
            "Kept data/raw/batis_exporter_world.csv."
        )
    y0, y1 = min(years), max(years)
    labels = ", ".join(f"{c}={SERVICE_LABELS.get(c, c)}" for c in sorted(services))
    return (
        f"BaTIS exporter-to-world (balanced, USD_EXC, ADJUSTMENT=B): "
        f"{n} observations, {len(exporters)} exporters, "
        f"{y0}-{y1}, EBOPS {labels}. "
        f"UNIT_MULT=6 (values in million USD). "
        f"This is not the bilateral gravity sample."
    )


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


def write_coverage(batis_note: str, wdi_note: str, coverage: dict):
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
        "# Coverage (written by the pipeline, 3 December 2026)",
        "",
        "## Language tax",
        f"- Languages with kappa: {kappa_langs}",
        f"- Countries with a CLDR-weighted kappa: {n_countries}",
        "",
        "## Services trade",
        "",
        "### OECD-WTO BaTIS",
        batis_note,
        "",
        "### World Bank WDI (country-year totals)",
        wdi_note,
        "",
        "## Gravity sample status",
        "",
        "BaTIS exporter-to-world by EBOPS is in data/processed/batis_exporter_world.csv.",
        "Bilateral cube is in data/processed/batis_bilateral.csv after 03b_batis_bilateral.py.",
        "Coefficients live in generated/estimate_macros.tex after 06_estimate.py.",
        "Do not invent a coefficient if that file is missing.",
        "",
        "High-beta binary: computer services SI2, other business SJ,",
        "telecom/computer/info SI, personal/cultural SK.",
        "Low-beta placebos: transport SC, travel SD, financial SG.",
        "Eloundou occupation weights: data/processed/sector_beta.csv.",
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "COVERAGE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print((OUT / "COVERAGE.md").read_text(encoding="utf-8"))


def main():
    batis_note = pull_batis()
    print(batis_note)
    wdi_note, coverage = pull_wdi()
    print(wdi_note)
    write_coverage(batis_note, wdi_note, coverage)


if __name__ == "__main__":
    main()
