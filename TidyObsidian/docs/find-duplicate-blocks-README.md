---
script: find-duplicate-blocks.py
author: Justin Hitt
status: Draft
---

# Find Duplicate Blocks

## Summary

Find exact duplicate Markdown files and duplicate or near-duplicate text blocks across a Git repository. The script reports candidate matches for a person to review; it does not change files.

This document is a lightweight requirements brief. It records the business need, scope, current behavior, and candidate improvements without treating unvalidated ideas as commitments.

## Business Need

Large Markdown repositories can accumulate repeated or nearly repeated content. Finding it manually is time-consuming. The tool helps maintainers locate candidates so they can decide what, if anything, to clean up.

Reducing duplicate content conserves disk space, improves accuracy, prevents over weighting of concepts in clustering.

## Users and Value

- **Repository maintainers** use the report to find and review repeated content.
- **Vault owners** use the scan to support repository quality and cleanup.
- **Operators** run scans on workstations or other compute environments and need clear feedback about progress and failures.
- **Portfolio reviewers** can use the project to understand its objectives, requirements, trade-offs, and development decisions.

## Scope

The current tool:

- Scans Git-tracked `.md` and `.markdown` files.
- Finds exact duplicates based on filtered file content.
- Compares overlapping five-line blocks for duplicate and near-duplicate content.
- Reports candidate matches and their file locations.
- Reads files without changing them.

It does not automatically edit, merge, or delete content. Untracked files, other file formats, and automatic cleanup are out of scope.

## Requirements

### Business requirements

- **BR-1:** Help repository maintainers locate duplicate Markdown content.
- **BR-2:** Make reported matches actionable by showing the relevant content and file locations.
- **BR-3:** Support repeatable scans without changing repository content.

### User and solution requirements

- Discover Markdown files tracked by Git.
- Identify exact duplicates and candidate near-duplicate blocks across files.
- Exclude YAML front matter, empty lines, headings beginning with `##`, and lines shorter than the configured threshold.
- Allow users to remove wikilinks from comparison with `--ignore-wikilink`.
- Print whole-file matches, block matches, and file/line locations.
- Warn when a file cannot be read and continue scanning.
- Use available CPU resources for parallel file reading and block extraction.

## Current Use

Run from the repository root:

```bash
python3 TidyObsidian/find-duplicate-blocks.py --ignore-wikilink --ignore-short-lines 20
```

Options:

- `--ignore-wikilink` removes `[[wikilinks]]` before comparing lines.
- `--ignore-short-lines <n>` sets the minimum line length; the default is 20 characters.

## Current Behavior and Rules

- File discovery uses `git ls-files`; only tracked Markdown files are scanned.
- YAML front matter is skipped when it begins with `---`.
- Lines beginning with `##`, blank lines, and lines shorter than the configured threshold are skipped.
- Exact whole-file matches use a SHA-256 hash of the filtered content.
- Block comparisons use five-line blocks and a 90% Jaccard similarity threshold.
- English stop words are excluded when selecting block signature tokens.
- Whole-file duplicate groups are reported before block-level results.
- Results are printed to the console. The operator reviews findings and decides what action to take.

## Measures of Success

The tool is useful when it reliably finds relevant candidates, gives maintainers enough location information to review them, and completes on the repositories they care about.

Performance targets, acceptable false-positive rates, and supported repository sizes have not yet been established. These should be measured against representative repositories before being treated as acceptance targets.

## Assumptions and Constraints

- The scan runs inside a Git working tree and the operator can read its files.
- Python, Git, and the script's required dependencies are installed.
- Similarity results are candidates, not proof that content should be removed.
- Runtime and memory usage depend on repository size and content.
- The current implementation does not provide incremental caching, a result limit, or a report file.

## Risks and Open Questions

- Large repositories may use substantial CPU and memory or take a long time to scan.
- Similarity matching can produce false positives; acceptable rates are unknown.
- Progress is limited, so a long scan may appear idle.
- Should scans include untracked files?
- What repository size and runtime should be supported?
- What result format, progress display, and exit-code behavior would best support interactive and automated use?
- Should caching or incremental scans be prioritized?

## Candidate Improvements

These are ideas for evaluation, not approved requirements:

- Show progress through scanning and comparison.
- Limit the number of reported matches.
- Write reports to a file or support quiet operation.
- Define useful exit codes for automation.
- Add caching or incremental processing.
- Benchmark runtime and memory against representative repositories.

## Acceptance Checks

Before calling a change complete, verify the relevant behavior with representative Markdown fixtures:

- Exact duplicate files are grouped.
- Matching blocks in different files are reported with locations.
- Near-duplicate matching follows the configured similarity rule.
- Front matter, headings, short lines, and optional wikilink filtering behave as described.
- Unreadable files produce a warning without aborting the scan.
- The script does not modify scanned files.

For each enhancement, add a focused test or documented manual check and record any unresolved trade-offs.

## Change Notes

Keep this brief focused on user needs, behavior, constraints, and decisions. Put detailed implementation design in code comments or a separate specification only when it is needed. Update this document when user-visible behavior or agreed requirements change.

/EOF/
