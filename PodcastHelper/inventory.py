#!/usr/bin/env python3
"""
Inventory script to list and filter podcast media files based on metadata.

Usage:
    python3 inventory.py --catalog=A1234B --min-duration=600 --media-root=/path/to/media

This script reads media records from the SQLite cache and sidecar metadata.
"""

import argparse
import sqlite3
from pathlib import Path
from datetime import timedelta
import sys
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scriptlib.markdown import parse_yaml_front_matter
from scriptlib import media_cache


def parse_sidecar(sidecar_path: Path):
    """Parse YAML front matter from a media sidecar."""
    metadata, _ = parse_yaml_front_matter(
        sidecar_path.read_text(encoding='utf-8')
    )
    return metadata

def list_inventory(
    media_root: Path,
    catalog: Optional[str] = None,
    min_duration: int = 600,
    channel: Optional[str] = None
):
    """List media files based on filters."""
    media_root = media_root.resolve()
    results = []

    cache_path = (
        media_root / media_cache.CACHE_DIRECTORY / media_cache.CACHE_FILENAME
    )
    if not cache_path.is_file():
        print(
            f"Error: Media cache not found at {cache_path}. "
            "Run discover.py to build it."
        )
        return

    try:
        connection = media_cache.connect_readonly(cache_path)
    except sqlite3.Error as error:
        print(f"Error: Unable to read media cache at {cache_path}: {error}")
        return

    try:
        query = """
            SELECT path, sidecar_path, duration_seconds
            FROM media
        """
        parameters = ()
        if not channel:
            query += " WHERE duration_seconds >= ?"
            parameters = (min_duration,)
        query += " ORDER BY path"

        for row in connection.execute(query, parameters):
            sidecar_path = (
                Path(row["sidecar_path"]) if row["sidecar_path"] else None
            )
            if sidecar_path is not None and not sidecar_path.is_absolute():
                sidecar_path = media_root / sidecar_path
            if sidecar_path is not None:
                sidecar_path = sidecar_path.resolve()
            metadata = {}

            if channel:
                if sidecar_path is None or not sidecar_path.is_file():
                    print(f"File Not Found, {sidecar_path or ''}")
                    continue
                metadata = parse_sidecar(sidecar_path)
                if metadata.get('channel') != channel:
                    continue

            duration_seconds = int(row["duration_seconds"])
            if duration_seconds < min_duration:
                continue

            if (
                not channel
                and sidecar_path is not None
                and sidecar_path.is_file()
            ):
                try:
                    metadata = parse_sidecar(sidecar_path)
                except (OSError, UnicodeDecodeError) as error:
                    print(f"Unable to read sidecar {sidecar_path}: {error}")

            catalog_value = metadata.get("catalog", "N/A")
            published_value = metadata.get("published", "No")
            if catalog_value is None:
                catalog_value = ""
            if published_value is None:
                published_value = ""
            if catalog and str(catalog_value) != catalog:
                continue

            results.append({
                'media_sidecar': str(sidecar_path) if sidecar_path else "",
                'duration': str(timedelta(seconds=duration_seconds)),
                'catalog': catalog_value,
                'published': published_value
            })
    except sqlite3.Error as error:
        print(f"Error: Unable to query media cache at {cache_path}: {error}")
        return
    finally:
        connection.close()

    # Print results
    print("Media Sidecar\tDuration\tDevice ID\tCatalog\tPublished")
    for result in results:
        print(
            f"{result['media_sidecar']}\t{result['duration']}\t\t"
            f"{result['catalog']}\t{result['published']}"
        )

def main():
    parser = argparse.ArgumentParser(description="Inventory podcast media files.")
    parser.add_argument('--catalog', type=str, help="Filter by catalog code.")
    parser.add_argument('--channel', type=str, help="Filter by media sidecar channel.")
    parser.add_argument('--min-duration', type=int, default=600, help="Minimum duration in seconds (default: 10 minutes).")
    parser.add_argument('--media-root', type=Path, required=True, help="Root directory for media files.")

    args = parser.parse_args()

    list_inventory(
        media_root=args.media_root,
        catalog=args.catalog,
        min_duration=args.min_duration,
        channel=args.channel
    )

if __name__ == '__main__':
    main()