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

.PHONY: all python
