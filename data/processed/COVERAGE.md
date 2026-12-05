# Coverage (written by the pipeline, 3 December 2026)

## Language tax
- Languages with kappa: 40
- Countries with a CLDR-weighted kappa: 244

## Services trade

### OECD-WTO BaTIS
BaTIS exporter-to-world (balanced, USD_EXC, ADJUSTMENT=B): 15400 observations, 200 exporters, 2015-2025, EBOPS SC=Transport, SD=Travel, SG=Financial services, SI=Telecom, computer, and information, SI2=Computer services, SJ=Other business services, SK=Personal, cultural, and recreational. UNIT_MULT=6 (values in million USD). This is not the bilateral gravity sample.

### World Bank WDI (country-year totals)
WDI TX.VAL.SERV.CD.WT (Commercial service exports, current USD (BPM6)): 2286 observations, 234 countries, 2015-2024
WDI BX.GSR.CCIS.CD (ICT service exports, current USD): 2222 observations, 229 countries, 2015-2024
WDI NY.GDP.PCAP.KD (GDP per capita, constant 2015 USD): 2553 observations, 256 countries, 2015-2024
WDI IT.NET.USER.ZS (Individuals using the Internet, percent of population): 2204 observations, 236 countries, 2015-2024

## Gravity sample status

BaTIS exporter-to-world by EBOPS is in data/processed/batis_exporter_world.csv.
Bilateral cube is in data/processed/batis_bilateral.csv after 03b_batis_bilateral.py.
Coefficients live in generated/estimate_macros.tex after 06_estimate.py.
Do not invent a coefficient if that file is missing.

High-beta binary: computer services SI2, other business SJ,
telecom/computer/info SI, personal/cultural SK.
Low-beta placebos: transport SC, travel SD, financial SG.
Eloundou occupation weights: data/processed/sector_beta.csv.

## Estimates (06_estimate.py, 4 December 2026)

World PPML: -0.044 (se 0.052), n=15,015, 195 exporters, 7 sectors, 2015--2025.
World OLS: 0.080 (se 0.048). Drop IN/PH: -0.075 (se 0.063). Eloundou: -0.213 (se 0.162).
Bilateral 2-way PPML (census kappa_i): -0.301 (se 0.608), n=2,912,910.
Bilateral 3-way OLS: 0.094 (se 0.042).
Destination kappa_ij 2-way PPML: -0.535 (se 0.087), n=2,912,910.
Destination kappa_ij 3-way OLS: 0.035 (se 0.005).
Three-way PPML with pair-sector FE does not converge.
