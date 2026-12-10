# 
# Setup Tool Requirements
#

TOOLS := $(patsubst %/,%,$(wildcard */))

all: python
	@if [ "$$VIRTUAL_ENV" != "$(CURDIR)/.venv" ]; then \
		. .venv/bin/activate || exit $$?; \
	fi; \
	for tool in $(TOOLS); do \
		if [ -f "$$tool/requirements.txt" ]; then \
			echo "Installing requirements for $$tool"; \
			python -m pip install -r "$$tool/requirements.txt" || exit $$?; \
		fi; \
	done

python:
	@if [ ! -d ".venv" ]; then \
		python3 -m venv .venv; \
	fi


nltk: python
	python3 -c "import nltk; nltk.download('popular'); nltk.download('stopwords'); nltk.download('punkt')"

spacy: python
	python3 -m spacy download en_core_web_sm

.PHONY: all python
