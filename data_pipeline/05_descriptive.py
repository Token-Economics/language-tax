#!/usr/bin/env python3
"""Descriptive tables: ICT map, iceberg calibration, kappa_ij, BaTIS SI2.

None of these is a test of equation (7). Unit cost is kappa^beta-1.
The inverse trade-weight term uses theta=4 and illustrative beta.
"""

from __future__ import annotations

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "tables"
GEN = ROOT / "generated"
PROC = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
sys.path.insert(0, str(Path(__file__).resolve().parent))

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
    "NLD": "NL",
    "FRA": "FR",
    "CAN": "CA",
    "SWE": "SE",
    "ESP": "ES",
    "ITA": "IT",
}

ISO3_NAME = {
    "IRL": "Ireland",
    "IND": "India",
    "USA": "United States",
    "CHN": "China",
    "GBR": "United Kingdom",
    "DEU": "Germany",
    "ISR": "Israel",
    "SGP": "Singapore",
    "POL": "Poland",
    "PHL": "Philippines",
    "UKR": "Ukraine",
    "ROU": "Romania",
    "JPN": "Japan",
    "BRA": "Brazil",
    "PAK": "Pakistan",
    "BGD": "Bangladesh",
    "EGY": "Egypt",
    "MEX": "Mexico",
    "NLD": "Netherlands",
    "FRA": "France",
    "CAN": "Canada",
    "SWE": "Sweden",
    "ESP": "Spain",
    "ITA": "Italy",
    "AUS": "Australia",
    "CHE": "Switzerland",
}

THETA = 4.0
BETA_LOW = 0.05
BETA_HIGH = 0.30

KAPPA_IJ_PAIRS = [
    ("IND", "India", "USA", "United States", "en"),
    ("IND", "India", "ARE", "United Arab Emirates", "ar"),
    ("IND", "India", "DEU", "Germany", "de"),
    ("IND", "India", "JPN", "Japan", "ja"),
    ("PHL", "Philippines", "USA", "United States", "en"),
    ("BGD", "Bangladesh", "GBR", "United Kingdom", "en"),
    ("BGD", "Bangladesh", "SAU", "Saudi Arabia", "ar"),
    ("IRL", "Ireland", "USA", "United States", "en"),
]


