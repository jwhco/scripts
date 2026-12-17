#!/usr/bin/env python3
"""
Discover MP4 files longer than a threshold and create sidecar markdown files.

Usage: 

    python3 discover.py --media-root /path/to/media --min-duration 600 --limit 100

This script requires `ffprobe` (from ffmpeg) on PATH to measure durations.
"""

from __future__ import annotations

import argparse
import csv
import os
import shlex
import subprocess
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

CACHE_FIELDS = ['path', 'minutes', 'sidecar', 'cacheupdate']


def ffprobe_duration(path: Path) -> Optional[int]:
    try:
        res = subprocess.run([
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ], capture_output=True, text=True, check=False)
        out = res.stdout.strip()
        if not out:
            return 0
        # round to nearest second
        return int(round(float(out)))
    except FileNotFoundError:
        raise RuntimeError("ffprobe not found; please install ffmpeg and ensure ffprobe is on PATH")


def strip_leading_front_matter(text: str) -> str:
    # If the file begins with a YAML front matter block (--- newline ... --- newline), remove it.
    lines = text.splitlines(True)
    i = 0
    # skip optional BOM or blank lines until first non-empty
    if i < len(lines) and lines[i].lstrip().startswith('\ufeff'):
        lines[i] = lines[i].lstrip('\ufeff')
    if i < len(lines) and lines[i].strip() == '---':
        # find closing --- on its own line
        i += 1
        while i < len(lines) and lines[i].strip() != '---':
            i += 1
        # skip the closing --- if present
        if i < len(lines) and lines[i].strip() == '---':
            i += 1
            # skip a single following blank line
            if i < len(lines) and lines[i].strip() == '':
                i += 1
            return ''.join(lines[i:])
    return ''.join(lines)


def write_sidecar(sidecar_path: Path, rel_media: str, duration: int):
    sidecar_path.parent.mkdir(parents=True, exist_ok=True)
    if sidecar_path.exists():
        # Read existing content and remove leading front matter (first block only)
        old = sidecar_path.read_text(encoding="utf-8", errors="ignore")
        body = strip_leading_front_matter(old)
    else:
        body = ""

    # Convert duration to HH:mm:ss format
    duration_human_readable = str(timedelta(seconds=duration))

    header = f"---\nfilename: \"{rel_media}\"\nduration: {duration_human_readable}\n---\n\n"
    sidecar_path.write_text(header + body, encoding="utf-8")


