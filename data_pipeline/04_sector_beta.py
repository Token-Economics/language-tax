#!/usr/bin/env python3
"""Token intensity beta_s. Stops if source files are missing."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTE = ROOT / "data" / "processed" / "beta_status.txt"
TEXT = """beta_s is not estimated.

Need one of:
  data/raw/eloundou_occupation_scores.csv
    from Eloundou, Manning, Mishkin, Rock, Science 2024 replication files
    https://doi.org/10.1126/science.adj0998
  data/raw/anthropic_economic_index/
    https://www.anthropic.com/economic-index
  data/raw/onet/Task.txt
    https://www.onetcenter.org/database.html

Then map EBOPS categories to SOC occupations and take the employment-weighted
mean exposure as beta_s. Until those files exist, do not fill a number.
"""


def main():
    NOTE.parent.mkdir(parents=True, exist_ok=True)
    NOTE.write_text(TEXT)
    print(TEXT)
    raise SystemExit(2)


if __name__ == "__main__":
    main()
