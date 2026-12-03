#!/usr/bin/env python3
"""Compute language tax kappa on FLORES-200 aligned sentences.

kappa(language, tokenizer) = mean token count / mean English token count
on the same 997 FLORES-200 dev sentences.

Never fills a missing tokenizer with a guessed number. A failed tokenizer
is omitted from the table and listed in data/processed/kappa_notes.txt.
"""

from __future__ import annotations

import io
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
TABLES = ROOT / "paper" / "tables"
FLORES_URL = "https://dl.fbaipublicfiles.com/flores200/flores200_dataset.tar.gz"
TAR = RAW / "flores200_dataset.tar.gz"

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
        "google/gemma-2-2b",
    ),
]


def download_flores() -> Path:
    dest = RAW / "flores200_dataset"
    probe = dest / "dev" / "eng_Latn.dev"
    if probe.exists():
        return dest
    RAW.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {FLORES_URL}", flush=True)
    urllib.request.urlretrieve(FLORES_URL, TAR)
    print(f"Extracting {TAR}", flush=True)
    with tarfile.open(TAR, "r:gz") as tf:
        tf.extractall(RAW)
    if not probe.exists():
        # Some tarballs wrap an extra directory.
        matches = list(RAW.glob("**/eng_Latn.dev"))
        if not matches:
            raise FileNotFoundError("FLORES-200 eng_Latn.dev not found after extract")
        return matches[0].parents[1]
    return dest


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
    """Top 40 by cl100k kappa if present, else by first tokenizer."""
    key = (
        "kappa_cl100k_base"
        if any(t.name == "cl100k_base" for t in tokenizers)
        else f"kappa_{tokenizers[0].name}"
    )
    ranked = sorted(rows, key=lambda r: -r[key])
    cols = ["language", "script"] + [f"kappa_{t.name}" for t in tokenizers]
    headers = ["Language", "Script"] + [
        t.name.replace("_", "\\_") for t in tokenizers
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "\\begin{tabular}{ll" + "c" * len(tokenizers) + "}",
        "\\toprule",
        " & ".join(headers) + " \\\\",
        "\\midrule",
    ]
    for row in ranked:
        cells = [row["language"], row["script"]]
        for tok in tokenizers:
            cells.append(f"{row[f'kappa_{tok.name}']:.2f}")
        lines.append(" & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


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
    (OUT / "kappa_notes.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print("wrote", OUT / "kappa_by_language.csv")
    primary = tokenizers[0].name
    ranked = sorted(rows, key=lambda r: -r[f"kappa_{primary}"])
    print(f"kappa on {primary}, high to low:")
    for row in ranked:
        print(f"  {row['language']:24s}  {row[f'kappa_{primary}']:.3f}")


if __name__ == "__main__":
    main()
