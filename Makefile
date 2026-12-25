.PHONY: venv kappa countries trade coverage estimate extra incidence paper arxiv all clean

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

incidence:
	$(PY) data_pipeline/08_incidence.py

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

arxiv: paper
	@test -f paper/main.bbl || { echo "paper/main.bbl missing; arXiv needs the compiled bibliography."; exit 1; }
	@rm -rf dist/arxiv-src arxiv.zip
	@mkdir -p dist/arxiv-src/generated dist/arxiv-src/tables dist/arxiv-src/figures
	@cp paper/main.tex paper/main.bbl paper/references.bib paper/acmart.cls paper/ACM-Reference-Format.bst dist/arxiv-src/
	@cp paper/generated/kappa_macros.tex paper/generated/incidence_macros.tex dist/arxiv-src/generated/
	@cp paper/tables/table_kappa.tex paper/tables/table_script.tex paper/tables/table_bill.tex paper/tables/table_incidence.tex paper/tables/table_tokcorr.tex dist/arxiv-src/tables/
	@cp paper/figures/fig_kappa.pdf dist/arxiv-src/figures/
	@printf '%s\n' \
	  '{' \
	  '  "process": { "compiler": "pdflatex" },' \
	  '  "sources": [' \
	  '    { "filename": "main.tex", "usage": "toplevel" }' \
	  '  ]' \
	  '}' \
	  > dist/arxiv-src/00README.json
	@printf '%s\n' \
	  'arXiv source bundle for:' \
	  '  The Language Tax: What a Token Costs in Each Language' \
	  '' \
	  'Primary category: econ.GN. Cross-list: cs.CL.' \
	  'Primary file: main.tex (pdflatex; see 00README.json)' \
	  'Bibliography: main.bbl (required; the name must match main.tex)' \
	  'Document class: acmart sigconf, nonacm. This upload is a' \
	  'preprint. It is not a conference submission.' \
	  'Upload the full zip. Stripping main.bbl yields undefined citations.' \
	  > dist/arxiv-src/00README.txt
	@cd dist/arxiv-src && zip -9 -r ../../arxiv.zip .
	@unzip -l arxiv.zip | tail -n 20
	@ls -lh arxiv.zip language-tax.pdf

all: coverage estimate extra incidence paper arxiv

clean:
	rm -f paper/main.aux paper/main.bbl paper/main.blg paper/main.log
	rm -f paper/main.out paper/main.toc paper/main.fls paper/main.fdb_latexmk
	rm -f language-tax.pdf
