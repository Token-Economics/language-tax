.PHONY: venv kappa countries trade coverage estimate paper all clean

PY ?= python3
VENV = .venv
BIN = $(VENV)/bin
export PATH := $(HOME)/.local/bin:$(PATH)

venv:
	@test -x $(BIN)/python || $(PY) -m venv $(VENV)
	$(BIN)/pip install -q -r requirements.txt

kappa: venv
	$(BIN)/python data_pipeline/01_flores_kappa.py

countries: kappa
	$(BIN)/python data_pipeline/02_country_language.py

trade: venv
	$(BIN)/python data_pipeline/03_services_trade.py

bilateral: venv
	$(BIN)/python data_pipeline/03b_batis_bilateral.py

beta: venv
	$(BIN)/python data_pipeline/04_sector_beta.py

descriptive: countries trade
	$(BIN)/python data_pipeline/05_descriptive.py

coverage: descriptive

estimate: venv
	$(BIN)/python data_pipeline/06_estimate.py

extra: venv
	$(BIN)/python data_pipeline/07_extra_tables.py

paper:
	@mkdir -p paper/generated && cp -f generated/*.tex paper/generated/
	@cd paper && \
	if command -v tectonic > /dev/null 2>&1; then \
		tectonic --keep-intermediates --keep-logs main.tex; \
	elif command -v latexmk > /dev/null 2>&1; then \
		latexmk -pdf -interaction=nonstopmode main.tex; \
	else \
		docker run --rm -v "$$PWD":/workdir -w /workdir texlive/texlive:latest \
			latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex; \
	fi
	@test -f paper/main.pdf && cp -f paper/main.pdf language-tax.pdf

all: coverage estimate extra paper

clean:
	rm -f paper/main.aux paper/main.bbl paper/main.blg paper/main.log
	rm -f paper/main.out paper/main.toc paper/main.fls paper/main.fdb_latexmk
	rm -f language-tax.pdf
