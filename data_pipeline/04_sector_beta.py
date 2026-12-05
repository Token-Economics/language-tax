#!/usr/bin/env python3
"""Map Eloundou occupation exposure to EBOPS sectors.

Main spec uses a pre-declared binary high/low classification.
Eloundou human_rating_beta averages by SOC major group are a robustness
weight, not a substitute for the binary.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

# Pre-declared. High-beta: language-heavy digital services.
# Low-beta: transport, travel, finance as placebos.
BINARY = {
    "SI2": 1,  # computer services
    "SI": 1,   # telecom, computer, information
    "SJ": 1,   # other business (BPO, professional)
    "SK": 1,   # personal/cultural (includes translation)
    "SC": 0,   # transport
    "SD": 0,   # travel
    "SG": 0,   # financial services
}

# Closest SOC major group(s) for the Eloundou robustness weight.
SOC_TO_EBOPS = {
    "15": ["SI2", "SI"],          # computer and mathematical
    "13": ["SJ", "SG"],           # business and financial
    "23": ["SJ"],                 # legal
    "27": ["SK", "SI"],           # arts / media / some info
    "43": ["SJ"],                 # office and admin (BPO)
    "53": ["SC"],                 # transportation
    "39": ["SD", "SK"],           # personal care / service
    "35": ["SD"],                 # food (travel complement)
    "41": ["SJ"],                 # sales
}


def main():
    path = RAW / "eloundou_occ_level.csv"
    if not path.exists():
        raise SystemExit(f"missing {path}")
    soc_vals = defaultdict(list)
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = (row.get("O*NET-SOC Code") or "")[:2]
            try:
                b = float(row["human_rating_beta"])
            except (KeyError, TypeError, ValueError):
                continue
            soc_vals[code].append(b)
    soc_mean = {k: sum(v) / len(v) for k, v in soc_vals.items() if v}

    ebops_vals = defaultdict(list)
    for soc, sectors in SOC_TO_EBOPS.items():
        if soc not in soc_mean:
            continue
        for s in sectors:
            ebops_vals[s].append(soc_mean[soc])

    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / "sector_beta.csv"
    with dest.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=["ebops", "high_beta", "eloundou_beta", "n_soc_groups"]
        )
        w.writeheader()
        for ebops, high in BINARY.items():
            vals = ebops_vals.get(ebops, [])
            w.writerow(
                {
                    "ebops": ebops,
                    "high_beta": high,
                    "eloundou_beta": (sum(vals) / len(vals)) if vals else "",
                    "n_soc_groups": len(vals),
                }
            )
    print("wrote", dest)
    for row in dest.read_text(encoding="utf-8").splitlines():
        print(" ", row)


if __name__ == "__main__":
    main()
