# The Language Tax and Comparative Advantage in Digital Services

Working paper from [Token Economics](https://github.com/Token-Economics).

**Paper:** [language-tax.pdf](language-tax.pdf) after `make paper` · ACM `sigconf` `nonacm` · December 2026

**Authors:** Parag Paul (RigAi / Token Economics), Saurabh Sarkar (Chicory AI / Token Economics)

Companion measurement paper: [Tokens as a Utility](https://osf.io/preprints/socarxiv/6jnq2_v1) (SocArXiv, 1 December 2026).

## Claim in one line

Tokenizers bill some languages more than English for the same sentence. On FLORES-200 and OpenAI `cl100k`, Burmese is 11.66 times English and Hindi is 4.79 times. Whether that tax moved digital-service exports after ChatGPT (30 November 2022) is the research question. It is not estimated in this draft. BaTIS exporter-to-world coverage is in the repo. The bilateral gravity panel is not.

## What we measured (3 December 2026)

| Object | Result |
| --- | --- |
| Languages | 40, 997 aligned FLORES-200 `dev` sentences |
| Tokenizers | `cl100k`, `o200k`, Llama 3, Qwen 2.5, Mistral, Gemma 2 |
| Highest `cl100k` $\kappa$ | Burmese 11.66, Malayalam 8.95, Khmer 8.92, Kannada 8.89, Telugu 8.35 |
| Hindi | 4.79 on `cl100k`, 1.58 on `o200k`, 1.83 on Gemma 2 |
| Country index | 244 CLDR territories. India 5.05, Bangladesh 5.10, Philippines 1.52, Ireland 1.07 |
| WDI commercial services | country-year coverage, 2015-2024 |
| WDI ICT services | country-year coverage, 2015-2024 |
| BaTIS exporter-to-world | 15,400 observations, 200 exporters, 2015-2025, seven EBOPS categories |
| Gravity coefficient | not estimated. Bilateral panel not loaded |

## Reproduce

```bash
make kappa       # FLORES-200 + tokenizers -> kappa table
make countries   # CLDR-weighted country kappa
make trade       # OECD probe + World Bank WDI coverage
make paper       # latexmk or texlive docker
make all
```

Python 3.12+ with `requirements.txt`. No fabricated trade results: `data_pipeline/06_estimate.py` exits if `data/raw/batis.csv` is missing.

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

Bilateral BaTIS cube, Eloundou et al. occupation scores, Anthropic Economic Index tables, O*NET, ILO wages, EF EPI, CEPII GeoDist. Instructions in `data/README.md`.
