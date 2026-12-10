# The Language Tax and Comparative Advantage in Digital Services

Working paper from [Token Economics](https://github.com/Token-Economics).

**Paper:** [language-tax.pdf](language-tax.pdf) after `make paper` · [arxiv.zip](arxiv.zip) after `make arxiv` · ACM `sigconf` `nonacm` · December 2026

**Authors:** Parag Paul (RigAi / Token Economics), Saurabh Sarkar (Chicory AI / Token Economics), Avinash Anand (RigAi / Token Economics)

Scholar: [Parag Paul](https://scholar.google.com/citations?user=RllyRPoAAAAJ&hl=en)

Companion measurement paper: [Tokens as a Utility](https://osf.io/preprints/socarxiv/6jnq2_v1) (SocArXiv, 1 December 2026).

## Claim in one line

Tokenizers bill some languages more than English for the same sentence. On FLORES-200 and OpenAI `cl100k`, Burmese is 11.66 times English and Hindi is 4.79 times. Hindi's unit-cost increase at a 30 percent token share is about 60 percent; the inverse trade-weight term at $\theta=4$ is 556 percent. The trade test is exploratory: pooled PPML is -0.044 (0.052). Computer services (SI2) are associated with -0.121 (0.042); a 2018-2019 placebo is already -0.083 (0.049).

## What we measured (4 December 2026)

| Object | Result |
| --- | --- |
| Languages | 53, 997 aligned FLORES-200 `dev` sentences |
| Tokenizers | `cl100k`, `o200k`, Llama 3, Qwen 2.5, Mistral, Gemma 2 |
| Highest `cl100k` $\kappa$ | Burmese 11.66, Malayalam 8.95, Khmer 8.92, Kannada 8.89, Telugu 8.35 |
| Hindi | 4.79 on `cl100k`, 1.58 on `o200k`, 1.83 on Gemma 2 |
| Country index | 251 CLDR territories. India 5.05, Bangladesh 5.10, Philippines 1.52, Ireland 1.07, Sweden 1.31 |
| WDI commercial services | country-year coverage, 2015-2024 |
| WDI ICT services | country-year coverage, 2015-2024 |
| BaTIS exporter-to-world | 15,400 raw rows (15,015 after $\kappa$ merge), 195 exporters, 2015-2025, seven EBOPS categories |
| BaTIS bilateral | 2,912,910 cells, 195 exporters, 195 importers |
| Sector $\beta$ | pre-declared binary plus Eloundou occupation weights |
| World PPML | $-0.044$ $(0.052)$, $n=15{,}015$ |
| World OLS | $+0.080$ $(0.048)$ |
| Bilateral $\kappa_{ij}$ PPML (no pair FE) | $-0.535$ $(0.087)$, $n=2{,}912{,}910$ |
| Bilateral $\kappa_{ij}$ OLS (pair-sector FE) | $+0.035$ $(0.005)$ |

## Reproduce

```bash
make kappa       # FLORES-200 + tokenizers -> kappa table
make countries   # CLDR-weighted country kappa
make trade       # OECD BaTIS exporter-world + World Bank WDI
make bilateral   # OECD BaTIS bilateral cube (large)
make beta        # Eloundou occupation scores -> EBOPS
make estimate    # PPML / OLS triple difference, including SI2 event study
make extra       # sector-by-sector, placebos, drop parent SI
make paper       # latexmk, tectonic, or texlive docker
make arxiv       # arxiv.zip (also rebuilds the PDF)
make all
```

Python 3.12+ with `requirements.txt`. `data_pipeline/06_estimate.py` exits if the exporter-world BaTIS file is missing. It does not invent a coefficient.

## Repo layout

| Path | Role |
| --- | --- |
| `paper/main.tex` | ACM working-paper source |
| `paper/references.bib` | Bibliography |
| `data_pipeline/` | Download and build scripts |
| `data/README.md` | Sources, licenses, access dates |
| `data/processed/` | Measured csv and COVERAGE.md |
| `generated/` | TeX macros from the measurement |

## Manual downloads still needed

Anthropic Economic Index tables, O*NET, ILO wages, EF EPI, CEPII GeoDist. Instructions in `data/README.md`.
