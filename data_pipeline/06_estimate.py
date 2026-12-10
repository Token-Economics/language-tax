#!/usr/bin/env python3
"""Triple-difference PPML on BaTIS.

Main identifying equation on exporter-sector-year flows to the world:
  X_ist ~ ln(kappa_i) * high_beta_s * Post_t
  FE: exporter-year, sector-year, exporter-sector

Bilateral kappa_ij specification runs if batis_bilateral.csv exists.
Never invents a coefficient: if the panel is empty, exit 2.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
TABLES = ROOT / "paper" / "tables"
FIGS = ROOT / "paper" / "figures"
GEN = ROOT / "generated"


def iso2_to_iso3() -> dict[str, str]:
    import pycountry

    out = {}
    for c in pycountry.countries:
        out[c.alpha_2] = c.alpha_3
    # BaTIS / CLDR extras
    out.setdefault("XK", "XKX")
    return out


def load_country_kappa() -> pd.DataFrame:
    ck = pd.read_csv(PROC / "country_kappa.csv")
    mp = iso2_to_iso3()
    ck["iso3"] = ck["iso2"].map(mp)
    ck = ck.dropna(subset=["iso3", "kappa"])
    ck["kappa"] = ck["kappa"].astype(float)
    ck["ln_kappa"] = np.log(ck["kappa"].clip(lower=1e-6))
    return ck


def load_lang_kappa() -> pd.DataFrame:
    lk = pd.read_csv(PROC / "kappa_by_language.csv")
    return lk.set_index("iso")["kappa_cl100k_base"].astype(float)


def load_beta() -> pd.DataFrame:
    path = PROC / "sector_beta.csv"
    if not path.exists():
        raise SystemExit("run 04_sector_beta.py first")
    return pd.read_csv(path)


def align_coef(est, se, stars=True) -> str:
    """Right-aligned coefficient with hanging minus and optional stars."""
    if est is None or (isinstance(est, float) and (math.isnan(est) or math.isinf(est))):
        return ""
    star = ""
    if stars and se and se > 0:
        z = abs(est / se)
        if z >= 2.576:
            star = "^{***}"
        elif z >= 1.96:
            star = "^{**}"
        elif z >= 1.645:
            star = "^{*}"
    pad = r"\phantom{-}" if est >= 0 else ""
    tail = r"\ns" if stars and not star else ""
    return f"${pad}{est:.3f}{star}${tail}" if star or pad else f"${est:.3f}${tail}"


def tex_coef(est, se, nobs, note="") -> str:
    if est is None or (isinstance(est, float) and (math.isnan(est) or math.isinf(est))):
        return ""
    stars = ""
    if se and se > 0:
        z = abs(est / se)
        if z >= 2.576:
            stars = "$^{***}$"
        elif z >= 1.96:
            stars = "$^{**}$"
        elif z >= 1.645:
            stars = "$^{*}$"
    return f"{est:.3f}{stars}"


def se_cell(se) -> str:
    if se is None or (isinstance(se, float) and (math.isnan(se) or math.isinf(se))):
        return ""
    return f"({se:.3f})"


def fit_ppml(df: pd.DataFrame, formula: str, cluster: str):
    import pyfixest as pf

    return pf.fepois(formula, data=df, vcov={"CRV1": cluster})


def fit_ols(df: pd.DataFrame, formula: str, cluster: str):
    import pyfixest as pf

    return pf.feols(formula, data=df, vcov={"CRV1": cluster})


def try_fit(fn, *args, label: str = ""):
    try:
        return fn(*args)
    except Exception as exc:
        print(f"{label or 'estimation'} failed: {type(exc).__name__}: {exc}", flush=True)
        return None


def coef_se(model, name: str):
    try:
        tab = model.tidy().reset_index()
    except Exception:
        tab = pd.DataFrame(
            {
                "Coefficient": list(model.coef().index),
                "Estimate": list(model.coef().values),
                "Std. Error": list(model.se().values),
            }
        )
    namecol = None
    for c in tab.columns:
        if str(c).lower() in {"coefficient", "coef", "term", "index"} or c == tab.columns[0]:
            namecol = c
            break
    row = tab[tab[namecol].astype(str) == name]
    if row.empty:
        row = tab[tab[namecol].astype(str).str.contains(name, regex=False)]
    if row.empty:
        return None, None
    est_col = "Estimate" if "Estimate" in tab.columns else "coef"
    se_col = "Std. Error" if "Std. Error" in tab.columns else "se"
    return float(row.iloc[0][est_col]), float(row.iloc[0][se_col])


def nobs(model) -> int:
    for attr in ("_N", "N", "_nobs"):
        if hasattr(model, attr):
            v = getattr(model, attr)
            try:
                return int(v)
            except Exception:
                pass
    try:
        return int(model._data.shape[0])
    except Exception:
        return -1


def build_world_panel() -> pd.DataFrame:
    batis = pd.read_csv(PROC / "batis_exporter_world.csv")
    ck = load_country_kappa()
    beta = load_beta()
    df = batis.merge(ck[["iso3", "kappa", "ln_kappa", "top_iso"]], on="iso3", how="inner")
    df = df.merge(beta, on="ebops", how="inner")
    df["value"] = df["value_mn_usd"].astype(float).clip(lower=0)
    df["post"] = (df["year"] >= 2023).astype(int)
    df["high_beta"] = df["high_beta"].astype(int)
    df["eloundou_beta"] = pd.to_numeric(df["eloundou_beta"], errors="coerce")
    df["lnk_high_post"] = df["ln_kappa"] * df["high_beta"] * df["post"]
    df["lnk_el_post"] = df["ln_kappa"] * df["eloundou_beta"] * df["post"]
    df["fe_it"] = df["iso3"].astype(str) + "_" + df["year"].astype(str)
    df["fe_st"] = df["ebops"].astype(str) + "_" + df["year"].astype(str)
    df["fe_is"] = df["iso3"].astype(str) + "_" + df["ebops"].astype(str)
    df["log_value"] = np.where(df["value"] > 0, np.log(df["value"]), np.nan)
    return df


def build_bilateral_panel() -> pd.DataFrame | None:
    path = PROC / "batis_bilateral.csv"
    if not path.exists():
        return None
    batis = pd.read_csv(path)
    ck = load_country_kappa()
    lang = load_lang_kappa()
    beta = load_beta()
    exp = ck.rename(
        columns={
            "iso3": "exporter",
            "kappa": "kappa_i",
            "ln_kappa": "ln_kappa_i",
            "top_iso": "top_iso_i",
        }
    )
    imp = ck.rename(
        columns={
            "iso3": "importer",
            "kappa": "kappa_j",
            "ln_kappa": "ln_kappa_j",
            "top_iso": "top_iso_j",
        }
    )
    df = batis.merge(
        exp[["exporter", "kappa_i", "ln_kappa_i", "top_iso_i"]],
        on="exporter",
        how="inner",
    )
    df = df.merge(
        imp[["importer", "kappa_j", "ln_kappa_j", "top_iso_j"]],
        on="importer",
        how="inner",
    )
    df = df.merge(beta, on="ebops", how="inner")
    df["kappa_ij"] = df["top_iso_j"].map(lang)
    df = df.dropna(subset=["kappa_ij"])
    df["kappa_ij"] = df["kappa_ij"].astype(float).clip(lower=1e-6)
    df["ln_kappa_ij"] = np.log(df["kappa_ij"])
    df["value"] = df["value_mn_usd"].astype(float).clip(lower=0)
    df["post"] = (df["year"] >= 2023).astype(int)
    df["high_beta"] = df["high_beta"].astype(int)
    # Exporter census kappa x sector x post is identified with importer-sector-year FE.
    # Destination-language kappa_ij is absorbed by those FE, so it uses a weaker set.
    df["lnk_high_post"] = df["ln_kappa_i"] * df["high_beta"] * df["post"]
    df["lnk_ij_high_post"] = df["ln_kappa_ij"] * df["high_beta"] * df["post"]
    df["fe_it"] = df["exporter"].astype(str) + "_" + df["year"].astype(str)
    df["fe_jt"] = df["importer"].astype(str) + "_" + df["year"].astype(str)
    df["fe_st"] = df["ebops"].astype(str) + "_" + df["year"].astype(str)
    df["fe_jst"] = (
        df["importer"].astype(str)
        + "_"
        + df["ebops"].astype(str)
        + "_"
        + df["year"].astype(str)
    )
    df["fe_ijs"] = (
        df["exporter"].astype(str)
        + "_"
        + df["importer"].astype(str)
        + "_"
        + df["ebops"].astype(str)
    )
    df["log_value"] = np.where(df["value"] > 0, np.log(df["value"]), np.nan)
    return df


def event_cols(
    df: pd.DataFrame,
    lnk_col: str,
    treat_col: str = "high_beta",
    prefix: str = "ev",
) -> list[str]:
    years = sorted(df["year"].unique())
    names = []
    for y in years:
        if y == 2019:
            continue
        col = f"{prefix}_{y}"
        df[col] = df[lnk_col] * df[treat_col] * (df["year"] == y).astype(int)
        names.append(col)
    return names


def run_world(df: pd.DataFrame) -> dict:
    import pyfixest as pf

    results = {}
    fe = "fe_it + fe_st + fe_is"
    m = fit_ppml(df, f"value ~ lnk_high_post | {fe}", "iso3")
    est, se = coef_se(m, "lnk_high_post")
    results["world_ppml"] = {
        "est": est,
        "se": se,
        "n": nobs(m),
        "model": m,
    }
    pos = df[df["value"] > 0].copy()
    m_ols = fit_ols(pos, f"log_value ~ lnk_high_post | {fe}", "iso3")
    est, se = coef_se(m_ols, "lnk_high_post")
    results["world_ols"] = {"est": est, "se": se, "n": nobs(m_ols)}

    drop = df[~df["iso3"].isin(["IND", "PHL"])].copy()
    m_drop = fit_ppml(drop, f"value ~ lnk_high_post | {fe}", "iso3")
    est, se = coef_se(m_drop, "lnk_high_post")
    results["world_drop"] = {"est": est, "se": se, "n": nobs(m_drop)}

    el = df.dropna(subset=["eloundou_beta", "lnk_el_post"])
    m_el = fit_ppml(el, f"value ~ lnk_el_post | {fe}", "iso3")
    est, se = coef_se(m_el, "lnk_el_post")
    results["world_eloundou"] = {"est": est, "se": se, "n": nobs(m_el)}

    ev_names = event_cols(df, "ln_kappa")
    rhs = " + ".join(ev_names)
    m_ev = fit_ppml(df, f"value ~ {rhs} | {fe}", "iso3")
    ev = []
    for col in ev_names:
        y = int(col.split("_")[1])
        est, se = coef_se(m_ev, col)
        ev.append({"year": y, "est": est, "se": se})
    ev.append({"year": 2019, "est": 0.0, "se": 0.0})
    results["world_event"] = sorted(ev, key=lambda r: r["year"])

    df["si2"] = (df["ebops"] == "SI2").astype(int)
    ev2_names = event_cols(df, "ln_kappa", treat_col="si2", prefix="evsi2")
    rhs2 = " + ".join(ev2_names)
    print("SI2 event study", flush=True)
    m_ev2 = try_fit(fit_ppml, df, f"value ~ {rhs2} | {fe}", "iso3", label="SI2 event")
    ev2 = []
    if m_ev2 is not None:
        for col in ev2_names:
            y = int(col.split("_")[1])
            est, se = coef_se(m_ev2, col)
            ev2.append({"year": y, "est": est, "se": se})
        ev2.append({"year": 2019, "est": 0.0, "se": 0.0})
        results["si2_event"] = sorted(ev2, key=lambda r: r["year"])
        print("SI2 event done", flush=True)
    results["world_n"] = len(df)
    results["world_exporters"] = int(df["iso3"].nunique())
    results["world_years"] = f"{int(df.year.min())}--{int(df.year.max())}"
    results["world_sectors"] = int(df["ebops"].nunique())
    return results


def run_bilateral(df: pd.DataFrame) -> dict:
    """Bilateral specs that converge.

    Three-way PPML with pair-sector FE fails LSMR demeaning on this
    panel. We therefore report (i) two-way PPML and (ii) three-way OLS
    on positive flows, for both census kappa_i and destination kappa_ij.
    """
    results = {
        "bilat_n": len(df),
        "bilat_exp": int(df["exporter"].nunique()),
        "bilat_imp": int(df["importer"].nunique()),
    }
    pos = df[df["value"] > 0].copy()

    print("bilateral 2-way PPML fe_it+fe_jst", flush=True)
    m = try_fit(
        fit_ppml,
        df,
        "value ~ lnk_high_post | fe_it + fe_jst",
        "exporter",
        label="bilat 2-way PPML",
    )
    if m is not None:
        est, se = coef_se(m, "lnk_high_post")
        results["bilat_ppml"] = {"est": est, "se": se, "n": nobs(m)}
        print("bilat 2-way PPML", est, se, "n", nobs(m), flush=True)

    print("bilateral 3-way OLS fe_it+fe_jst+fe_ijs", flush=True)
    m = try_fit(
        fit_ols,
        pos,
        "log_value ~ lnk_high_post | fe_it + fe_jst + fe_ijs",
        "exporter",
        label="bilat 3-way OLS",
    )
    if m is not None:
        est, se = coef_se(m, "lnk_high_post")
        results["bilat_ols"] = {"est": est, "se": se, "n": nobs(m)}
        print("bilat 3-way OLS", est, se, "n", nobs(m), flush=True)

    print("kappa_ij 2-way PPML fe_it+fe_jt+fe_st", flush=True)
    m = try_fit(
        fit_ppml,
        df,
        "value ~ lnk_ij_high_post | fe_it + fe_jt + fe_st",
        "exporter",
        label="kappa_ij 2-way PPML",
    )
    if m is not None:
        est, se = coef_se(m, "lnk_ij_high_post")
        results["bilat_kij"] = {"est": est, "se": se, "n": nobs(m)}
        print("kappa_ij 2-way PPML", est, se, "n", nobs(m), flush=True)

    print("kappa_ij 3-way OLS fe_it+fe_jt+fe_st+fe_ijs", flush=True)
    m = try_fit(
        fit_ols,
        pos,
        "log_value ~ lnk_ij_high_post | fe_it + fe_jt + fe_st + fe_ijs",
        "exporter",
        label="kappa_ij 3-way OLS",
    )
    if m is not None:
        est, se = coef_se(m, "lnk_ij_high_post")
        results["bilat_kij_ols"] = {"est": est, "se": se, "n": nobs(m)}
        print("kappa_ij 3-way OLS", est, se, "n", nobs(m), flush=True)

    return results


def _spec_cols(res: dict, keys: list[str], labels: list[str]):
    cols, names = [], []
    for k, lab in zip(keys, labels):
        if k in res and res[k].get("est") is not None:
            cols.append(k)
            names.append(lab)
    return cols, names


def write_main_table(res: dict):
    TABLES.mkdir(parents=True, exist_ok=True)
    cols, labels = _spec_cols(
        res,
        ["world_ppml", "world_ols", "world_drop", "world_eloundou"],
        [
            "PPML",
            "OLS log",
            "Drop IN, PH",
            r"Eloundou $\beta_s$",
        ],
    )
    header = " & ".join(
        [r"\mc{(" + str(i + 1) + ")}" for i in range(len(cols))]
    )
    names = " & ".join([rf"\mc{{{lab}}}" for lab in labels])
    coefs, ses, ns = [], [], []
    for k in cols:
        r = res[k]
        coefs.append(align_coef(r["est"], r["se"]))
        ses.append(f"$({r['se']:.3f})$" if r.get("se") is not None else "")
        ns.append(f"{r['n']:,}".replace(",", "{,}") if r["n"] and r["n"] > 0 else "")
    yes = " & ".join([r"\mc{Yes}"] * len(cols))
    lines = [
        r"{\setlength{\tabcolsep}{11pt}%",
        r"\begin{tabular}{@{}l" + "r" * len(cols) + "@{}}",
        r"\toprule",
        " & " + names + " \\\\",
        " & " + header + " \\\\",
        r"\midrule",
        r"$\ln\kappa_i\times$ high-$\beta\times$ Post"
        + " & "
        + " & ".join(coefs)
        + " \\\\",
        " & " + " & ".join(ses) + " \\\\",
        r"\midrule",
        "Observations & " + " & ".join(ns) + " \\\\",
        "Exporter-year FE & " + yes + " \\\\",
        "Sector-year FE & " + yes + " \\\\",
        "Exporter-sector FE & " + yes + " \\\\",
        r"\bottomrule",
        r"\end{tabular}}",
    ]
    dest = TABLES / "table_dd.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


def write_bilat_table(res: dict):
    cols, labels = _spec_cols(
        res,
        ["bilat_ppml", "bilat_ols", "bilat_kij", "bilat_kij_ols"],
        [
            r"PPML $\kappa_i$",
            r"OLS $\kappa_i$",
            r"PPML $\kappa_{ij}$",
            r"OLS $\kappa_{ij}$",
        ],
    )
    if not cols:
        return
    header = " & ".join(
        [r"\mc{(" + str(i + 1) + ")}" for i in range(len(cols))]
    )
    names = " & ".join([rf"\mc{{{lab}}}" for lab in labels])
    coefs, ses, ns = [], [], []
    for k in cols:
        r = res[k]
        coefs.append(align_coef(r["est"], r["se"]))
        ses.append(f"$({r['se']:.3f})$" if r.get("se") is not None else "")
        ns.append(f"{r['n']:,}".replace(",", "{,}") if r["n"] and r["n"] > 0 else "")
    pair_fe = []
    for k in cols:
        pair_fe.append(r"\mc{Yes}" if k in {"bilat_ols", "bilat_kij_ols"} else r"\mc{No}")
    yes = " & ".join([r"\mc{Yes}"] * len(cols))
    lines = [
        r"{\setlength{\tabcolsep}{10pt}%",
        r"\begin{tabular}{@{}l" + "r" * len(cols) + "@{}}",
        r"\toprule",
        " & " + names + " \\\\",
        " & " + header + " \\\\",
        r"\midrule",
        r"$\ln\kappa\times$ high-$\beta\times$ Post"
        + " & "
        + " & ".join(coefs)
        + " \\\\",
        " & " + " & ".join(ses) + " \\\\",
        r"\midrule",
        "Observations & " + " & ".join(ns) + " \\\\",
        "Exporter-year FE & " + yes + " \\\\",
        "Pair-sector FE & " + " & ".join(pair_fe) + " \\\\",
        r"\bottomrule",
        r"\end{tabular}}",
        r"\vspace{4pt}",
        r"\begin{minipage}{\linewidth}",
        r"\raggedright\footnotesize",
        r"Notes. Destination FE: (1)--(2) importer-sector-year; (3)--(4) importer-year and sector-year. Pair-sector PPML does not converge. $^{*}p<0.10$, $^{**}p<0.05$, $^{***}p<0.01$.",
        r"\end{minipage}",
    ]
    dest = TABLES / "table_bilat.tex"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", dest)


def _event_plot_and_table(
    ev_raw: list[dict],
    dest_stem: str,
    ylabel: str,
    table_name: str,
):
    import matplotlib.pyplot as plt

    ev = [r for r in ev_raw if r["est"] is not None]
    years = [r["year"] for r in ev]
    est = [r["est"] for r in ev]
    se = [r["se"] or 0 for r in ev]
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.axvline(2022.5, color="black", linewidth=0.8, linestyle="--")
    ax.errorbar(
        years,
        est,
        yerr=[1.96 * s if s else 0 for s in se],
        fmt="o",
        color="#1f4e79",
        capsize=3,
        linewidth=1.2,
    )
    ax.set_ylabel(ylabel)
    ax.set_xlabel("Year")
    ax.set_xticks(years)
    fig.tight_layout()
    FIGS.mkdir(parents=True, exist_ok=True)
    dest = FIGS / f"{dest_stem}.png"
    fig.savefig(dest, dpi=200)
    fig.savefig(dest.with_suffix(".pdf"))
    plt.close()
    print("wrote", dest)

    lines = [
        "\\begin{tabular}{lcc}",
        "\\toprule",
        "Year & Estimate & Std.\\ error \\\\",
        "\\midrule",
    ]
    for r in ev:
        if r["year"] == 2019:
            lines.append("2019 (omitted) & 0.00 & -- \\\\")
        else:
            lines.append(
                f"{r['year']} & {r['est']:.3f} & {r['se']:.3f} \\\\"
                if r["se"] is not None
                else f"{r['year']} & {r['est']:.3f} & --- \\\\"
            )
    lines += ["\\bottomrule", "\\end{tabular}"]
    (TABLES / table_name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_event_figure(res: dict):
    _event_plot_and_table(
        res["world_event"],
        "fig_event",
        r"Coefficient on $\ln\kappa_i \times$ high-$\beta$",
        "table_event.tex",
    )
    if res.get("si2_event"):
        _event_plot_and_table(
            res["si2_event"],
            "fig_event_si2",
            r"Coefficient on $\ln\kappa_i \times$ SI2",
            "table_event_si2.tex",
        )


def write_macros(res: dict):
    def fmt(r):
        if not r or r.get("est") is None:
            return "n/a", "n/a"
        return f"{r['est']:.3f}", f"{r['se']:.3f}"

    def nfmt(r):
        n = (r or {}).get("n")
        if not n or n < 0:
            return "n/a"
        return f"{n:,}"

    a, se = fmt(res.get("world_ppml"))
    ols, olsse = fmt(res.get("world_ols"))
    drop, dropse = fmt(res.get("world_drop"))
    el, else_ = fmt(res.get("world_eloundou"))
    b, bse = fmt(res.get("bilat_ppml"))
    bols, bolsse = fmt(res.get("bilat_ols"))
    kij, kijse = fmt(res.get("bilat_kij"))
    kijols, kijolsse = fmt(res.get("bilat_kij_ols"))
    ev = {r["year"]: r for r in res.get("world_event", []) if r.get("est") is not None}

    def evfmt(year):
        r = ev.get(year)
        if not r:
            return "n/a", "n/a"
        return f"{r['est']:.3f}", f"{r['se']:.3f}"

    e23, e23se = evfmt(2023)
    e24, e24se = evfmt(2024)
    ev2 = {r["year"]: r for r in res.get("si2_event", []) if r.get("est") is not None}

    def ev2fmt(year):
        r = ev2.get(year)
        if not r:
            return "n/a", "n/a"
        return f"{r['est']:.3f}", f"{r['se']:.3f}"

    s23, s23se = ev2fmt(2023)
    s24, s24se = ev2fmt(2024)
    s22, s22se = ev2fmt(2022)
    bits = [
        f"\\newcommand{{\\DDest}}{{{a}}}",
        f"\\newcommand{{\\DDse}}{{{se}}}",
        f"\\newcommand{{\\DDn}}{{{nfmt(res.get('world_ppml'))}}}",
        f"\\newcommand{{\\DDOls}}{{{ols}}}",
        f"\\newcommand{{\\DDOlsSe}}{{{olsse}}}",
        f"\\newcommand{{\\DDDrop}}{{{drop}}}",
        f"\\newcommand{{\\DDDropSe}}{{{dropse}}}",
        f"\\newcommand{{\\DDEl}}{{{el}}}",
        f"\\newcommand{{\\DDElSe}}{{{else_}}}",
        f"\\newcommand{{\\WorldN}}{{{res.get('world_n', 0):,}}}",
        f"\\newcommand{{\\WorldExp}}{{{res.get('world_exporters', 0)}}}",
        f"\\newcommand{{\\WorldYears}}{{{res.get('world_years', '')}}}",
        f"\\newcommand{{\\WorldSec}}{{{res.get('world_sectors', 0)}}}",
        f"\\newcommand{{\\BilatEst}}{{{b}}}",
        f"\\newcommand{{\\BilatSe}}{{{bse}}}",
        f"\\newcommand{{\\BilatN}}{{{nfmt(res.get('bilat_ppml'))}}}",
        f"\\newcommand{{\\BilatOls}}{{{bols}}}",
        f"\\newcommand{{\\BilatOlsSe}}{{{bolsse}}}",
        f"\\newcommand{{\\KijEst}}{{{kij}}}",
        f"\\newcommand{{\\KijSe}}{{{kijse}}}",
        f"\\newcommand{{\\KijN}}{{{nfmt(res.get('bilat_kij'))}}}",
        f"\\newcommand{{\\KijOls}}{{{kijols}}}",
        f"\\newcommand{{\\KijOlsSe}}{{{kijolsse}}}",
        f"\\newcommand{{\\BilatExp}}{{{res.get('bilat_exp', 'n/a')}}}",
        f"\\newcommand{{\\BilatImp}}{{{res.get('bilat_imp', 'n/a')}}}",
        f"\\newcommand{{\\BilatPanelN}}{{{res.get('bilat_n', 0):,}}}",
        f"\\newcommand{{\\EvTwentyThree}}{{{e23}}}",
        f"\\newcommand{{\\EvTwentyThreeSe}}{{{e23se}}}",
        f"\\newcommand{{\\EvTwentyFour}}{{{e24}}}",
        f"\\newcommand{{\\EvTwentyFourSe}}{{{e24se}}}",
        f"\\newcommand{{\\EvSITwoTwentyTwo}}{{{s22}}}",
        f"\\newcommand{{\\EvSITwoTwentyTwoSe}}{{{s22se}}}",
        f"\\newcommand{{\\EvSITwoTwentyThree}}{{{s23}}}",
        f"\\newcommand{{\\EvSITwoTwentyThreeSe}}{{{s23se}}}",
        f"\\newcommand{{\\EvSITwoTwentyFour}}{{{s24}}}",
        f"\\newcommand{{\\EvSITwoTwentyFourSe}}{{{s24se}}}",
    ]
    path = GEN / "estimate_macros.tex"
    GEN.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(bits) + "\n", encoding="utf-8")
    print("wrote", path)

    cov = PROC / "COVERAGE.md"
    marker = "## Estimates (06_estimate.py"
    body = cov.read_text(encoding="utf-8") if cov.exists() else ""
    if marker in body:
        body = body.split(marker)[0].rstrip() + "\n"
    extra = [
        "",
        "## Estimates (06_estimate.py, 4 December 2026)",
        "",
        f"World PPML: {a} (se {se}), n={nfmt(res.get('world_ppml'))}, "
        f"{res.get('world_exporters', 0)} exporters, {res.get('world_sectors', 0)} sectors, "
        f"{res.get('world_years', '')}.",
        f"World OLS: {ols} (se {olsse}). Drop IN/PH: {drop} (se {dropse}). "
        f"Eloundou: {el} (se {else_}).",
        f"Bilateral 2-way PPML (census kappa_i): {b} (se {bse}), n={nfmt(res.get('bilat_ppml'))}.",
        f"Bilateral 3-way OLS: {bols} (se {bolsse}).",
        f"Destination kappa_ij 2-way PPML: {kij} (se {kijse}), n={nfmt(res.get('bilat_kij'))}.",
        f"Destination kappa_ij 3-way OLS: {kijols} (se {kijolsse}).",
        "Three-way PPML with pair-sector FE does not converge.",
        "",
    ]
    cov.write_text(body + "\n".join(extra), encoding="utf-8")
    print("updated", cov)


def main():
    world_path = PROC / "batis_exporter_world.csv"
    if not world_path.exists():
        print("No exporter-world BaTIS. Run 03_services_trade.py.", file=sys.stderr)
        raise SystemExit(2)
    print("building exporter-world panel", flush=True)
    world = build_world_panel()
    print(
        f"world panel {len(world)} rows, {world.iso3.nunique()} exporters, "
        f"{world.ebops.nunique()} sectors, {world.year.min()}-{world.year.max()}",
        flush=True,
    )
    res = run_world(world)
    print(
        "PPML",
        res["world_ppml"]["est"],
        "se",
        res["world_ppml"]["se"],
        "n",
        res["world_ppml"]["n"],
        flush=True,
    )
    bilat = build_bilateral_panel()
    if bilat is not None:
        print(
            f"bilateral panel {len(bilat)} rows, {bilat.exporter.nunique()} exp, "
            f"{bilat.importer.nunique()} imp",
            flush=True,
        )
        res.update(run_bilateral(bilat))
    else:
        print("no bilateral file yet; skipping kappa_ij spec", flush=True)
    write_main_table(res)
    write_bilat_table(res)
    write_event_figure(res)
    write_macros(res)
    print("done")


if __name__ == "__main__":
    main()
