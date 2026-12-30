---
script: find-duplicate-blocks.py
author: Justin Hitt
---


# Find Duplicate Blocks

## Purpose

- Identify blocks of duplicate text across an entire directory tree.
- Script works very well with any directory full of Markdown. Any file based note-taking.
- Find thin content. Files that are pretty much empty will show up as duplicate.

## Usage

Go to working directly. Call script by full path.

```bash
python3 TidyObsidian/find-duplicate-blocks.py --ignore-wikilink --ignore-short-lines 20
```

Wait for report. Script will use as much processor as possible to finish quickly.

- When a duplicate is found, search for it globally in your note-taking applications. Address on case-by-case basis.
- Understand it is possible there are false positive matches. Unable to avoid when working with large files.


## Issues

- Will need a way to save a cache or incrementally work. With a large repo, it's drawing up many files and takes a long time even on a good machine.
- It's hard to tell if the script is running. Using a debugger it is running, however, there are no command line indicators that something started or is happening.
- Script grinds out a lot of CPU and memory. Need a more incremental way of processing. Maybe read blocks into blocks on disk, then come back and compare. There are 38K files in this Obsidian vault. That's too many.
- Make more command line friendly. Return any non-zero number of duplicate blocks. Have a `--silent` mode which writes the output to a local file in the root directory.
- It looks like the script does scanning, then checking, and only shows output after all the blocks are checked. It needs to show output as it is checking.
    - For later to add a limit in the number of finds, the reporting of finds needs to be done as the checks go on.
    - Don't wait till the scanning is done to start showing some results.
- The checking of files seems to be in parallel, however, the block checking is not in parallel or using multiple processors.
    - Check larger blocks of hash. Check four or eight at a time. Sort through everything to check fasster.

## Requirements

- There are certain files that will be exact duplicates. That includes files in similar root directories, one of which contains the word "Manuscript", or located in an "Export" directory. Skip over duplicates found in "Templates" too.
- Determine which blocks in Markdown files are duplicate. Run through whole files first, then if desired run through individual files. When checking a whole file, a checksum is good enough.
- Report of possible duplicate files, or percent duplicate. Report with "=== Similar files: %% match ===" then list of markdown files. That's enough for an operator to search on strings to find files.
- Ignores headers `##` and `##` because those are likely to be similar in note-taking templates.
- Completely ignore YAML front matter materials. Metadata contained is highly likely to be duplicate across many files.
- Use of parallel scanning with multiprocessing. For file reading, filtering, hashing, and block extraction.
- Near-duplicate whole-file detection (e.g., 90% simliar entire files.)
- Token-based Jaccard similarity for fast near-duplicate detection.
- Reduce lines that include wikilink, option to ignore wikilink all together.
- A `--limit-results <n>` option, list "whole-file duplicates" then quite after result count. This way I'm comparing flew blocks. Have a default being all blocks, with limis being {500, 1K, 10K, 1M} type format.
    - The rational is you've got to fix what it finds. So if the script runs, finds the first 100, then you can fix the first 100 and run it again. Not wait for it to run 78K hashes.
    - It still may need to hash the entire site before it does a certain number of checks. Limit the length of results presented because the represents work to do.

- Because the Obsidian vault is in a Git repo, use the Git local metadata to find files faster. Avoid heavy disk reads until looking at file context.

- Use stop words to skip tokenization of low value text. Overall reducing the number of tokens to compare.


/EOF/
