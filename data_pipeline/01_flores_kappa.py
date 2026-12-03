#!/usr/bin/env python3
"""Compute language tax kappa on FLORES-200 aligned sentences.

kappa(language, tokenizer) = mean token count / mean English token count
on the same 997 FLORES-200 dev sentences.

Never fills a missing tokenizer with a guessed number. A failed tokenizer
is omitted from the table and listed in data/processed/kappa_notes.txt.
"""

from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
TABLES = ROOT / "paper" / "tables"
# Official tarball (dl.fbaipublicfiles.com) returns 403 from this host.
# FLORES-200 dev files are mirrored in Petrov et al.'s public NeurIPS 2023
# replication repo (CC-BY-SA 4.0, same sentences).
FLORES_RAW = (
    "https://raw.githubusercontent.com/AleksandarPetrov/"
    "tokenization-fairness/main/flores200_dataset/dev/{code}.dev"
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from languages import ENGLISH, LANGS  # noqa: E402

TOKENIZER_SPECS = [
    ("cl100k_base", "tiktoken", "cl100k_base"),
    ("o200k_base", "tiktoken", "o200k_base"),
    (
        "llama3",
        "hf_json",
        "unsloth/Llama-3.2-1B",
    ),
    (
        "qwen25",
        "hf_json",
        "Qwen/Qwen2.5-0.5B",
    ),
    (
        "mistral",
        "hf_json",
        "mistralai/Mistral-7B-v0.3",
    ),
    (
        "gemma2",
        "hf_json",
        "unsloth/gemma-2-2b-it",
    ),
]


def _urlopen(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "language-tax/0.1 (research; parag@rigai.co)"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def download_flores() -> Path:
    dest = RAW / "flores200_dataset" / "dev"
    dest.mkdir(parents=True, exist_ok=True)
    for code, name, iso, script in LANGS:
        path = dest / f"{code}.dev"
        if path.exists() and path.stat().st_size > 0:
            continue
        url = FLORES_RAW.format(code=code)
        print(f"Downloading {code} from GitHub mirror", flush=True)
        path.write_bytes(_urlopen(url))
    return dest.parent


def read_dev(root: Path, code: str) -> list[str]:
    path = root / "dev" / f"{code}.dev"
    if not path.exists():
        alt = root / "flores200_dataset" / "dev" / f"{code}.dev"
        path = alt if alt.exists() else path
    text = path.read_text(encoding="utf-8")
    lines = [ln.rstrip("\n") for ln in text.splitlines() if ln.strip()]
    return lines


class Ticker:
    def __init__(self, name: str, encode):
        self.name = name
        self.encode = encode

    def n_tokens(self, text: str) -> int:
        return len(self.encode(text))


def load_tiktoken(name: str) -> Ticker:
    import tiktoken

    enc = tiktoken.get_encoding(name)
    return Ticker(name, enc.encode)


def load_hf_json(repo: str, cache: Path) -> Ticker:
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    cache.mkdir(parents=True, exist_ok=True)
    path = hf_hub_download(
        repo_id=repo,
        filename="tokenizer.json",
        local_dir=str(cache / repo.replace("/", "__")),
    )
    tok = Tokenizer.from_file(path)

    def encode(text: str):
        return tok.encode(text).ids

    return Ticker(repo, encode)


def load_tokenizers() -> tuple[list[Ticker], list[str]]:
    loaded = []
    notes = []
    tok_cache = RAW / "tokenizers"
    for name, kind, spec in TOKENIZER_SPECS:
        try:
            if kind == "tiktoken":
                loaded.append(load_tiktoken(spec))
                loaded[-1].name = name
            elif kind == "hf_json":
                t = load_hf_json(spec, tok_cache)
                t.name = name
                loaded.append(t)
            notes.append(f"OK {name} ({spec})")
            print(f"loaded tokenizer {name}", flush=True)
        except Exception as exc:
            notes.append(f"SKIP {name} ({spec}): {type(exc).__name__}: {exc}")
            print(notes[-1], flush=True)
    if not loaded:
        raise RuntimeError("no tokenizer loaded")
    return loaded, notes


def kappa_table(sentences: dict[str, list[str]], tokenizers: list[Ticker]):
    n_eng = len(sentences[ENGLISH])
    rows = []
    for code, name, iso, script in LANGS:
        lines = sentences[code]
        if len(lines) != n_eng:
            raise ValueError(f"{code} has {len(lines)} lines, English has {n_eng}")
        row = {
            "code": code,
            "language": name,
            "iso": iso,
            "script": script,
            "n_sentences": n_eng,
        }
        for tok in tokenizers:
            counts = [tok.n_tokens(s) for s in lines]
            eng = [tok.n_tokens(s) for s in sentences[ENGLISH]]
            mean = sum(counts) / len(counts)
            mean_eng = sum(eng) / len(eng)
            row[f"mean_{tok.name}"] = mean
            row[f"kappa_{tok.name}"] = mean / mean_eng
        rows.append(row)
    return rows


def write_csv(rows, tokenizers, path: Path):
    import csv

    fields = ["code", "language", "iso", "script", "n_sentences"]
    for tok in tokenizers:
        fields += [f"mean_{tok.name}", f"kappa_{tok.name}"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in rows:
            w.writerow(row)


def write_tex(rows, tokenizers, path: Path):
    """All measured languages, sorted by cl100k kappa."""
    key = (
        "kappa_cl100k_base"
        if any(t.name == "cl100k_base" for t in tokenizers)
        else f"kappa_{tokenizers[0].name}"
    )
    show = [t for t in tokenizers if t.name in {
        "cl100k_base", "o200k_base", "llama3", "qwen25", "mistral", "gemma2"
    }]
    ranked = sorted(rows, key=lambda r: -r[key])
    headers = ["Language", "Script"] + [
        {"cl100k_base": "cl100k", "o200k_base": "o200k",
         "llama3": "Llama 3", "qwen25": "Qwen 2.5",
         "mistral": "Mistral", "gemma2": "Gemma 2"}.get(
            t.name, t.name.replace("_", "\\_")
        )
        for t in show
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "\\begin{tabular}{ll" + "c" * len(show) + "}",
        "\\toprule",
        " & ".join(headers) + " \\\\",
        "\\midrule",
    ]
    for row in ranked:
        cells = [row["language"], row["script"]]
        for tok in show:
            cells.append(f"{row[f'kappa_{tok.name}']:.2f}")
        lines.append(" & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_figure(rows, path: Path):
    import matplotlib.pyplot as plt

    ranked = sorted(rows, key=lambda r: r["kappa_cl100k_base"])
    names = [r["language"] for r in ranked]
    k1 = [r["kappa_cl100k_base"] for r in ranked]
    k2 = [r.get("kappa_o200k_base", 0) for r in ranked]
    fig, ax = plt.subplots(figsize=(6.4, 7.2))
    y = range(len(names))
    ax.barh(list(y), k1, height=0.4, label="cl100k (GPT-4 class)", color="#1f4e79")
    ax.barh([v + 0.4 for v in y], k2, height=0.4, label="o200k (GPT-4o class)", color="#c47b2b")
    ax.axvline(1.0, color="black", linewidth=0.8)
    ax.set_yticks([v + 0.2 for v in y], names, fontsize=7)
    ax.set_xlabel("Tokens per aligned sentence relative to English")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_xlim(0, max(k1) * 1.05)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    fig.savefig(path.with_suffix(".pdf"))
    plt.close()


def write_macros(rows, tokenizers, path: Path):
    def get(iso_name, tok="cl100k_base"):
        for row in rows:
            if row["language"] == iso_name:
                return row[f"kappa_{tok}"]
        return None

    tok_names = [t.name for t in tokenizers]
    primary = "cl100k_base" if "cl100k_base" in tok_names else tok_names[0]
    ranked = sorted(rows, key=lambda r: -r[f"kappa_{primary}"])
    high = ranked[0]
    # English should be 1; pick a high non-English.
    non_eng = [r for r in ranked if r["code"] != ENGLISH]
    bits = [
        f"\\newcommand{{\\NLangs}}{{{len(rows)}}}",
        f"\\newcommand{{\\NSentences}}{{{rows[0]['n_sentences']}}}",
        f"\\newcommand{{\\NTokenizers}}{{{len(tokenizers)}}}",
        f"\\newcommand{{\\PrimaryTok}}{{{primary.replace('_', '\\_')}}}",
        f"\\newcommand{{\\HighLang}}{{{non_eng[0]['language']}}}",
        f"\\newcommand{{\\HighKappa}}{{{non_eng[0][f'kappa_{primary}']:.2f}}}",
    ]
    examples = [
        ("Hindi", "KappaHindi"),
        ("Telugu", "KappaTelugu"),
        ("Tamil", "KappaTamil"),
        ("Tagalog", "KappaTagalog"),
        ("Chinese (Simplified)", "KappaChinese"),
        ("German", "KappaGerman"),
        ("Japanese", "KappaJapanese"),
        ("Arabic (Standard)", "KappaArabic"),
        ("Burmese", "KappaBurmese"),
        ("Spanish", "KappaSpanish"),
    ]
    for lang, macro in examples:
        val = get(lang, primary)
        if val is not None:
            bits.append(f"\\newcommand{{\\{macro}}}{{{val:.2f}}}")
    if "o200k_base" in tok_names:
        for lang, macro in [("Hindi", "KappaHindiO"), ("Burmese", "KappaBurmeseO")]:
            val = get(lang, "o200k_base")
            if val is not None:
                bits.append(f"\\newcommand{{\\{macro}}}{{{val:.2f}}}")
    if "gemma2" in tok_names:
        for lang, macro in [("Hindi", "KappaHindiG"), ("Burmese", "KappaBurmeseG"),
                            ("Telugu", "KappaTeluguG")]:
            val = get(lang, "gemma2")
            if val is not None:
                bits.append(f"\\newcommand{{\\{macro}}}{{{val:.2f}}}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(bits) + "\n", encoding="utf-8")


def main():
    flores = download_flores()
    sentences = {}
    for code, name, iso, script in LANGS:
        sentences[code] = read_dev(flores, code)
        print(f"read {code}: {len(sentences[code])} sentences", flush=True)
    tokenizers, notes = load_tokenizers()
    rows = kappa_table(sentences, tokenizers)
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(rows, tokenizers, OUT / "kappa_by_language.csv")
    write_tex(rows, tokenizers, TABLES / "table_kappa.tex")
    write_macros(rows, tokenizers, ROOT / "generated" / "kappa_macros.tex")
    figs = ROOT / "paper" / "figures"
    if any(t.name == "o200k_base" for t in tokenizers):
        write_figure(rows, figs / "fig_kappa.png")
    (OUT / "kappa_notes.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print("wrote", OUT / "kappa_by_language.csv")
    primary = tokenizers[0].name
    ranked = sorted(rows, key=lambda r: -r[f"kappa_{primary}"])
    print(f"kappa on {primary}, high to low:")
    for row in ranked:
        print(f"  {row['language']:24s}  {row[f'kappa_{primary}']:.3f}")


if __name__ == "__main__":
    main()