def load_kappa_langs():
    rows = []
    with (PROC / "kappa_by_language.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)
    return rows


def load_country_kappa():
    by = {}
    with (PROC / "country_kappa.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            by[row["iso2"]] = row
    return by


def unit_cost(kappa: float, beta: float) -> float:
    """Increase in Cobb-Douglas unit cost: kappa^beta - 1."""
    return kappa**beta - 1.0


def trade_weight(kappa: float, beta: float, theta: float = THETA) -> float:
    """Increase in the inverse EK trade-weight multiplier: exp(theta beta ln kappa) - 1."""
    return math.exp(theta * beta * math.log(kappa)) - 1.0


def iceberg(kappa: float, beta: float, theta: float = THETA) -> float:
    """Backward-compatible alias for the trade-weight term, not unit cost."""
    return trade_weight(kappa, beta, theta)


def write_ict(country_kappa):
    ict = {}
    names = {}
    path = PROC / "wdi_BX.GSR.CCIS.CD.csv"
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["year"] == "2023" and row["value"]:
                ict[row["iso3"]] = float(row["value"])
                names[row["iso3"]] = row["country"]
    ranked = sorted(ict.items(), key=lambda kv: -kv[1])
    lines = [
        "\\begin{tabular}{lrcc}",
        "\\toprule",
        "Country & ICT 2023 (bn USD) & $\\kappa_i$ & Top language \\\\",
        "\\midrule",
    ]
    n = 0
    for iso3, val in ranked:
        iso2 = ISO3_TO_ISO2.get(iso3)
        k = country_kappa.get(iso2) if iso2 else None
        if not k:
            continue
        name = ISO3_NAME.get(iso3, names.get(iso3, iso3))
        lines.append(
            f"{name} & {val/1e9:.1f} & {float(k['kappa']):.2f} & {k['top_language']} \\\\"
        )
        n += 1
        if n >= 18:
            break
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = OUT / "table_ict.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


def write_iceberg(lang_rows):
    want = [
        "English",
        "German",
        "Spanish",
        "Chinese (Simplified)",
        "Tagalog",
        "Arabic (Standard)",
        "Hindi",
        "Telugu",
        "Kannada",
        "Burmese",
    ]
    by = {r["language"]: r for r in lang_rows}
    lines = [
        "\\begin{tabular}{lcccccc}",
        "\\toprule",
        r"Language & $\kappa$ & $\Delta\ln\kappa$ "
        r"& Unit 5\% & Unit 30\% & Twt 5\% & Twt 30\% \\",
        "\\midrule",
    ]
    for name in want:
        r = by.get(name)
        if not r:
            continue
        k = float(r["kappa_cl100k_base"])
        k2 = float(r.get("kappa_o200k_base", k))
        dln = math.log(k2) - math.log(k)
        u_lo = 100 * unit_cost(k, BETA_LOW)
        u_hi = 100 * unit_cost(k, BETA_HIGH)
        t_lo = 100 * trade_weight(k, BETA_LOW)
        t_hi = 100 * trade_weight(k, BETA_HIGH)
        lines.append(
            f"{name} & {k:.2f} & {dln:+.2f} & "
            f"{u_lo:.0f}\\% & {u_hi:.0f}\\% & {t_lo:.0f}\\% & {t_hi:.0f}\\% \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = OUT / "table_iceberg.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


SCRIPT_GROUP = {
    "Latin": {"Latin"},
    "Indic": {
        "Devanagari",
        "Bengali",
        "Gujarati",
        "Gurmukhi",
        "Tamil",
        "Telugu",
        "Kannada",
        "Malayalam",
    },
    "SE Asian": {"Myanmar", "Khmer", "Thai"},
    "CJK": {"Han", "Japanese", "Hangul"},
    "Arabic script": {"Arabic"},
    "Cyrillic": {"Cyrillic"},
    "Other": {"Greek", "Hebrew", "Ethiopic"},
}


def write_script(lang_rows):
    groups = defaultdict(list)
    for r in lang_rows:
        script = r["script"]
        bucket = "Other"
        for name, members in SCRIPT_GROUP.items():
            if script in members:
                bucket = name
                break
        groups[bucket].append(float(r["kappa_cl100k_base"]))
    order = [
        "SE Asian",
        "Indic",
        "Other",
        "Arabic script",
        "Cyrillic",
        "CJK",
        "Latin",
    ]
    lines = [
        "\\begin{tabular}{lcc}",
        "\\toprule",
        r"Script group & Languages & Mean $\kappa$ (cl100k) \\",
        "\\midrule",
    ]
    for name in order:
        vals = groups.get(name)
        if not vals:
            continue
        lines.append(f"{name} & {len(vals)} & {sum(vals)/len(vals):.2f} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = OUT / "table_script.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


def write_kappaij(lang_rows, country_kappa):
    by_iso = {r["iso"]: r for r in lang_rows}
    iso3_iso2 = {
        "IND": "IN",
        "PHL": "PH",
        "BGD": "BD",
        "IRL": "IE",
        "USA": "US",
        "ARE": "AE",
        "DEU": "DE",
        "JPN": "JP",
        "GBR": "GB",
        "SAU": "SA",
    }
    lines = [
        "\\begin{tabular}{llccc}",
        "\\toprule",
        r"Exporter & Importer & $\kappa_i$ & Dest.\ lang. & $\kappa_{ij}$ \\",
        "\\midrule",
    ]
    for exp3, expn, imp3, impn, iso in KAPPA_IJ_PAIRS:
        ki = country_kappa.get(iso3_iso2[exp3])
        dest = by_iso.get(iso)
        if not ki or not dest:
            continue
        k_ij = float(dest["kappa_cl100k_base"])
        lines.append(
            f"{expn} & {impn} & {float(ki['kappa']):.2f} & {dest['language']} & {k_ij:.2f} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = OUT / "table_kappaij.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


def write_batis_si2(country_kappa):
    path = PROC / "batis_exporter_world.csv"
    if not path.exists():
        print("no BaTIS file, skip SI2 table")
        return None
    si2 = {}
    years = set()
    n_obs = 0
    exporters = set()
    services = set()
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            n_obs += 1
            exporters.add(row["iso3"])
            services.add(row["ebops"])
            years.add(int(row["year"]))
            if row["ebops"] == "SI2" and row["year"] == "2023":
                si2[row["iso3"]] = float(row["value_mn_usd"])
    ranked = sorted(si2.items(), key=lambda kv: -kv[1])
    lines = [
        "\\begin{tabular}{lrc}",
        "\\toprule",
        r"Exporter & Computer services 2023 (bn USD) & $\kappa_i$ \\",
        "\\midrule",
    ]
    n = 0
    for iso3, mn in ranked:
        iso2 = ISO3_TO_ISO2.get(iso3)
        k = country_kappa.get(iso2) if iso2 else None
        if not k:
            continue
        name = ISO3_NAME.get(iso3, iso3)
        lines.append(f"{name} & {mn/1000:.1f} & {float(k['kappa']):.2f} \\\\")
        n += 1
        if n >= 12:
            break
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = OUT / "table_si2.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)
    return {
        "n_obs": n_obs,
        "n_exporters": len(exporters),
        "n_services": len(services),
        "year_min": min(years) if years else None,
        "year_max": max(years) if years else None,
        "n_si2_2023": len(si2),
        "si2_world": si2.get("WLD") or si2.get("W"),
    }


def write_batis_figure(si2_by_year=None):
    path = PROC / "batis_exporter_world.csv"
    if not path.exists():
        return
    import matplotlib.pyplot as plt

    series = defaultdict(lambda: defaultdict(float))
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["ebops"] != "SI2":
                continue
            iso = row["iso3"]
            if iso not in {"IRL", "IND", "USA", "CHN", "DEU", "PHL", "BGD"}:
                continue
            series[iso][int(row["year"])] += float(row["value_mn_usd"]) / 1000.0
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    labels = {
        "IRL": "Ireland",
        "IND": "India",
        "USA": "United States",
        "CHN": "China",
        "DEU": "Germany",
        "PHL": "Philippines",
        "BGD": "Bangladesh",
    }
    colors = {
        "IRL": "#1f4e79",
        "IND": "#c47b2b",
        "USA": "#4a4a4a",
        "CHN": "#7a1f1f",
        "DEU": "#2a6f4e",
        "PHL": "#6b4c9a",
        "BGD": "#8a8a8a",
    }
    for iso, lab in labels.items():
        yrs = sorted(series[iso])
        if not yrs:
            continue
        ax.plot(
            yrs,
            [series[iso][y] for y in yrs],
            label=lab,
            color=colors[iso],
            linewidth=1.6,
        )
    ax.axvline(2022.9, color="black", linewidth=0.8, linestyle="--")
    ax.set_ylabel("Computer services exports (bn USD)")
    ax.set_xlabel("Year")
    ax.legend(frameon=False, fontsize=7, ncol=2)
    ax.set_xlim(2015, 2025)
    fig.tight_layout()
    dest = ROOT / "paper" / "figures" / "fig_si2.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=200)
    fig.savefig(dest.with_suffix(".pdf"))
    plt.close()
    print("wrote", dest)


def write_macros(lang_rows, country_kappa, batis, workflow=None):
    def k(name, tok="kappa_cl100k_base"):
        for r in lang_rows:
            if r["language"] == name:
                return float(r[tok])
        return None

    bits = []
    # keep existing coverage macros and extend
    cov_path = GEN / "coverage_macros.tex"
    existing = cov_path.read_text(encoding="utf-8") if cov_path.exists() else ""
    # 02_country_language does not write coverage macros; 03 and this script do.
    wdi_serv = PROC / "wdi_TX.VAL.SERV.CD.WT.csv"
    wdi_ict = PROC / "wdi_BX.GSR.CCIS.CD.csv"

    def wdi_stats(path):
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        years = sorted(int(r["year"]) for r in rows)
        ctry = {r["iso3"] for r in rows}
        return len(rows), len(ctry), years[0], years[-1]

    ns, cs, y0, y1 = wdi_stats(wdi_serv)
    ni, ci, _, _ = wdi_stats(wdi_ict)
    bits = [
        f"\\newcommand{{\\NWdiServObs}}{{{ns:,}}}",
        f"\\newcommand{{\\NWdiServCtry}}{{{cs}}}",
        f"\\newcommand{{\\WdiServYears}}{{{y0}--{y1}}}",
        f"\\newcommand{{\\NWdiIctObs}}{{{ni:,}}}",
        f"\\newcommand{{\\NWdiIctCtry}}{{{ci}}}",
        f"\\newcommand{{\\NCountryKappa}}{{{len(country_kappa)}}}",
        f"\\newcommand{{\\KappaIndia}}{{{float(country_kappa['IN']['kappa']):.2f}}}",
        f"\\newcommand{{\\KappaPhilippines}}{{{float(country_kappa['PH']['kappa']):.2f}}}",
        f"\\newcommand{{\\KappaIreland}}{{{float(country_kappa['IE']['kappa']):.2f}}}",
        f"\\newcommand{{\\KappaBangladesh}}{{{float(country_kappa['BD']['kappa']):.2f}}}",
        f"\\newcommand{{\\KappaVietnam}}{{{float(country_kappa['VN']['kappa']):.2f}}}",
        f"\\newcommand{{\\KappaPoland}}{{{float(country_kappa['PL']['kappa']):.2f}}}",
        f"\\newcommand{{\\KappaTeluguO}}{{{k('Telugu','kappa_o200k_base'):.2f}}}",
        f"\\newcommand{{\\IcebergHindiUnitLow}}{{{100*unit_cost(k('Hindi'), BETA_LOW):.0f}}}",
        f"\\newcommand{{\\IcebergHindiUnitHigh}}{{{100*unit_cost(k('Hindi'), BETA_HIGH):.0f}}}",
        f"\\newcommand{{\\IcebergHindiTradeLow}}{{{100*trade_weight(k('Hindi'), BETA_LOW):.0f}}}",
        f"\\newcommand{{\\IcebergHindiTradeHigh}}{{{100*trade_weight(k('Hindi'), BETA_HIGH):.0f}}}",
        f"\\newcommand{{\\IcebergTeluguUnitHigh}}{{{100*unit_cost(k('Telugu'), BETA_HIGH):.0f}}}",
        f"\\newcommand{{\\IcebergTeluguTradeHigh}}{{{100*trade_weight(k('Telugu'), BETA_HIGH):.0f}}}",
        f"\\newcommand{{\\IcebergHindiLow}}{{{100*trade_weight(k('Hindi'), BETA_LOW):.0f}}}",
        f"\\newcommand{{\\IcebergHindiHigh}}{{{100*trade_weight(k('Hindi'), BETA_HIGH):.0f}}}",
        f"\\newcommand{{\\IcebergTeluguHigh}}{{{100*trade_weight(k('Telugu'), BETA_HIGH):.0f}}}",
        f"\\newcommand{{\\DlnHindi}}{{{math.log(k('Hindi','kappa_o200k_base'))-math.log(k('Hindi')):+.2f}}}",
        f"\\newcommand{{\\KappaLlamaHindi}}{{{k('Hindi','kappa_llama3'):.2f}}}",
        f"\\newcommand{{\\KappaLlamaTelugu}}{{{k('Telugu','kappa_llama3'):.2f}}}",
        f"\\newcommand{{\\KappaLlamaKannada}}{{{k('Kannada','kappa_llama3'):.2f}}}",
    ]
    if batis:
        bits.append(f"\\newcommand{{\\NBatisObs}}{{{batis['n_obs']:,}}}")
        bits.append(f"\\newcommand{{\\NBatisExp}}{{{batis['n_exporters']}}}")
        bits.append(
            f"\\newcommand{{\\BatisYears}}{{{batis['year_min']}--{batis['year_max']}}}"
        )
        bits.append(f"\\newcommand{{\\NSiTwo}}{{{batis['n_si2_2023']}}}")
    else:
        bits += [
            "\\newcommand{\\NBatisObs}{[n/a]}",
            "\\newcommand{\\NBatisExp}{[n/a]}",
            "\\newcommand{\\BatisYears}{[n/a]}",
            "\\newcommand{\\NSiTwo}{[n/a]}",
        ]
    if workflow:
        bits += [
            f"\\newcommand{{\\NWorkflow}}{{{workflow['n']}}}",
            f"\\newcommand{{\\WorkflowEnBill}}{{{workflow['en_bill']:.3f}}}",
            f"\\newcommand{{\\WorkflowHiBill}}{{{workflow['hi_bill']:.3f}}}",
            f"\\newcommand{{\\WorkflowHiMult}}{{{workflow['hi_mult']:.2f}}}",
            f"\\newcommand{{\\WorkflowKnBill}}{{{workflow['kn_bill']:.3f}}}",
            f"\\newcommand{{\\WorkflowKnMult}}{{{workflow['kn_mult']:.2f}}}",
            f"\\newcommand{{\\WorkflowInPrice}}{{{workflow['in_price']:.0f}}}",
            f"\\newcommand{{\\WorkflowOutPrice}}{{{workflow['out_price']:.0f}}}",
        ]
    GEN.mkdir(parents=True, exist_ok=True)
    cov_path.write_text("\n".join(bits) + "\n", encoding="utf-8")
    print("wrote", cov_path)


WORKFLOW_LANGS = [
    ("eng_Latn", "English"),
    ("deu_Latn", "German"),
    ("spa_Latn", "Spanish"),
    ("arb_Arab", "Arabic"),
    ("hin_Deva", "Hindi"),
    ("tel_Telu", "Telugu"),
    ("kan_Knda", "Kannada"),
    ("mya_Mymr", "Burmese"),
]
WORKFLOW_N = 50
WORKFLOW_START = 99  # FLORES sentence 100, the example in the text
INPUT_PER_M = 3.0
OUTPUT_PER_M = 15.0


def write_workflow():
    """Matched 50-sentence work unit: input tokens, same-language reply, bill.

    FLORES professional translations hold meaning fixed. We do not run a
    model, so we do not score completion quality. Output tokens assume a
    reply in the same language of equal length to the ticket.
    """
    import tiktoken

    dest_dir = RAW / "flores200_dataset" / "dev"
    start, n = WORKFLOW_START, WORKFLOW_N
    enc1 = tiktoken.get_encoding("cl100k_base")
    enc2 = tiktoken.get_encoding("o200k_base")
    rows = []
    first_en = None
    for code, name in WORKFLOW_LANGS:
        path = dest_dir / f"{code}.dev"
        if not path.exists():
            print("skip workflow, missing", path)
            return None
        lines = [ln.rstrip("\n") for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        packet = lines[start : start + n]
        if len(packet) < n:
            print("skip workflow, short file", code, len(packet))
            return None
        if code == "eng_Latn":
            first_en = packet[0]
        in1 = sum(len(enc1.encode(s)) for s in packet)
        in2 = sum(len(enc2.encode(s)) for s in packet)
        out1, out2 = in1, in2
        bill1 = (in1 * INPUT_PER_M + out1 * OUTPUT_PER_M) / 1e6
        bill2 = (in2 * INPUT_PER_M + out2 * OUTPUT_PER_M) / 1e6
        rows.append(
            {
                "name": name,
                "in1": in1,
                "out1": out1,
                "bill1": bill1,
                "bill2": bill2,
            }
        )
    en = next(r for r in rows if r["name"] == "English")
    lines = [
        "\\begin{tabular}{lrrrrr}",
        "\\toprule",
        r"Language & Input tok. & Output tok. & cl100k \$ & o200k \$ & vs EN \\",
        "\\midrule",
    ]
    for r in rows:
        vs = r["bill1"] / en["bill1"] if en["bill1"] else 0
        lines.append(
            f"{r['name']} & {r['in1']:,} & {r['out1']:,} & "
            f"{r['bill1']:.3f} & {r['bill2']:.3f} & {vs:.2f}$\\times$ \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = OUT / "table_workflow.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)
    if first_en:
        print("workflow first English sentence:", first_en[:80])
    hi = next(r for r in rows if r["name"] == "Hindi")
    kn = next(r for r in rows if r["name"] == "Kannada")
    return {
        "n": n,
        "en_bill": en["bill1"],
        "hi_bill": hi["bill1"],
        "hi_mult": hi["bill1"] / en["bill1"],
        "kn_bill": kn["bill1"],
        "kn_mult": kn["bill1"] / en["bill1"],
        "in_price": INPUT_PER_M,
        "out_price": OUTPUT_PER_M,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    langs = load_kappa_langs()
    countries = load_country_kappa()
    write_ict(countries)
    write_iceberg(langs)
    write_script(langs)
    write_kappaij(langs, countries)
    batis = write_batis_si2(countries)
    write_batis_figure()
    wf = write_workflow()
    write_macros(langs, countries, batis, wf)


if __name__ == "__main__":
    main()
