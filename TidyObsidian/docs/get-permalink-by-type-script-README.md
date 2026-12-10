# get-permalink-by-type.py

Extract publication URLs from Markdown YAML front matter.

## Usage

```bash
python3 get-permalink-by-type.py /path/to/vault
python3 get-permalink-by-type.py /path/to/vault --yaml-type Post
python3 get-permalink-by-type.py /path/to/vault --channel ABR --catalog A1234B
python3 get-permalink-by-type.py /path/to/vault --all-url --url-only
```

- `--yaml-type`: match the YAML `type` value.
- `--channel`: match the YAML `channel` value.
- `--catalog`: match the YAML `catalog` value.
- `--all-url`: include HTTP(S) URLs found in matching document content and YAML metadata.
- `--url-only`: print unique URLs only.
- `--workers`: set the number of parallel readers.
- `--refresh`: rescan all Markdown files instead of reusing unchanged cache entries.

The script stores a CSV inventory at `.tidyobsidian/url-inventory.csv` in the vault root. Cached entries are reused until the Markdown file's modification time changes.
