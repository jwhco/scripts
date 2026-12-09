# 
# Setup Tool Requirements
#

all: python MarkdownTools PodcastHelper Text2Markdown

python: 
	@if [ ! -d ".venv" ]; then \
		python3 -m venv .venv ; \
	fi

MarkdownTools: python
	python3 -m pip install -r MarkdownTools/requirements.txt 

.PHONY: all python 
