# Get Permalinks By Type in Repository

## Purpose

- Find `permalink` and `canonical` from YAML front matter in markdown files, print them to the screen. Validate those URLs for completeness. 


## Issues

## Requirements

- Load all the URLs up into memory using `pandas`, then standardize, dedup, and validate before printing. A column for domain, slug, and break out any Google Analytics UTM details. 
- Be able to find URLs in Obsidian vault markdown notes YAML front matter for specific `channel` no matter the type of document. This extraction could have command line `--channel ABR` or `--catalog A1234B` or any combination. 
  - Related to Podcast Syndcation Auditing, #48 Issue.

- Extract from the Obsidian repo third-party links referenced from content, as `permalink` or `canonical` in YAML front matter.

- When possible read files in parallel, filter early to determine if there is a YAML front matter match, then load into a `pandas` dataframe. Use multiple processors if available. 
  - When building out the table, write the table first, then sort out printing as a seperate function. Always capture in the table details from possible arguments as columns when extracted from the files.
  - Cache somewhere this table to minimize file reads. This would allow a last modified date check before reading the file. Capture file creation and modification dates, as well as last scan.
  - Load the cache when the script starts. Place in the root of the Obsidian repository (you'll see a `.obsidian` configuration folder) under name `.tidyobsidian` to be recalled later.

- Optimize for very large notes vaults. Try not to read the same files all the time and be able to query off cached details. Store cache in plain text so it can be used as a datasource for other tools.
  - Use CSV or something that can be analyzed in VsCode Data Wrangler. The goal is to make the cache useful for other tools.

- Have an option to extract any and all URLs from the Obsidian Vault by `http.*://` in a string. This is not a default option. Needs to be requested with `--all-url` yet still bound by `channel`, `catalog`, or document `type` parameters.

## Usage

Get a list of all the `permalink` URLs from an Obsidian repository.

```bash
cd $OBSIDIAN_VAULT
python3 get-permalink-by-type.md --yaml-type discussion 
```

Where:
- `--yaml-type` shows documents with `type:` YAML front matter matching token.
- `--channel` checks only YAML front matter `channel:` value match.
- `--catalog` checks only YAML front matter `catalog: ` value match.

Only markdown with `type: Discussion` will be searched in YAML front matter only for `permalink` and `conanical` then display to screen. 



```bash
python3 get-permalink-by-type.py /path/to/vault
python3 get-permalink-by-type.py /path/to/vault --yaml-type Podcast
python3 get-permalink-by-type.py /path/to/vault --channel ABR --catalog A1234B
python3 get-permalink-by-type.py /path/to/vault --all-url
python3 get-permalink-by-type.py /path/to/vault --limit 100
python3 get-permalink-by-type.py /path/to/vault --columns url,domain,source
python3 get-permalink-by-type.py --vault-root /path/to/vault
```

When run without `--vault-root` or a positional directory, the script uses
`OBSIDIAN_VAULT` if set. Otherwise it starts at the current working directory
and searches upward for the nearest directory containing `.obsidian`.

- `--yaml-type`: match the YAML `type` value.
- `--channel`: match the YAML `channel` value.
- `--catalog`: match the YAML `catalog` value.
- `--all-url`: include HTTP(S) URLs found in matching document content and YAML metadata.
- Default output is a sorted list of unique URLs, one per line.
- `--columns`: print the selected comma-separated cache fields instead of the default URL list, for example `--columns url,domain,source`.
- `--url-only`: compatibility flag; URL-only output is already the default.
- `--workers`: set the number of parallel readers.
- `--refresh`: rescan all Markdown files instead of reusing unchanged cache entries.
- `--limit`: return at most the specified number of URL records and stop scanning once that many matching records are found. Limited runs do not update the cache, to avoid replacing the complete inventory with partial results.

The script stores a CSV inventory at `.tidyobsidian/url-inventory.csv` in the vault root. Each row includes a SHA-256 `file_key` generated from the vault-relative file path, allowing cached rows to be looked up by file while preserving the readable `file` path. Cached entries are reused until the Markdown file's modification time changes. Existing cache files without `file_key` are upgraded when loaded.



## User Story

- User wants to inventory all URLs related to published work for `type: Post` on `channel: ABR` to feed report to link checker.
  - Run the script against an Obsidian vault to produce a plain text list of URLs.
  

- User is checking on podcast syndication to determine completeness of contextual mapping. `python3 TidyObsidian/get-permalink-by-type.py --yaml-type Syndication --workers 4`
  - Updates the cache index, before doing a promotion. 
  - Use the `--workers` tag to make it go faster.


  
> Copyright 2026 [JWH Consolidated LLC](https://www.jwhco.com/?utm_source=repository&utm_medium=github.com&utm_content=permalink-by-type) All rights reserved.

/EOF/
