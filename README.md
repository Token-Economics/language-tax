# The Language Tax: What a Token Costs in Each Language

Working paper from [Token Economics](https://github.com/Token-Economics).

**Paper:** [language-tax.pdf](language-tax.pdf) after `make paper` · [arxiv.zip](arxiv.zip) after `make arxiv` · ACM `sigconf` `nonacm` · December 2026

**Authors:** Parag Paul (RigAi / Token Economics), Saurabh Sarkar (Chicory AI / Token Economics), Avinash Anand (RigAi / Token Economics)

Scholar: [Parag Paul](https://scholar.google.com/citations?user=RllyRPoAAAAJ&hl=en)

Companion measurement paper: [Tokens as a Utility](https://osf.io/preprints/socarxiv/6jnq2_v1) (SocArXiv, 1 December 2026).

## Claim in one line

Tokenizers bill some languages more than English for the same sentence. On FLORES-200 and OpenAI `cl100k`, Burmese is 11.66 times English, Kannada is 8.89, and Hindi is 4.79. At $3 per million input tokens, a million tokens of English meaning costs $3 in English and $26.66 in Kannada. The 2024 `o200k` tokenizer cuts Hindi to 1.58. Scaled by GDP per capita, that packet is 19 minutes of average US income and 2,985 minutes of average Indian income at census language weights.

## What we measured

| Object | Result |
| --- | --- |
| Languages | 53, 997 aligned FLORES-200 `dev` sentences |
| Tokenizers | `cl100k`, `o200k`, Llama 3, Qwen 2.5, Mistral, Gemma 2 |
| Highest `cl100k` $\kappa$ | Burmese 11.66, Malayalam 8.95, Khmer 8.92, Kannada 8.89, Telugu 8.35 |
| Hindi | 4.79 on `cl100k`, 1.58 on `o200k`, 1.83 on Gemma 2 |
| Country index | 251 CLDR territories. India 5.05, Bangladesh 5.10, Philippines 1.52, Ireland 1.07 |
| Incidence | World Bank GDP per capita, current USD, latest year through 2025. 200 countries merged |

This draft prices the meter. It does not estimate a trade elasticity. BaTIS files stay in the repo from the earlier draft; they do not record the language on the invoice.

## Reproduce

```bash
make kappa       # FLORES-200 + tokenizers -> kappa table
make countries   # CLDR-weighted country kappa
make incidence   # dollar bills and GDP-per-capita minutes
make paper       # latexmk, tectonic, or texlive docker
make arxiv       # arxiv.zip (also rebuilds the PDF)
```

Python 3.12+ with `requirements.txt`. `data_pipeline/08_incidence.py` uses the saved World Bank GDP file. It does not invent a missing country.

## Repo layout

| Path | Role |
| --- | --- |
| `paper/main.tex` | ACM working-paper source |
| `paper/references.bib` | Bibliography |
| `data_pipeline/` | Download and build scripts |
| `data/README.md` | Sources, licenses, access dates |
| `data/processed/` | Measured csv and COVERAGE.md |
| `generated/` | TeX macros from the measurement |
