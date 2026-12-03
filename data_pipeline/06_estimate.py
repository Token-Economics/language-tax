#!/usr/bin/env python3
"""PPML gravity. Refuses to run without BaTIS."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATIS = ROOT / "data" / "raw" / "batis.csv"


def main():
    if not BATIS.exists():
        print(
            "No data/raw/batis.csv. The triple-difference coefficient is not estimated.\n"
            "Download WTO-OECD BaTIS (EBOPS 2010, 2015 onward) and retry."
        )
        raise SystemExit(2)
    raise SystemExit("estimator not implemented until BaTIS is on disk")


if __name__ == "__main__":
    main()
