# Coverage (written by the pipeline, 2 December 2026)

## Language tax
- Languages with kappa: 40
- Countries with a CLDR-weighted kappa: 244

## Services trade

### OECD / BaTIS
OECD probe https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_TIS@DF_TIS/all?startPeriod=2015&endPeriod=2024&format=jsondata -> HTTP 404
OECD probe https://stats.oecd.org/SDMX-JSON/data/BATIS/all/all -> HTTP 404
BaTIS was not downloaded. Manual step: OECD Data Explorer, Balanced International Trade in Services, EBOPS 2010, 2015 onward, save as data/raw/batis.csv.

### World Bank WDI (coverage check, not the gravity sample)
WDI TX.VAL.SERV.CD.WT (Commercial service exports, current USD (BPM6)): 2286 observations, 234 countries, 2015-2024
WDI BX.GSR.CCIS.CD (ICT service exports, current USD): 2222 observations, 229 countries, 2015-2024
WDI NY.GDP.PCAP.KD (GDP per capita, constant 2015 USD): 2553 observations, 256 countries, 2015-2024
WDI IT.NET.USER.ZS (Individuals using the Internet, percent of population): 2204 observations, 236 countries, 2015-2024

## Gravity sample status

The main specification needs bilateral exporter-importer-sector-year
exports at EBOPS 2010. That panel is **not** in this repository yet.
WDI ICT service exports are a country-year total. They cannot identify
a kappa x beta x Post triple difference.

Sectors that the paper will treat as high-beta once BaTIS is in:
computer services (EBOPS SI3 / SI21), other business services
(professional, BPO), telecommunications, and personal/cultural
services that include translation. Low-beta placebos: transport,
travel, construction, insurance, financial services.

Do not quote a regression coefficient until `data/raw/batis.csv`
exists and `data_pipeline/06_estimate.py` has been run.
