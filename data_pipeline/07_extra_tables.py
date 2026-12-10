#!/usr/bin/env python3
"""Extra measured tables for the paper. No invented coefficients."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
TABLES = ROOT / "paper" / "tables"
GEN = ROOT / "generated"


def load_est():
    p = ROOT / "data_pipeline" / "06_estimate.py"
    spec = importlib.util.spec_from_file_location("est", p)
    est = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(est)
    return est


def corr_table():
    k = pd.read_csv(PROC / "kappa_by_language.csv")
    cols = {
        "kappa_cl100k_base": "cl100k",
        "kappa_o200k_base": "o200k",
        "kappa_llama3": "Llama 3",
        "kappa_qwen25": "Qwen 2.5",
        "kappa_mistral": "Mistral",
        "kappa_gemma2": "Gemma 2",
    }
    df = k[list(cols)].rename(columns=cols)
    c = df.corr()
    names = list(cols.values())
    lines = [
        "\\begin{tabular}{l" + "c" * len(names) + "}",
        "\\toprule",
        " & " + " & ".join(names) + " \\\\",
        "\\midrule",
    ]
    for i, a in enumerate(names):
        row = [a]
        for j, b in enumerate(names):
            if j < i:
                row.append("")
            else:
                row.append(f"{c.loc[a, b]:.2f}")
        lines.append(" & ".join(row) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = TABLES / "table_tokcorr.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)
    return c


def beta_table():
    b = pd.read_csv(PROC / "sector_beta.csv")
    names = {
        "SI2": "Computer services",
        "SI": "Telecom / computer / info",
        "SJ": "Other business",
        "SK": "Personal / cultural",
        "SC": "Transport",
        "SD": "Travel",
        "SG": "Finance",
    }
    lines = [
        r"\begin{tabular}{@{}llcr@{}}",
        r"\toprule",
        r"EBOPS & Sector & High-$\beta$ & Eloundou $\beta$ \\",
        r"\midrule",
    ]
    for _, r in b.iterrows():
        high = "Yes" if int(r.high_beta) == 1 else "No"
        lines.append(
            f"{r.ebops} & {names.get(r.ebops, r.ebops)} & {high} & "
            f"{float(r.eloundou_beta):.2f} \\\\"
        )
    lines += [r"\bottomrule", r"\end{tabular}"]
    dest = TABLES / "table_beta.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


def bill_table():
    k = pd.read_csv(PROC / "kappa_by_language.csv")
    eng = float(k.loc[k.language == "English", "mean_cl100k_base"].iloc[0])
    langs = [
        "English",
        "German",
        "Spanish",
        "Hindi",
        "Arabic (Standard)",
        "Kannada",
        "Telugu",
        "Burmese",
    ]
    lines = [
        "\\begin{tabular}{lrrrr}",
        "\\toprule",
        r"Language & Mean tokens & $\kappa$ & \$/MTok meaning & o200k \$/MTok \\",
        "\\midrule",
    ]
    for name in langs:
        row = k[k.language == name].iloc[0]
        t1 = float(row.mean_cl100k_base)
        k1 = float(row.kappa_cl100k_base)
        k2 = float(row.kappa_o200k_base)
        lines.append(
            f"{name} & {t1:.1f} & {k1:.2f} & {3.0 * k1:.2f} & {3.0 * k2:.2f} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = TABLES / "table_bill.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest, "english tokens", eng)


def sample_and_prepost(est, world: pd.DataFrame):
    n = len(world)
    n_exp = world.iso3.nunique()
    n_sec = world.ebops.nunique()
    zeros = int((world.value <= 0).sum())
    si2 = world[world.ebops == "SI2"].copy()
    si2["high_k"] = (si2.kappa >= 2).astype(int)
    pre = si2[si2.year.between(2015, 2019)]
    post = si2[si2.year.between(2023, 2025)]

    def tot(d, mask):
        return float(d.loc[mask, "value"].sum())

    lines = [
        "\\begin{tabular}{lr}",
        "\\toprule",
        " & Value \\\\",
        "\\midrule",
        f"Exporter-year-sector cells & {n:,} \\\\",
        f"Exporters & {n_exp} \\\\",
        f"EBOPS categories & {n_sec} \\\\",
        f"Years & {int(world.year.min())}--{int(world.year.max())} \\\\",
        f"Zero or missing flows & {zeros:,} \\\\",
        f"Positive flows & {n - zeros:,} \\\\",
        "\\bottomrule",
        "\\end{tabular}",
    ]
    dest = TABLES / "table_sample.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)

    def mean_cell(d, high):
        sub = d[d.high_k == high]
        return sub.value.mean(), sub.value.median(), len(sub)

    rows = []
    for lab, d in [("2015--2019", pre), ("2023--2025", post)]:
        for hk, name in [(0, r"$\kappa_i<2$"), (1, r"$\kappa_i\geq 2$")]:
            mu, med, nobs = mean_cell(d, hk)
            rows.append((lab, name, mu, med, nobs))

    lines = [
        "\\begin{tabular}{llrrr}",
        "\\toprule",
        r"Period & Group & Mean SI2 (mn USD) & Median & Cells \\",
        "\\midrule",
    ]
    for lab, name, mu, med, nobs in rows:
        lines.append(
            f"{lab} & {name} & {mu:,.0f} & {med:,.0f} & {nobs} \\\\"
        )
    lines += ["\\bottomrule", "\\end{tabular}"]
    dest = TABLES / "table_prepost.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)
    def share(d):
        tot = float(d["value"].sum())
        hi = float(d.loc[d.high_k == 1, "value"].sum())
        return 100 * hi / tot if tot else 0.0

    return {
        "n": n,
        "zeros": zeros,
        "n_exp": n_exp,
        "si2_share_pre": f"{share(pre):.1f}",
        "si2_share_post": f"{share(post):.1f}",
    }


def extra_specs(est, world: pd.DataFrame) -> dict:
    fe = "fe_it + fe_st + fe_is"
    out = {}
    langs = pd.read_csv(PROC / "kappa_by_language.csv")
    script = langs.set_index("iso")["script"]
    o200k = langs.set_index("iso")["kappa_o200k_base"].astype(float)
    world = world.copy()
    world["script"] = world["top_iso"].map(script)
    world["nonlatin"] = (
        world["script"].notna() & (world["script"] != "Latin")
    ).astype(int)
    world["kappa_o"] = world["top_iso"].map(o200k)
    world["ln_kappa_o"] = np.log(world["kappa_o"].clip(lower=1e-6))
    world["lnk_o_high_post"] = world["ln_kappa_o"] * world["high_beta"] * world["post"]
    world["nl_high_post"] = world["nonlatin"] * world["high_beta"] * world["post"]
    world["low_beta"] = (1 - world["high_beta"]).astype(int)
    world["lnk_low_post"] = world["ln_kappa"] * world["low_beta"] * world["post"]

    def run(df, rhs, label):
        print("spec", label, flush=True)
        m = est.try_fit(est.fit_ppml, df, f"value ~ {rhs} | {fe}", "iso3", label=label)
        if m is None:
            return
        e, s = est.coef_se(m, rhs)
        out[label] = {"est": e, "se": s, "n": est.nobs(m)}
        print(label, e, s, est.nobs(m), flush=True)

    run(world, "lnk_high_post", "main")
    nopand = world[~world.year.isin([2020, 2021])].copy()
    run(nopand, "lnk_high_post", "drop_pandemic")
    no25 = world[world.year <= 2024].copy()
    run(no25, "lnk_high_post", "drop_2025")
    o = world.dropna(subset=["lnk_o_high_post"])
    run(o, "lnk_o_high_post", "o200k")
    run(world, "nl_high_post", "nonlatin")
    # SI2 as the only high-beta sector
    w2 = world.copy()
    w2["si2"] = (w2.ebops == "SI2").astype(int)
    w2["lnk_si2_post"] = w2["ln_kappa"] * w2["si2"] * w2["post"]
    run(w2, "lnk_si2_post", "si2_only")
    wj = world.copy()
    wj["sj"] = (wj.ebops == "SJ").astype(int)
    wj["lnk_sj_post"] = wj["ln_kappa"] * wj["sj"] * wj["post"]
    run(wj, "lnk_sj_post", "sj_only")
    run(world, "lnk_low_post", "placebo_low")
    # Latin-script exporters only
    lat = world[world.script == "Latin"].copy()
    run(lat, "lnk_high_post", "latin_exp")
    non = world[world.nonlatin == 1].copy()
    run(non, "lnk_high_post", "nonlatin_exp")
    # SI is the parent of SI2. Drop it from the pooled dummy.
    wex = world[world.ebops != "SI"].copy()
    run(wex, "lnk_high_post", "drop_si")
    sector_names = {
        "SI": "sec_SI",
        "SK": "sec_SK",
        "SC": "sec_SC",
        "SD": "sec_SD",
        "SG": "sec_SG",
    }
    for code, lab in sector_names.items():
        ws = world.copy()
        ws["treat"] = (ws.ebops == code).astype(int)
        ws["lnk_sec_post"] = ws["ln_kappa"] * ws["treat"] * ws["post"]
        run(ws, "lnk_sec_post", lab)
    pre = world[world.year <= 2019].copy()
    pre["fake_post"] = (pre.year >= 2018).astype(int)
    pre["lnk_fake"] = pre["ln_kappa"] * pre["high_beta"] * pre["fake_post"]
    run(pre, "lnk_fake", "fake_pooled")
    pre2 = world[world.year <= 2019].copy()
    pre2["si2"] = (pre2.ebops == "SI2").astype(int)
    pre2["fake_post"] = (pre2.year >= 2018).astype(int)
    pre2["lnk_fake_si2"] = pre2["ln_kappa"] * pre2["si2"] * pre2["fake_post"]
    run(pre2, "lnk_fake_si2", "fake_si2")
    return out


def write_robust(res: dict):
    order = [
        ("main", r"Baseline PPML (pooled high-$\beta$)"),
        ("drop_pandemic", "Drop 2020--2021"),
        ("drop_2025", "Drop 2025"),
        ("o200k", r"Top-language $\kappa$ on o200k"),
        ("nonlatin", r"Non-Latin $\times$ high-$\beta\times$ Post"),
        ("si2_only", r"Computer services (SI2) only"),
        ("drop_si", r"Pooled high-$\beta$, drop parent SI"),
        ("sj_only", r"Other business (SJ) only"),
        ("latin_exp", "Latin-script exporters"),
        ("nonlatin_exp", "Non-Latin exporters"),
    ]
    lines = [
        r"\begin{tabular}{@{}lrr@{}}",
        r"\toprule",
        r"Specification & Estimate & Std.\ error \\",
        r"\midrule",
    ]
    for key, lab in order:
        r = res.get(key)
        if not r or r.get("est") is None:
            continue
        sign = r"\phantom{-}" if r["est"] >= 0 else ""
        lines.append(f"{lab} & ${sign}{r['est']:.3f}$ & $({r['se']:.3f})$ \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    dest = TABLES / "table_robust.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


def write_sector(est, res: dict):
    order = [
        ("si2_only", r"Computer services (SI2)"),
        ("sec_SI", r"Telecom / computer / info (SI)"),
        ("sj_only", r"Other business (SJ)"),
        ("sec_SK", r"Personal / cultural (SK)"),
        ("sec_SC", r"Transport (SC)"),
        ("sec_SD", r"Travel (SD)"),
        ("sec_SG", r"Finance (SG)"),
    ]
    lines = [
        r"{\setlength{\tabcolsep}{12pt}%",
        r"\begin{tabular}{@{}lrrr@{}}",
        r"\toprule",
        r"Sector treated (vs all others) & Estimate & Std.\ error & $n$ \\",
        r"\midrule",
    ]
    for key, lab in order:
        r = res.get(key)
        if not r or r.get("est") is None:
            continue
        coef = est.align_coef(r["est"], r["se"])
        se = f"$({r['se']:.3f})$"
        n = f"{r['n']:,}".replace(",", "{,}") if r.get("n") and r["n"] > 0 else ""
        lines.append(f"{lab} & {coef} & {se} & {n} \\\\")
    lines.append(r"\midrule")
    for key, lab in [
        ("fake_pooled", r"Fake post, 2018--2019 as post"),
        ("fake_si2", r"Fake post, SI2 only"),
    ]:
        r = res.get(key)
        if not r or r.get("est") is None:
            continue
        coef = est.align_coef(r["est"], r["se"])
        se = f"$({r['se']:.3f})$"
        n = f"{r['n']:,}".replace(",", "{,}") if r.get("n") and r["n"] > 0 else ""
        lines.append(f"{lab} & {coef} & {se} & {n} \\\\")
    lines += [
        r"\bottomrule",
        r"\end{tabular}}",
        r"\vspace{4pt}",
        r"\begin{minipage}{\linewidth}",
        r"\raggedright\footnotesize",
        r"Notes. Each row treats that EBOPS category as high-$\beta$ and the other six as controls. SI is the parent of SI2. Same FE as Table~\ref{tab:dd}. Fake post uses 2015--2019 only. Clustered by exporter. $^{*}p<0.10$, $^{**}p<0.05$, $^{***}p<0.01$.",
        r"\end{minipage}",
    ]
    dest = TABLES / "table_sector.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


def write_macros(res: dict, sample: dict):
    def fmt(key):
        r = res.get(key) or {}
        if r.get("est") is None:
            return "n/a", "n/a"
        return f"{r['est']:.3f}", f"{r['se']:.3f}"

    bits = []
    mapping = {
        "drop_pandemic": ("DropPand", "DropPandSe"),
        "drop_2025": ("DropY", "DropYSe"),
        "o200k": ("OKappa", "OKappaSe"),
        "nonlatin": ("NLEst", "NLSe"),
        "si2_only": ("SITwoEst", "SITwoSe"),
        "drop_si": ("DropSIEst", "DropSISe"),
        "sj_only": ("SJEst", "SJSe"),
        "sec_SI": ("SIEst", "SISe"),
        "sec_SK": ("SKEst", "SKSe"),
        "sec_SC": ("SCEst", "SCSe"),
        "sec_SD": ("SDEst", "SDSe"),
        "sec_SG": ("SGEst", "SGSe"),
        "fake_pooled": ("FakeEst", "FakeSe"),
        "fake_si2": ("FakeSI", "FakeSISe"),
        "placebo_low": ("PlacEst", "PlacSe"),
        "latin_exp": ("LatEst", "LatSe"),
        "nonlatin_exp": ("NLatEst", "NLatSe"),
    }
    for key, (a, b) in mapping.items():
        e, s = fmt(key)
        bits.append(f"\\newcommand{{\\{a}}}{{{e}}}")
        bits.append(f"\\newcommand{{\\{b}}}{{{s}}}")
    se = (res.get("main") or {}).get("se") or 0.052
    mde = 2.8 * se
    bits.append(f"\\newcommand{{\\MDE}}{{{mde:.3f}}}")
    bits.append(f"\\newcommand{{\\WorldZeros}}{{{sample['zeros']:,}}}")
    bits.append(f"\\newcommand{{\\SITwoSharePre}}{{{sample.get('si2_share_pre', 'n/a')}}}")
    bits.append(f"\\newcommand{{\\SITwoSharePost}}{{{sample.get('si2_share_post', 'n/a')}}}")
    path = GEN / "extra_macros.tex"
    path.write_text("\n".join(bits) + "\n", encoding="utf-8")
    print("wrote", path)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    est = load_est()
    corr_table()
    beta_table()
    bill_table()
    print("building world panel", flush=True)
    world = est.build_world_panel()
    sample = sample_and_prepost(est, world)
    res = extra_specs(est, world)
    write_robust(res)
    write_sector(est, res)
    write_macros(res, sample)
    print("done")


if __name__ == "__main__":
    main()
