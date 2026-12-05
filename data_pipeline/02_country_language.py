#!/usr/bin/env python3
"""Map CLDR territory language shares to country kappa.

Country kappa is a population-share weighted average of language kappas.
Languages without a FLORES kappa are skipped and the remaining shares
are renormalized. English is 1. The script does not invent a kappa.
"""

from __future__ import annotations

import csv
import json
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
CLDR_URL = (
    "https://raw.githubusercontent.com/unicode-org/cldr-json/main/"
    "cldr-json/cldr-core/supplemental/territoryInfo.json"
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from languages import LANGS  # noqa: E402

# FLORES iso -> our kappa row. Some CLDR codes need aliases.
ISO_ALIAS = {
    "zh": "zh",
    "zh_Hans": "zh",
    "ar": "ar",
    "fa": "fa",
    "ms": "ms",
    "fil": "tl",
    "tl": "tl",
    "nb": "nb",
    "nn": "nb",
    "no": "nb",
    "sq": "sq",
    "sr": "sr",
}


def iso_from_cldr(code: str) -> str:
    if code in ISO_ALIAS:
        return ISO_ALIAS[code]
    if "_" in code:
        return code.split("_")[0]
    return code


def load_kappa():
    path = OUT / "kappa_by_language.csv"
    if not path.exists():
        raise FileNotFoundError("run 01_flores_kappa.py first")
    by_iso = {}
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            by_iso[row["iso"]] = row
    return by_iso


def download_cldr() -> dict:
    dest = RAW / "territoryInfo.json"
    RAW.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        print(f"Downloading {CLDR_URL}", flush=True)
        urllib.request.urlretrieve(CLDR_URL, dest)
    return json.loads(dest.read_text(encoding="utf-8"))


def country_rows(cldr: dict, kappa_by_iso: dict, primary: str):
    territories = cldr["supplemental"]["territoryInfo"]
    iso_set = set(kappa_by_iso)
    out = []
    for cc, info in sorted(territories.items()):
        if len(cc) != 2:
            continue
        langs = info.get("languagePopulation") or {}
        weights = []
        for lang, meta in langs.items():
            share = float(meta.get("_populationPercent", 0))
            iso = iso_from_cldr(lang)
            if iso not in iso_set or share <= 0:
                continue
            weights.append((iso, share, kappa_by_iso[iso]))
        if not weights:
            continue
        total = sum(w for _, w, _ in weights)
        kappa = sum(w * float(row[primary]) for _, w, row in weights) / total
        official = [
            iso
            for iso, _, row in weights
            if True
        ]
        # Keep the heaviest language as the label.
        top = max(weights, key=lambda x: x[1])
        out.append(
            {
                "iso2": cc,
                "gdp": info.get("_gdp", ""),
                "literacyPercent": info.get("_literacyPercent", ""),
                "population": info.get("_population", ""),
                "n_mapped_langs": len(weights),
                "share_covered": round(total, 2),
                "top_language": top[2]["language"],
                "top_iso": top[0],
                "kappa": round(kappa, 4),
            }
        )
    return out


def pick_primary(kappa_by_iso: dict) -> str:
    sample = next(iter(kappa_by_iso.values()))
    for key in sample:
        if key.startswith("kappa_"):
            if "cl100k" in key:
                return key
    for key in sample:
        if key.startswith("kappa_"):
            return key
    raise KeyError("no kappa column")


def main():
    kappa_by_iso = load_kappa()
    primary = pick_primary(kappa_by_iso)
    cldr = download_cldr()
    rows = country_rows(cldr, kappa_by_iso, primary)
    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys()) if rows else []
    path = OUT / "country_kappa.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path} ({len(rows)} countries) using {primary}")
    ranked = sorted(rows, key=lambda r: -float(r["kappa"]))
    print("highest country kappa:")
    for row in ranked[:12]:
        print(f"  {row['iso2']}  {row['kappa']:.3f}  {row['top_language']}")
    print("lowest country kappa:")
    for row in ranked[-8:]:
        print(f"  {row['iso2']}  {row['kappa']:.3f}  {row['top_language']}")
    exporters = [
        ("IN", "India"),
        ("PH", "Philippines"),
        ("BD", "Bangladesh"),
        ("PK", "Pakistan"),
        ("LK", "Sri Lanka"),
        ("VN", "Vietnam"),
        ("CN", "China"),
        ("PL", "Poland"),
        ("UA", "Ukraine"),
        ("IE", "Ireland"),
        ("IL", "Israel"),
        ("EG", "Egypt"),
        ("MA", "Morocco"),
        ("BR", "Brazil"),
        ("MX", "Mexico"),
        ("JP", "Japan"),
        ("DE", "Germany"),
        ("US", "United States"),
        ("GB", "United Kingdom"),
        ("SG", "Singapore"),
    ]
    by = {r["iso2"]: r for r in rows}
    tex = ROOT / "paper" / "tables" / "table_exporters.tex"
    tex.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "\\begin{tabular}{lccc}",
        "\\toprule",
        "Country & Top mapped language & CLDR share covered & $\\kappa_i$ \\\\",
        "\\midrule",
    ]
    for iso2, name in exporters:
        r = by.get(iso2)
        if not r:
            continue
        lines.append(
            f"{name} & {r['top_language']} & {float(r['share_covered']):.0f}\\% & {float(r['kappa']):.2f} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    tex.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", tex)


if __name__ == "__main__":
    main()
