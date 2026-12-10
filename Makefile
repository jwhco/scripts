# 
# Setup Tool Requirements
#

REQUIREMENTS := $(wildcard */requirements.txt)
TOOLS := $(patsubst %/requirements.txt,%,$(REQUIREMENTS))

all: $(TOOLS)

$(filter-out MarkdownTools,$(TOOLS)):
	$(MAKE) python-requirements TOOL=$@

MarkdownTools: TOOL = MarkdownTools
MarkdownTools: python-requirements
	$(MAKE) nltk
	$(MAKE) spacy

TidyObsidian: nltk

python:
	@if [ ! -d ".venv" ]; then \
		python3 -m venv .venv; \
	fi

python-requirements: python
	@if [ -z "$(TOOL)" ] || [ ! -f "$(TOOL)/requirements.txt" ]; then \
		echo "Set TOOL to a directory containing requirements.txt" >&2; \
		exit 1; \
	fi; \
	if [ "$$VIRTUAL_ENV" != "$(CURDIR)/.venv" ]; then \
		. .venv/bin/activate || exit $$?; \
	fi; \
	python -m pip install -r "$(TOOL)/requirements.txt"

nltk: python
	@if [ "$$VIRTUAL_ENV" != "$(CURDIR)/.venv" ]; then \
		. .venv/bin/activate || exit $$?; \
	fi; \
	python -m pip install nltk && \
	python -c "import nltk; nltk.download('popular'); nltk.download('stopwords'); nltk.download('punkt')"

spacy: python
	@if [ "$$VIRTUAL_ENV" != "$(CURDIR)/.venv" ]; then \
		. .venv/bin/activate || exit $$?; \
	fi; \
	python -m pip install spacy && \
	python -m spacy download en_core_web_sm

.PHONY: all python python-requirements nltk spacy $(TOOLS)