def update_cache_index(media_root: Path, index_file: Path) -> int:
    """Reconcile cache entries with existing media and sidecar files."""
    if not index_file.is_file():
        print(f"Index file not found: {index_file}")
        return 2

    with index_file.open('r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        if not fieldnames or not {'path', 'minutes', 'sidecar'}.issubset(fieldnames):
            print("Index file must contain path, minutes, and sidecar columns.")
            return 1
        cached_rows = list(reader)

    if 'cacheupdate' not in fieldnames:
        fieldnames.append('cacheupdate')

    cacheupdate = date.today().isoformat()
    valid_rows = []
    sidecars_to_create = []
    removed_count = 0

    for row in cached_rows:
        media_path = Path(row['path'])
        if not media_path.is_absolute():
            media_path = media_root / media_path
        if not media_path.is_file():
            print(f"Removing missing media reference from cache: {media_path}")
            removed_count += 1
            continue

        sidecar_reference = row.get('sidecar') or str(
            Path(row['path']).with_suffix('.md')
        )
        sidecar_path = Path(sidecar_reference)
        if not sidecar_path.is_absolute():
            sidecar_path = media_root / sidecar_path

        if not sidecar_path.is_file():
            try:
                duration = ffprobe_duration(media_path)
            except RuntimeError as e:
                print(f"ERROR: {e}")
                return 1
            if duration is None:
                duration = 0
            row['minutes'] = str(duration)
            sidecars_to_create.append(
                (sidecar_path, row['path'], duration)
            )

        row['sidecar'] = sidecar_reference
        row['cacheupdate'] = cacheupdate
        valid_rows.append(row)

    for sidecar_path, media_reference, duration in sidecars_to_create:
        write_sidecar(sidecar_path, media_reference, duration)

    tmp_index_file = index_file.with_suffix('.tmp')
    with tmp_index_file.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(valid_rows)
    tmp_index_file.replace(index_file)

    print(
        f"Updated {len(valid_rows)} cache entries, recreated "
        f"{len(sidecars_to_create)} sidecars, removed {removed_count} "
        f"missing media references (index: {index_file})"
    )
    return 0


def discover(
    media_root: Path,
    min_duration: int,
    index_file: Path,
    append: bool = False,
    limit: Optional[int] = None,
    rebuild_cache: bool = False,
    update_cache: bool = False
):
    media_root = media_root.resolve()
    if update_cache:
        if rebuild_cache:
            print("ERROR: --update-cache and --rebuild-cache cannot be used together.")
            return 2
        return update_cache_index(media_root, index_file)

    rows = []
    count = 0  # Counter to track the number of processed files

    # Define a set of common audio and video file extensions
    COMMON_MEDIA_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.mp3', '.wav', '.aac', '.flac', '.ogg', '.m4a'}

    # Initialize cached_files to avoid NameError
    cached_files = {}

    # Load existing cache if not rebuilding
    if not rebuild_cache and index_file.exists():
        with index_file.open('r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            cached_files = {row['path']: row for row in reader}

    for root, dirs, files in os.walk(media_root):
        for fn in files:
            # Check if the file has a common media extension (case-insensitive)
            if not any(fn.lower().endswith(ext) for ext in COMMON_MEDIA_EXTENSIONS):
                continue
            full = Path(root) / fn
            rel = str(full.relative_to(media_root))

            # Skip files already in the cache
            if rel in cached_files:
                continue

            try:
                dur = ffprobe_duration(full)
            except RuntimeError as e:
                print(f"ERROR: {e}")
                return 1
            if dur is None:
                dur = 0
            if dur >= min_duration:
                sidecar = full.with_suffix('.md')
                write_sidecar(sidecar, rel, dur)
                rows.append((
                    rel,
                    str(dur),
                    str(sidecar.relative_to(media_root)),
                    date.today().isoformat()
                ))

                count += 1
                if limit is not None and count >= limit:
                    print(f"Limit of {limit} media files reached. Stopping discovery.")
                    break
        if limit is not None and count >= limit:
            break

    # Write new rows to a temporary file
    tmp_index_file = index_file.with_suffix('.tmp')
    with tmp_index_file.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(CACHE_FIELDS)
        for row in cached_files.values():
            w.writerow([
                row['path'],
                row['minutes'],
                row['sidecar'],
                row.get('cacheupdate', '')
            ])
        for r in rows:
            w.writerow(r)

    # Replace the original index file with the updated one
    tmp_index_file.replace(index_file)

    print(f"Discovered {len(rows)} new media files (index: {index_file})")
    return 0


def discover_file(file_path: Path, min_duration: int, index_file: Optional[Path] = None, append: bool = False, media_root: Optional[Path] = None):
    full = file_path.resolve()
    if not full.exists():
        print(f"File not found: {full}")
        return 2
    if not any(full.suffix.lower() == ext for ext in COMMON_MEDIA_EXTENSIONS):
        print(f"Skipping non-media file: {full}")
        return 3
    try:
        dur = ffprobe_duration(full)
    except RuntimeError as e:
        print(f"ERROR: {e}")
        return 1
    if dur is None:
        dur = 0
    if dur < min_duration:
        print(f"File duration {dur}s shorter than min {min_duration}s; skipping")
        return 0

    # Determine filename field: relative to media_root if provided, else absolute path
    if media_root:
        try:
            rel = str(full.relative_to(media_root.resolve()))
        except Exception:
            rel = str(full)
    else:
        rel = str(full)

    sidecar = full.with_suffix('.md')
    write_sidecar(sidecar, rel, dur)

    if index_file:
        try:
            side_rel = str(sidecar.relative_to(media_root)) if media_root else str(sidecar)
        except ValueError:
            side_rel = str(sidecar)
        new_row = {
            'path': rel,
            'minutes': str(dur),
            'sidecar': side_rel,
            'cacheupdate': date.today().isoformat()
        }
        existing_rows = []
        fieldnames = CACHE_FIELDS.copy()
        if append and index_file.exists():
            with index_file.open('r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                existing_rows = list(reader)
                if reader.fieldnames:
                    fieldnames = list(reader.fieldnames)
                    for field in CACHE_FIELDS:
                        if field not in fieldnames:
                            fieldnames.append(field)
            for row in existing_rows:
                row.setdefault('cacheupdate', '')
        existing_rows.append(new_row)
        with index_file.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(existing_rows)

    print(f"Processed file: {full} (duration: {dur}s, sidecar: {sidecar})")
    return 0


def main():
    p = argparse.ArgumentParser(description="Discover MP4s and create sidecar markdown files")
    p.add_argument('--media-root', required=True)
    p.add_argument('--min-duration', type=int, default=600)
    p.add_argument('--index', default='index.csv')
    p.add_argument('--limit', type=int, help="Limit the number of media files to process")
    cache_options = p.add_mutually_exclusive_group()
    cache_options.add_argument('--rebuild-cache', action='store_true', help="Rebuild the cache and process all media files")
    cache_options.add_argument('--update-cache', action='store_true', help="Check cached media and sidecar references")
    args = p.parse_args()

    media_root = Path(args.media_root)
    index_file = media_root / args.index  # Place index.csv in the media root

    if not media_root.exists():
        print(f"Media root {media_root} does not exist")
        raise SystemExit(2)

    raise SystemExit(discover(
        media_root,
        args.min_duration,
        index_file,
        limit=args.limit,
        rebuild_cache=args.rebuild_cache,
        update_cache=args.update_cache
    ))


if __name__ == '__main__':
    main()
