# Data sources

Access date for every live pull: 2 December 2026.
Do not invent numbers. If a script cannot download a file, it writes a
manual-download note under `data/processed/` and exits that step with a
non-zero code.

## 1. FLORES-200 (language tax)

- Source: Facebook AI Research, FLORES-200 parallel evaluation set.
- Original tarball: `https://dl.fbaipublicfiles.com/flores200/flores200_dataset.tar.gz`
  (HTTP 403 from this host on 2 December 2026).
- Access path used: public mirror in Petrov, La Malfa, Torr, Bibi,
  NeurIPS 2023 replication repo,
  `https://github.com/AleksandarPetrov/tokenization-fairness`
  (`flores200_dataset/dev/{code}.dev`). Same CC-BY-SA 4.0 sentences.
- Paper: NLLB Team, "No Language Left Behind", TMLR 2022,
  https://arxiv.org/abs/2207.04672
- What we use: `dev` split, 997 aligned sentences per language.
- Local path after `make kappa`: `data/raw/flores200_dataset/`.
- Output: `data/processed/kappa_by_language.csv`,
  `paper/tables/table_kappa.tex`.

Tokenizers (all counted on the same 997 sentences):

| Tokenizer | How obtained | License note |
| --- | --- | --- |
| OpenAI `cl100k_base` | `tiktoken` | GPT-4 / GPT-3.5 class |
| OpenAI `o200k_base` | `tiktoken` | GPT-4o class (2024) |
| Llama 3 | Hugging Face `tokenizer.json` from `unsloth/Llama-3.2-1B` | Llama 3 Community License |
| Qwen 2.5 | Hugging Face `Qwen/Qwen2.5-0.5B` tokenizer | Apache-2.0 / Tongyi Qianwen |
| Mistral | Hugging Face `mistralai/Mistral-7B-v0.3` tokenizer if public; otherwise skipped | Apache-2.0 |
| Gemma 2 | Hugging Face `unsloth/gemma-2-2b-it` (public copy of Google's tokenizer.json) | Gemma license |

Kappa for language ell is mean tokens(ell) / mean tokens(English) on the
aligned FLORES-200 `dev` sentences. English is 1 by construction.

## 2. Country to language

- Unicode CLDR supplemental territory info:
  `https://raw.githubusercontent.com/unicode-org/cldr-json/main/cldr-json/cldr-core/supplemental/territoryInfo.json`
- License: Unicode License (https://www.unicode.org/license.txt)
- Official-language population shares from CLDR `languagePopulation`.
- Country kappa is the population-share weighted average of language
  kappas, with English as the residual if shares do not sum to one.
- CEPII language / GeoDist files are not pulled automatically (they
  require a click-through). Manual URL:
  http://www.cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=6
- Output: `data/processed/country_kappa.csv` if CLDR and kappa both exist.

## 3. Services trade

Preferred: WTO-OECD Balanced Trade in Services (BaTIS), EBOPS 2010.
- Page: https://www.oecd.org/en/data/datasets/balanced-international-trade-in-services-batis.html
- SDMX (working on 3 December 2026):
  `https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_BATIS@DF_BATIS/.W.X.S.SI+SI2+SJ+SC+SD+SG+SK.A.USD_EXC.B?startPeriod=2015&endPeriod=2025&format=csvfile`
- What we store: exporter-to-world balanced exports (`ADJUSTMENT=B`),
  million USD (`UNIT_MULT=6`), 2015-2025, in
  `data/processed/batis_exporter_world.csv`.
- Bilateral cube: `data_pipeline/03b_batis_bilateral.py` pulls year by
  year into `data/processed/batis_bilateral.csv` (about 3.08 million
  rows, 2015-2025, seven EBOPS groups).

UNCTAD Stat services by EBOPS:
https://unctadstat.unctad.org/datacentre/

## 4. Token intensity by sector

- Eloundou, Manning, Mishkin, Rock, "GPTs are GPTs", Science 384(6702),
  2024. Occupation file: `data/raw/eloundou_occ_level.csv` from the
  `openai/GPTs-are-GPTs` replication. Science:
  https://doi.org/10.1126/science.adj0998
- Mapped to EBOPS in `data_pipeline/04_sector_beta.py`. Binary high/low
  is pre-declared. Eloundou `human_rating_beta` averages are a robustness
  weight. Output: `data/processed/sector_beta.csv`.
- Anthropic Economic Index: https://www.anthropic.com/economic-index
  Country and occupation usage, if released as a table, go in
  `data/raw/anthropic_index/`.
- O*NET task statements: https://www.onetcenter.org/database.html

## 5. Controls (not all automatic)

| Series | Source | Auto? |
| --- | --- | --- |
| GDP per capita, constant 2015 USD | World Bank NY.GDP.PCAP.KD | yes, if API up |
| GDP per capita, current USD | World Bank NY.GDP.PCAP.CD | saved pull, 16 December 2026 vintage |
| Wages | ILOSTAT | no, manual |
| Internet users | World Bank IT.NET.USER.ZS (ITU) | yes, if API up |
| EF English Proficiency Index | https://www.ef.com/wwen/epi/ | no, manual, check license |
| CEPII GeoDist | CEPII, click-through | no |
| Microsoft AI diffusion | Microsoft AI Economy Institute, if public | no |
| Anthropic country usage | Economic Index | no |

## What this repo has actually built

See `data/processed/COVERAGE.md`, written by the pipeline. That file is
the only coverage claim the paper is allowed to quote.
