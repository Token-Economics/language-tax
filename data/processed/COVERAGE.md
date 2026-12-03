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
The triple difference still needs the bilateral exporter-importer-sector-year
panel. Do not quote a regression coefficient until that panel is loaded and
data_pipeline/06_estimate.py has been run.

High-beta hypotheses (not scored): computer services SI2, other business
SJ, telecom/computer/info SI, personal/cultural SK (translation).
Low-beta placebos: transport SC, travel SD, financial SG.
