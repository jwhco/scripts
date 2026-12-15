#!/usr/bin/env python3
"""
Extract permalink and canonical URLs from Obsidian-style Markdown YAML front matter.

Usage:
  python3 get-permalink-by-type.py /path/to/vault
  python3 get-permalink-by-type.py --vault-root /path/to/vault
  python3 get-permalink-by-type.py /path/to/vault --yaml-type Post
  python3 get-permalink-by-type.py . --channel ABR --catalog A1234B
  python3 get-permalink-by-type.py . --all-url --url-only
"""

import argparse
import csv
import hashlib
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlunsplit

import pandas as pd
import yaml


CACHE_DIRNAME = ".tidyobsidian"
CACHE_FILENAME = "url-inventory.csv"
URL_PATTERN = re.compile(r"https?://[^\s<>\]}\)\"']+", re.IGNORECASE)
FRONT_MATTER_PATTERN = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)

CACHE_COLUMNS = [
    "file", "file_key", "file_created", "file_modified", "last_scan",
    "type", "channel", "catalog", "title", "source",
    "url", "domain", "slug", "utm_source", "utm_medium",
    "utm_campaign", "utm_content", "utm_term", "valid",
]


def parse_yaml_front_matter(text):
    match = FRONT_MATTER_PATTERN.match(text)
    if not match:
        return {}, text

    try:
        metadata = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return {}, text

    if not isinstance(metadata, dict):
        return {}, text

    body = text[match.end():]
    return metadata, body


def normalize_metadata_value(value):
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    if value is None:
        return ""
    return str(value)


def metadata_matches(metadata, yaml_type=None, channel=None, catalog=None):
    filters = (
        ("type", yaml_type),
        ("channel", channel),
        ("catalog", catalog),
    )
    for key, expected in filters:
        if expected is None:
            continue

        actual = metadata.get(key)
        values = actual if isinstance(actual, list) else [actual]
        if not any(expected.lower() == str(value).lower() for value in values if value is not None):
            return False
    return True


def clean_url(raw_url):
    return raw_url.rstrip(".,;:")


def standardize_url(raw_url):
    url = clean_url(str(raw_url).strip())
    if not url:
        return None

    parsed = urlsplit(url)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None

    scheme = parsed.scheme.lower()
    hostname = parsed.hostname.lower() if parsed.hostname else parsed.netloc.lower()
    if parsed.port:
        netloc = f"{hostname}:{parsed.port}"
    else:
        netloc = hostname

    path = parsed.path or ""
    if path != "/":
        path = path.rstrip("/")

    return urlunsplit((scheme, netloc, path, parsed.query, ""))


def extract_url_parts(url):
    parsed = urlsplit(url)
    path_parts = [part for part in parsed.path.split("/") if part]
    slug = path_parts[-1] if path_parts else ""
    query = parse_qs(parsed.query, keep_blank_values=True)

    return {
        "domain": parsed.netloc.lower(),
        "slug": slug,
        "utm_source": ",".join(query.get("utm_source", [])),
        "utm_medium": ",".join(query.get("utm_medium", [])),
        "utm_campaign": ",".join(query.get("utm_campaign", [])),
        "utm_content": ",".join(query.get("utm_content", [])),
        "utm_term": ",".join(query.get("utm_term", [])),
    }


def read_markdown(path):
    try:
        stat = path.stat()
        text = path.read_text(encoding="utf-8")
        return path, text, stat
    except (OSError, UnicodeDecodeError):
        return path, None, None


def find_markdown_files(root):
    for directory, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name for name in dirnames
            if not name.startswith(".")
        )
        for filename in sorted(filenames):
            if filename.startswith(".") or not filename.lower().endswith(".md"):
                continue
            yield Path(directory) / filename


