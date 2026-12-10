# Installation Guide for Markdown Tools

## Environment

From the repository root, use Make to create the shared virtual environment,
install requirements, and download the NLTK data and spaCy model:

```bash
make MarkdownTools
```

To install requirements for another tool, use its directory name as the target
(for example, `make TidyObsidian`). Run `make all` to process every tool with a
`requirements.txt` file.

Alternatively, install manually:

1. Setup the Python3 virtual environment,
2. Install required Python3 modules,

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r MarkdownTools/requirements.txt
```

3. Open a Juyper in VsCode to run,
   1. Correct any errors in execution,
      1. Change Kernels to Pythong Virtual Environment,
   2. Make corrections in `requirements.txt`
   3. Check running in right environment,
4. FINISH

## Execution

- Make sure you are point at the right markdown corpus,


/EOF/