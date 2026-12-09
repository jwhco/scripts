# 
# Setup Tool Requirements
#

TOOLS := $(patsubst %/,%,$(wildcard */))

all: python
	@for tool in $(TOOLS); do \
		if [ -f "$$tool/requirements.txt" ]; then \
			echo "Installing requirements for $$tool"; \
			.venv/bin/python -m pip install -r "$$tool/requirements.txt" || exit $$?; \
		fi; \
	done

python:
	@if [ ! -d ".venv" ]; then \
		python3 -m venv .venv; \
	fi

.PHONY: all python
