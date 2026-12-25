#!/usr/bin/env python3
"""Price the language tax and scale it by GDP per capita.

Uses measured kappa, a posted $3 per million input tokens, and World Bank
NY.GDP.PCAP.CD. Does not invent a missing GDP or a missing kappa.
"""

from __future__ import annotations

import csv
import json
import math
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
GEN = ROOT / "generated"
TABLES = ROOT / "paper" / "tables"

PRICE = 3.0  # USD per million input tokens
PACKET = 1_000_000  # English-meaning tokens
WB_COUNTRY = "https://api.worldbank.org/v2/country?format=json&per_page=400"
WB_GDP = (
    "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.CD"
    "?format=json&date=2023:2025&per_page=2000"
)

# Same aliases as 02_country_language.py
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

COUNTRY_ROWS = [
    ("US", "United States"),
    ("IE", "Ireland"),
    ("DE", "Germany"),
    ("JP", "Japan"),
    ("BR", "Brazil"),
    ("CN", "China"),
    ("PH", "Philippines"),
    ("VN", "Vietnam"),
    ("IN", "India"),
    ("BD", "Bangladesh"),
    ("PK", "Pakistan"),
    ("LK", "Sri Lanka"),
    ("KH", "Cambodia"),
    ("MM", "Myanmar"),
]


def iso_from_cldr(code: str) -> str:
    if code in ISO_ALIAS:
        return ISO_ALIAS[code]
    if "_" in code:
        return code.split("_")[0]
    return code


def fetch_json(url: str):
    with urllib.request.urlopen(url, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_or_download_gdp() -> tuple[dict, dict]:
    gdp_path = PROC / "wdi_NY.GDP.PCAP.CD.csv"
    map_path = PROC / "wb_iso2_iso3.csv"
    RAW.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)

    if not gdp_path.exists() or not map_path.exists():
        countries = fetch_json(WB_COUNTRY)
        gdp = fetch_json(WB_GDP)
        (RAW / "wb_countries.json").write_text(json.dumps(countries), encoding="utf-8")
        (RAW / "wb_gdp_pcap_cd.json").write_text(json.dumps(gdp), encoding="utf-8")

        with map_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["iso2", "iso3", "name"])
            w.writeheader()
            for row in countries[1]:
                if row.get("region", {}).get("id") == "NA":
                    continue
                w.writerow(
                    {
                        "iso2": row["iso2Code"],
                        "iso3": row["id"],
                        "name": row["name"],
                    }
                )

        latest = {}
        for row in gdp[1] or []:
            iso3 = row.get("countryiso3code") or ""
            if not iso3 or row.get("value") is None:
                continue
            year = int(row["date"])
            if iso3 not in latest or year > latest[iso3][0]:
                latest[iso3] = (year, float(row["value"]), row["country"]["value"])
        with gdp_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["iso3", "country", "year", "value"])
            w.writeheader()
            for iso3, (year, value, name) in sorted(latest.items()):
                w.writerow(
                    {"iso3": iso3, "country": name, "year": year, "value": f"{value:.6f}"}
                )

    iso2_to_iso3 = {}
    with map_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            iso2_to_iso3[row["iso2"]] = row["iso3"]

    gdp = {}
    with gdp_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            gdp[row["iso3"]] = (int(row["year"]), float(row["value"]), row["country"])
    return iso2_to_iso3, gdp


def load_kappa():
    path = PROC / "kappa_by_language.csv"
    if not path.exists():
        raise FileNotFoundError("run 01_flores_kappa.py first")
    by_iso = {}
    by_name = {}
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            by_iso[row["iso"]] = row
            by_name[row["language"]] = row
    return by_iso, by_name


def country_kappa_o200k(kappa_by_iso: dict) -> dict:
    cldr_path = RAW / "territoryInfo.json"
    if not cldr_path.exists():
        raise FileNotFoundError("run 02_country_language.py first")
    cldr = json.loads(cldr_path.read_text(encoding="utf-8"))
    territories = cldr["supplemental"]["territoryInfo"]
    iso_set = set(kappa_by_iso)
    out = {}
    for cc, info in territories.items():
        if len(cc) != 2:
            continue
        weights = []
        for lang, meta in (info.get("languagePopulation") or {}).items():
            share = float(meta.get("_populationPercent", 0))
            iso = iso_from_cldr(lang)
            if iso not in iso_set or share <= 0:
                continue
            weights.append((share, float(kappa_by_iso[iso]["kappa_o200k_base"])))
        if not weights:
            continue
        total = sum(w for w, _ in weights)
        out[cc] = sum(w * k for w, k in weights) / total
    return out