def iso_timestamp(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


def filename_key(filename):
    return hashlib.sha256(str(filename).encode("utf-8")).hexdigest()


def scan_file(path_text_stat, filters, all_urls, root):
    path, text, stat = path_text_stat
    if text is None:
        return []

    metadata, body = parse_yaml_front_matter(text)
    if not metadata_matches(metadata, *filters):
        return []

    try:
        relative_path = path.relative_to(root).as_posix()
    except ValueError:
        relative_path = str(path)

    if all_urls:
        raw_urls = URL_PATTERN.findall(body)
        for key in ("permalink", "canonical"):
            value = metadata.get(key)
            values = value if isinstance(value, list) else [value]
            raw_urls.extend(str(item) for item in values if item)
        source = "all"
    else:
        raw_urls = []
        for key in ("permalink", "canonical"):
            value = metadata.get(key)
            values = value if isinstance(value, list) else [value]
            for item in values:
                if item:
                    raw_urls.append(str(item))
        source = "yaml"

    created = iso_timestamp(stat.st_ctime)
    modified = iso_timestamp(stat.st_mtime)
    last_scan = iso_timestamp(datetime.now(timezone.utc).timestamp())
    records = []
    seen = set()

    for raw_url in raw_urls:
        url = standardize_url(raw_url)
        if not url or url in seen:
            continue
        seen.add(url)
        parts = extract_url_parts(url)
        records.append({
            "file": relative_path,
            "file_key": filename_key(relative_path),
            "file_created": created,
            "file_modified": modified,
            "last_scan": last_scan,
            "type": normalize_metadata_value(metadata.get("type")),
            "channel": normalize_metadata_value(metadata.get("channel")),
            "catalog": normalize_metadata_value(metadata.get("catalog")),
            "title": normalize_metadata_value(metadata.get("title")),
            "source": source,
            "url": url,
            "domain": parts["domain"],
            "slug": parts["slug"],
            "utm_source": parts["utm_source"],
            "utm_medium": parts["utm_medium"],
            "utm_campaign": parts["utm_campaign"],
            "utm_content": parts["utm_content"],
            "utm_term": parts["utm_term"],
            "valid": True,
        })
    return records


def load_cache(cache_path):
    if not cache_path.is_file():
        frame = pd.DataFrame(columns=CACHE_COLUMNS)
        return frame.set_index("file_key", drop=False)
    try:
        frame = pd.read_csv(cache_path)
        for column in CACHE_COLUMNS:
            if column not in frame.columns:
                frame[column] = ""
        frame = frame[CACHE_COLUMNS]
        frame["file_key"] = frame["file"].map(filename_key)
        return frame.set_index("file_key", drop=False)
    except (OSError, pd.errors.ParserError, csv.Error):
        frame = pd.DataFrame(columns=CACHE_COLUMNS)
        return frame.set_index("file_key", drop=False)


def cached_file_rows(cache, relative_path, source, modified):
    try:
        cached = cache.loc[filename_key(relative_path)]
    except KeyError:
        return cache.iloc[0:0]

    if isinstance(cached, pd.Series):
        cached = cached.to_frame().T
    cached = cached[cached["source"] == source]
    if cached.empty or set(cached["file_modified"].dropna()) != {modified}:
        return cache.iloc[0:0]
    return cached


def save_cache(frame, cache_path):
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(cache_path, index=False, columns=CACHE_COLUMNS)


def resolve_vault_root(directory=None):
    """Resolve the vault root from an explicit path or the current working directory."""
    if directory:
        return Path(directory).expanduser().resolve()

    configured_root = os.environ.get("OBSIDIAN_VAULT")
    if configured_root:
        return Path(configured_root).expanduser().resolve()

    current = Path.cwd().resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".obsidian").is_dir():
            return candidate
    return current


def build_inventory(root, yaml_type=None, channel=None, catalog=None, all_urls=False,
                    workers=None, refresh=False, limit=None):
    root = root.resolve()
    if limit == 0:
        return pd.DataFrame(columns=CACHE_COLUMNS)

    cache_path = root / CACHE_DIRNAME / CACHE_FILENAME
    cache = load_cache(cache_path)

    files = find_markdown_files(root)
    records = []
    changed_paths = set()

    if limit is not None:
        for path in files:
            if len(records) >= limit:
                break

            path_text_stat = read_markdown(path)
            path, text, stat = path_text_stat
            if text is None or stat is None:
                continue

            modified = iso_timestamp(stat.st_mtime)
            try:
                relative_path = path.relative_to(root).as_posix()
            except ValueError:
                relative_path = str(path)

            batch = None
            if not refresh and not cache.empty:
                required_source = "all" if all_urls else "yaml"
                cached = cached_file_rows(cache, relative_path, required_source, modified)
                if not cached.empty:
                    batch = apply_filters(cached, yaml_type, channel, catalog).to_dict("records")

            if batch is None:
                batch = scan_file(
                    path_text_stat,
                    (yaml_type, channel, catalog),
                    all_urls,
                    root,
                )
            records.extend(batch[:limit - len(records)])
    else:
        for path_text_stat in (
            read_markdown(path) for path in files
        ):
            path, text, stat = path_text_stat
            if text is None or stat is None:
                continue

            modified = iso_timestamp(stat.st_mtime)
            try:
                relative_path = path.relative_to(root).as_posix()
            except ValueError:
                relative_path = str(path)

            if not refresh and not cache.empty:
                required_source = "all" if all_urls else "yaml"
                cached = cached_file_rows(cache, relative_path, required_source, modified)
                if not cached.empty:
                    records.extend(cached.to_dict("records"))
                    continue
            changed_paths.add(path)

        if changed_paths:
            inputs = [read_markdown(path) for path in sorted(changed_paths)]
            if workers and workers > 1:
                with ThreadPoolExecutor(max_workers=workers) as executor:
                    batches = executor.map(
                        scan_file,
                        inputs,
                        [(yaml_type, channel, catalog)] * len(inputs),
                        [all_urls] * len(inputs),
                        [root] * len(inputs),
                    )
                    for batch in batches:
                        records.extend(batch)
            else:
                for item in inputs:
                    records.extend(scan_file(item, (yaml_type, channel, catalog), all_urls, root))

    if records:
        frame = pd.DataFrame(records)
        for column in CACHE_COLUMNS:
            if column not in frame.columns:
                frame[column] = ""
        frame = frame[CACHE_COLUMNS].drop_duplicates(
            subset=["file", "url"], keep="last"
        ).reset_index(drop=True)
    else:
        frame = pd.DataFrame(columns=CACHE_COLUMNS)

    if limit is None:
        save_cache(frame, cache_path)
    return frame


