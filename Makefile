TEX := main.tex
PDF := main.pdf
REPORT_TEX := pds_sc_development_plan.tex
REPORT_PDF := pds_sc_development_plan.pdf
LATEXMK ?= latexmk
LATEXMK_FLAGS := -pdf -interaction=nonstopmode -halt-on-error
TOPOLOGY_INPUT_DIR := topology/systems
TOPOLOGY_OUTPUT_DIR := build/slow_controls_topology
TOPOLOGY_SITE_DIR := docs

.PHONY: all clean report topology topology-site vst-structure-graphs

all: $(PDF)

report: topology-site $(REPORT_PDF)

topology:
	python3 tools/sc_topology.py render-all --input-dir $(TOPOLOGY_INPUT_DIR) --output-dir $(TOPOLOGY_OUTPUT_DIR)

topology-site:
	python3 tools/sc_topology.py publish --input-dir $(TOPOLOGY_INPUT_DIR) --output-dir $(TOPOLOGY_SITE_DIR)

vst-structure-graphs:
	python3 tools/vst_structure_graphs.py

$(PDF): $(TEX)
	$(LATEXMK) $(LATEXMK_FLAGS) $(TEX)

$(REPORT_PDF): $(REPORT_TEX)
	$(LATEXMK) $(LATEXMK_FLAGS) $(REPORT_TEX)

clean:
	$(LATEXMK) -C $(TEX)
	$(LATEXMK) -C $(REPORT_TEX)
