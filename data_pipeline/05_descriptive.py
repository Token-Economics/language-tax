#!/usr/bin/env python3
"""Descriptive ICT export levels. Not a test of equation (7)."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "tables" / "table_ict.tex"

ISO3_TO_ISO2 = {
    "IRL": "IE",
    "IND": "IN",
    "CHN": "CN",
    "GBR": "GB",
    "DEU": "DE",
    "ISR": "IL",
    "USA": "US",
    "SGP": "SG",
    "POL": "PL",
    "PHL": "PH",
    "UKR": "UA",
    "ROU": "RO",
    "JPN": "JP",
    "BRA": "BR",
    "PAK": "PK",
    "VNM": "VN",
    "EGY": "EG",
    "BGD": "BD",
    "MEX": "MX",
}

ORDER = [
    ("IRL", "Ireland"),
    ("IND", "India"),
    ("USA", "United States"),
    ("CHN", "China"),
    ("GBR", "United Kingdom"),
    ("DEU", "Germany"),
    ("ISR", "Israel"),
    ("SGP", "Singapore"),
    ("POL", "Poland"),
    ("PHL", "Philippines"),
    ("UKR", "Ukraine"),
    ("ROU", "Romania"),
    ("JPN", "Japan"),
    ("BRA", "Brazil"),
    ("PAK", "Pakistan"),
    ("BGD", "Bangladesh"),
    ("EGY", "Egypt"),
    ("MEX", "Mexico"),
]


def main():
    ict = {}
    path = ROOT / "data" / "processed" / "wdi_BX.GSR.CCIS.CD.csv"
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["year"] == "2023" and row["value"]:
                ict[row["iso3"]] = float(row["value"])
    kappa = {}
    with (ROOT / "data" / "processed" / "country_kappa.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            kappa[row["iso2"]] = row
    lines = [
        "\\begin{tabular}{lrcc}",
        "\\toprule",
        "Country & ICT exports 2023, \\$bn & $\\kappa_i$ (cl100k) & Top language \\\\",
        "\\midrule",
    ]
    for iso3, name in ORDER:
        if iso3 not in ict:
            continue
        iso2 = ISO3_TO_ISO2[iso3]
        k = kappa.get(iso2)
        if not k:
            continue
        bn = ict[iso3] / 1e9
        lines.append(
            f"{name} & {bn:.1f} & {float(k['kappa']):.2f} & {k['top_language']} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