def apply_filters(frame, yaml_type=None, channel=None, catalog=None):
    if frame.empty:
        return frame

    def matches(row_value, expected):
        if expected is None:
            return True
        if pd.isna(row_value):
            return False
        values = [item.strip() for item in str(row_value).split(",")]
        return expected.lower() in [value.lower() for value in values]

    mask = pd.Series(True, index=frame.index)
    for column, expected in (
        ("type", yaml_type),
        ("channel", channel),
        ("catalog", catalog),
    ):
        if expected is not None:
            mask &= frame[column].map(lambda value, e=expected: matches(value, e))
    return frame[mask].reset_index(drop=True)


def print_report(frame, columns=None):
    if frame.empty:
        return

    if columns:
        print(frame.to_string(index=False, columns=columns))
    else:
        for url in frame["url"].dropna().drop_duplicates().sort_values():
            print(url)


def main():
    parser = argparse.ArgumentParser(
        description="Extract permalink and canonical URLs from Markdown YAML front matter."
    )
    parser.add_argument("directory", nargs="?", default=".",
                        help="Obsidian vault or Markdown repository (default: current directory)")
    parser.add_argument("--vault-root",
                        help="Obsidian vault root (overrides positional directory and environment)")
    parser.add_argument("--yaml-type", help="Filter by YAML type")
    parser.add_argument("--channel", help="Filter by YAML channel")
    parser.add_argument("--catalog", help="Filter by YAML catalog")
    parser.add_argument("--all-url", action="store_true",
                        help="Extract all HTTP(S) URLs from matching documents")
    parser.add_argument("--url-only", action="store_true",
                        help="Compatibility flag; URL-only output is the default")
    parser.add_argument("--columns",
                        help="Comma-separated cache fields to print instead of URLs")
    parser.add_argument("--workers", type=int, default=4,
                        help="Maximum parallel file readers (default: 4)")
    parser.add_argument("--refresh", action="store_true",
                        help="Ignore cached rows and rescan changed or unchanged files")
    parser.add_argument("--limit", type=int,
                        help="Return at most this many URL records and stop scanning early")
    args = parser.parse_args()

    directory = args.vault_root or (args.directory if args.directory != "." else None)
    root = resolve_vault_root(directory)
    if not root.is_dir():
        parser.error(f"vault root not found: {root}")
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be zero or greater")
    columns = None
    if args.columns is not None:
        columns = [column.strip() for column in args.columns.split(",")]
        invalid_columns = [column for column in columns if column not in CACHE_COLUMNS]
        if not columns or any(not column for column in columns) or invalid_columns:
            parser.error(
                f"--columns must be a comma-separated list of cache fields: {', '.join(CACHE_COLUMNS)}"
            )

    frame = build_inventory(
        root,
        yaml_type=args.yaml_type,
        channel=args.channel,
        catalog=args.catalog,
        all_urls=args.all_url,
        workers=args.workers,
        refresh=args.refresh,
        limit=args.limit,
    )
    frame = apply_filters(frame, args.yaml_type, args.channel, args.catalog)
    print_report(frame, columns)


if __name__ == "__main__":
    main()