def minutes_of_gdp(bill: float, gdp: float) -> float:
    return bill / (gdp / (365.0 * 24.0 * 60.0))


def fmt_int(n: float) -> str:
    return f"{n:,.0f}"


def fmt_min(n: float) -> str:
    if n < 100:
        return f"{n:.0f}"
    return f"{n:,.0f}"


def write_bill_table(by_name: dict) -> None:
    order = [
        "English",
        "German",
        "Spanish",
        "Arabic (Standard)",
        "Hindi",
        "Bengali",
        "Telugu",
        "Kannada",
        "Burmese",
    ]
    lines = [
        r"{\setlength{\tabcolsep}{8pt}%",
        r"\begin{tabular}{@{}lrrrr@{}}",
        r"\toprule",
        r"Language & cl100k $\kappa$ & \$ / MTok & o200k $\kappa$ & o200k \$ \\",
        r"\midrule",
    ]
    for name in order:
        row = by_name[name]
        k = float(row["kappa_cl100k_base"])
        ko = float(row["kappa_o200k_base"])
        label = "Arabic" if name.startswith("Arabic") else name
        lines.append(
            f"{label} & {k:.2f} & {PRICE * k:.2f} & {ko:.2f} & {PRICE * ko:.2f} \\\\"
        )
    lines += [r"\bottomrule", r"\end{tabular}}"]
    (TABLES / "table_bill.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_country_table(rows: list[dict]) -> None:
    lines = [
        r"{\setlength{\tabcolsep}{5pt}%",
        r"\begin{tabular}{@{}llrrrr@{}}",
        r"\toprule",
        r"Country & Census $\kappa_i$ & GDP/capita & \$ packet & Minutes & o200k min. \\",
        r"\midrule",
    ]
    for row in rows:
        lines.append(
            f"{row['name']} & {row['kappa']:.2f} & {fmt_int(row['gdp'])} & "
            f"{row['bill']:.2f} & {fmt_min(row['minutes'])} & {fmt_min(row['minutes_o'])} \\\\"
        )
    lines += [r"\bottomrule", r"\end{tabular}}"]
    (TABLES / "table_incidence.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def pearson(xs, ys) -> float:
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return num / den


def main() -> int:
    by_iso, by_name = load_kappa()
    iso2_to_iso3, gdp = load_or_download_gdp()
    kappa_o = country_kappa_o200k(by_iso)

    country_path = PROC / "country_kappa.csv"
    if not country_path.exists():
        raise FileNotFoundError("run 02_country_language.py first")
    countries = list(csv.DictReader(country_path.open(encoding="utf-8")))

    merged = []
    for row in countries:
        iso2 = row["iso2"]
        iso3 = iso2_to_iso3.get(iso2)
        if not iso3 or iso3 not in gdp:
            continue
        year, g, _ = gdp[iso3]
        kappa = float(row["kappa"])
        kappa_o200k = kappa_o.get(iso2)
        if kappa_o200k is None:
            continue
        bill = PRICE * kappa
        bill_o = PRICE * kappa_o200k
        merged.append(
            {
                "iso2": iso2,
                "iso3": iso3,
                "name": row.get("top_language", ""),
                "kappa": kappa,
                "kappa_o": kappa_o200k,
                "gdp": g,
                "year": year,
                "bill": bill,
                "bill_o": bill_o,
                "minutes": minutes_of_gdp(bill, g),
                "minutes_o": minutes_of_gdp(bill_o, g),
                "share_covered": float(row["share_covered"]),
                "top_language": row["top_language"],
            }
        )

    by_iso2 = {r["iso2"]: r for r in merged}
    table_rows = []
    for iso2, name in COUNTRY_ROWS:
        if iso2 not in by_iso2:
            print(f"missing incidence row for {iso2}", file=sys.stderr)
            return 1
        item = dict(by_iso2[iso2])
        item["name"] = name
        table_rows.append(item)

    write_bill_table(by_name)
    write_country_table(table_rows)

    covered = [r for r in merged if r["share_covered"] >= 50]
    corr = pearson([r["kappa"] for r in covered], [math.log(r["gdp"]) for r in covered])

    us = by_iso2["US"]
    inn = by_iso2["IN"]
    mm = by_iso2["MM"]
    india_gdp = inn["gdp"]
    hindi = float(by_name["Hindi"]["kappa_cl100k_base"])
    kannada = float(by_name["Kannada"]["kappa_cl100k_base"])
    hindi_o = float(by_name["Hindi"]["kappa_o200k_base"])

    macros = {
        "PriceIn": f"{PRICE:.0f}",
        "NIncidenceCtry": str(len(merged)),
        "NIncidenceCover": str(len(covered)),
        "GdpYear": str(max(r["year"] for r in merged)),
        "GdpIndia": fmt_int(india_gdp),
        "GdpUS": fmt_int(us["gdp"]),
        "GdpMyanmar": fmt_int(mm["gdp"]),
        "BillHindi": f"{PRICE * hindi:.2f}",
        "BillKannada": f"{PRICE * kannada:.2f}",
        "BillBurmese": f"{PRICE * float(by_name['Burmese']['kappa_cl100k_base']):.2f}",
        "BillHindiO": f"{PRICE * hindi_o:.2f}",
        "BillBurmeseO": f"{PRICE * float(by_name['Burmese']['kappa_o200k_base']):.2f}",
        "MinUS": fmt_min(us["minutes"]),
        "MinIndia": fmt_min(inn["minutes"]),
        "MinMyanmar": fmt_min(mm["minutes"]),
        "MinIndiaEnglish": fmt_min(minutes_of_gdp(PRICE, india_gdp)),
        "MinIndiaHindi": fmt_min(minutes_of_gdp(PRICE * hindi, india_gdp)),
        "MinIndiaKannada": fmt_min(minutes_of_gdp(PRICE * kannada, india_gdp)),
        "MinUSEnglish": fmt_min(minutes_of_gdp(PRICE, us["gdp"])),
        "MinIndiaHindiO": fmt_min(minutes_of_gdp(PRICE * hindi_o, india_gdp)),
        "HoursIndia": f"{inn['minutes'] / 60:.0f}",
        "DaysMyanmar": f"{mm['minutes'] / (60 * 24):.1f}",
        "CorrKappaGdp": f"{corr:.2f}",
        "KappaIndiaO": f"{inn['kappa_o']:.2f}",
        "KappaMyanmarO": f"{mm['kappa_o']:.2f}",
        "KappaKannada": f"{float(by_name['Kannada']['kappa_cl100k_base']):.2f}",
        "KappaMalayalam": f"{float(by_name['Malayalam']['kappa_cl100k_base']):.2f}",
        "KappaKhmer": f"{float(by_name['Khmer']['kappa_cl100k_base']):.2f}",
        "KappaAmharic": f"{float(by_name['Amharic']['kappa_cl100k_base']):.2f}",
        "KappaKannadaO": f"{float(by_name['Kannada']['kappa_o200k_base']):.2f}",
        "KappaTeluguO": f"{float(by_name['Telugu']['kappa_o200k_base']):.2f}",
        "KappaKhmerO": f"{float(by_name['Khmer']['kappa_o200k_base']):.2f}",
        "KappaAmharicO": f"{float(by_name['Amharic']['kappa_o200k_base']):.2f}",
        "KappaLlamaHindi": f"{float(by_name['Hindi']['kappa_llama3']):.2f}",
        "KappaIndia": f"{inn['kappa']:.2f}",
        "KappaPhilippines": f"{by_iso2['PH']['kappa']:.2f}",
        "KappaIreland": f"{by_iso2['IE']['kappa']:.2f}",
        "GdpIreland": fmt_int(by_iso2['IE']['gdp']),
        "GdpNigeria": fmt_int(by_iso2['NG']['gdp']),
        "MinNigeria": fmt_min(by_iso2['NG']['minutes']),
        "MinIreland": fmt_min(by_iso2['IE']['minutes']),
        "SentEn": "30",
        "SentHi": "132",
        "SentKn": "287",
        "SentDe": "57",
        "SentEnO": "30",
        "SentHiO": "42",
        "SentKnO": "72",
        "SentDeO": "47",
    }

    GEN.mkdir(parents=True, exist_ok=True)
    lines = [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()]
    (GEN / "incidence_macros.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    out_csv = PROC / "incidence_country.csv"
    fields = [
        "iso2",
        "iso3",
        "top_language",
        "kappa",
        "kappa_o",
        "gdp",
        "year",
        "bill",
        "bill_o",
        "minutes",
        "minutes_o",
        "share_covered",
    ]
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in sorted(merged, key=lambda r: r["iso2"]):
            w.writerow({k: row[k] for k in fields})

    print(f"wrote {out_csv} ({len(merged)} countries)")
    print(f"corr kappa vs ln gdp, cover>=50: {corr:.3f} n={len(covered)}")
    print(
        f"US {us['minutes']:.1f} min; India {inn['minutes']:.1f} min; "
        f"Myanmar {mm['minutes']:.1f} min"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
