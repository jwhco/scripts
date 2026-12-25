#!/usr/bin/env python3
"""
Inventory script to list and filter podcast media files based on metadata.

Usage:
    python3 inventory.py --catalog=A1234B --min-duration=600 --media-root=/path/to/media

This script reads media records from the SQLite cache and sidecar metadata.
"""

import argparse
import json
import os
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import sys
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scriptlib.markdown import (
    FrontMatterError,
    find_markdown_files,
    read_yaml_front_matter,
)
from scriptlib import episode_cache, media_cache


BATCH_SIZE = 500
DEFAULT_EPISODE_SIDECAR_TYPES = {
    "podcast",
    "webinar",
    "training",
}
EXCLUDED_EPISODE_SIDECAR_TYPES = {"proposal", "transcript"}


def parse_sidecar(sidecar_path: Path):
    """Read YAML front matter without reading the Markdown body."""
    return read_yaml_front_matter(sidecar_path)


def _metadata_text(metadata: dict, key: str) -> Optional[str]:
    value = metadata.get(key)
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return str(value).strip()


def _has_published_date(value: object) -> bool:
    """Return whether a YAML/cache published value contains an ISO date."""
    if isinstance(value, date):
        return True
    if not isinstance(value, str):
        return False
    text = value.strip()
    try:
        parsed = date.fromisoformat(text)
    except ValueError:
        return False
    return parsed.isoformat() == text


def _selected_yaml_types(yaml_types: Optional[list[str]]) -> set[str]:
    selected_types = {
        value.strip().casefold()
        for value in (yaml_types or DEFAULT_EPISODE_SIDECAR_TYPES)
        if value.strip()
    }
    if not selected_types:
        raise ValueError("--yaml-type must not be empty")
    excluded_types = selected_types & EXCLUDED_EPISODE_SIDECAR_TYPES
    if excluded_types:
        raise ValueError(
            "--yaml-type does not support: " + ", ".join(sorted(excluded_types))
        )
    return selected_types


def refresh_episode_cache(
    content_root: Path,
    limit: Optional[int] = None,
    yaml_types: Optional[list[str]] = None,
) -> int:
    """Read Markdown files under the content root and update their cache rows."""
    content_root = content_root.expanduser().resolve()
    if not content_root.is_dir():
        print(f"Content root is not a directory: {content_root}", file=sys.stderr)
        return 2
    if limit is not None and limit < 1:
        print("--limit must be greater than zero", file=sys.stderr)
        return 2
    try:
        selected_types = _selected_yaml_types(yaml_types)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2

    try:
        connection = episode_cache.connect(content_root)
    except (OSError, sqlite3.Error) as error:
        print(f"Unable to open episode cache: {error}", file=sys.stderr)
        return 1

    indexed = 0
    failures = 0
    pending: list[dict] = []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        episode_cache.remove_episodes_by_type(
            connection, EXCLUDED_EPISODE_SIDECAR_TYPES
        )

        for path in find_markdown_files(content_root):
            if limit is not None and indexed >= limit:
                break

            try:
                stat_result = path.stat()
                metadata = parse_sidecar(path)
                sidecar_type = _metadata_text(metadata, "type")
                relative_path = path.relative_to(content_root).as_posix()
                existing = episode_cache.get_episode(connection, relative_path)
                if (
                    sidecar_type is None
                    or sidecar_type.casefold() not in selected_types
                ):
                    if (
                        existing
                        and (existing["type"] or "").casefold()
                        in selected_types
                    ):
                        episode_cache.remove_episode(connection, relative_path)
                    continue
                tags_value = metadata.get("tags", [])
                if not isinstance(tags_value, list):
                    tags_value = [tags_value]
                tags = "|" + "|".join(
                    str(tag).strip().lower()
                    for tag in tags_value
                    if str(tag).strip()
                ) + "|"
                pending.append({
                    "path": relative_path,
                    "filename": _metadata_text(metadata, "filename"),
                    "type": _metadata_text(metadata, "type"),
                    "permalink": _metadata_text(metadata, "permalink"),
                    "canonical": _metadata_text(metadata, "canonical"),
                    "channel": _metadata_text(metadata, "channel"),
                    "catalog": _metadata_text(metadata, "catalog"),
                    "published": _metadata_text(metadata, "published"),
                    "status": _metadata_text(metadata, "status"),
                    "media_label": _metadata_text(metadata, "media_label"),
                    "media_path": _metadata_text(metadata, "media_path"),
                    "source_mtime_ns": stat_result.st_mtime_ns,
                    "source_size": stat_result.st_size,
                    "cache_created": (
                        existing["cache_created"] if existing else now
                    ),
                    "cache_modified": now,
                    "cache_state": "indexed",
                    "tags": tags,
                    "extra_meta": json.dumps(
                        metadata,
                        ensure_ascii=False,
                        sort_keys=True,
                        default=str,
                    ),
                })
                indexed += 1
                if len(pending) >= BATCH_SIZE:
                    episode_cache.upsert_episodes(connection, pending)
                    pending.clear()
            except (OSError, UnicodeDecodeError, FrontMatterError) as error:
                failures += 1
                print(
                    f"Unable to read sidecar {path}: {error}",
                    file=sys.stderr,
                )

        episode_cache.upsert_episodes(connection, pending)
    except (OSError, sqlite3.Error) as error:
        print(
            f"Unable to scan or update episode cache for {content_root}: {error}",
            file=sys.stderr,
        )
        return 1
    finally:
        connection.close()

    print(f"Indexed {indexed} episode sidecars into the episode cache.")
    return 1 if failures else 0


def list_episode_inventory(
    content_root: Path,
    limit: Optional[int] = None,
    refresh: bool = False,
    yaml_types: Optional[list[str]] = None,
) -> int:
    """List cached content sidecars, optionally refreshing them from disk."""
    content_root = content_root.expanduser().resolve()
    try:
        selected_types = _selected_yaml_types(yaml_types)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    if refresh:
        result = refresh_episode_cache(
            content_root, limit, sorted(selected_types)
        )
        if result:
            return result
    elif not content_root.is_dir():
        print(f"Content root is not a directory: {content_root}", file=sys.stderr)
        return 2

    cache_path = (
        content_root
        / episode_cache.CACHE_DIRECTORY
        / episode_cache.CACHE_FILENAME
    )
    print("Episode Sidecar\tType\tFilename\tPermalink")
    if not cache_path.is_file():
        return 0

    try:
        connection = episode_cache.connect_readonly(cache_path)
    except sqlite3.Error as error:
        print(
            f"Error: Unable to read episode cache at {cache_path}: {error}",
            file=sys.stderr,
        )
        return 1
    try:
        placeholders = ", ".join("?" for _ in selected_types)
        query = f"""
            SELECT path, type, filename, permalink
            FROM episodes
            WHERE lower(type) IN ({placeholders})
            ORDER BY path
        """
        parameters: tuple[object, ...] = tuple(sorted(selected_types))
        if limit is not None:
            query += " LIMIT ?"
            parameters += (limit,)
        for row in connection.execute(query, parameters):
            print(
                f"{row['path']}\t{row['type'] or ''}\t"
                f"{row['filename'] or ''}\t{row['permalink'] or ''}"
            )
    except sqlite3.Error as error:
        print(
            f"Error: Unable to query episode cache at {cache_path}: {error}",
            file=sys.stderr,
        )
        return 1
    finally:
        connection.close()
    return 0


def list_inventory(
    media_root: Path,
    catalog: Optional[str] = None,
    min_duration: int = 600,
    channel: Optional[str] = None,
    content_root: Optional[Path] = None,
    published: Optional[bool] = None,
    limit: Optional[int] = None,
):
    """List media files based on filters."""
    media_root = media_root.resolve()
    results = []

    published_dates: dict[str, str] = {}
    if published is not None:
        if content_root is None:
            print(
                "--published requires --content-root.",
                file=sys.stderr,
            )
            return 2
        content_root = content_root.expanduser().resolve()
        if not content_root.is_dir():
            print(
                f"Content root is not a directory: {content_root}",
                file=sys.stderr,
            )
            return 2
        episode_cache_path = (
            content_root
            / episode_cache.CACHE_DIRECTORY
            / episode_cache.CACHE_FILENAME
        )
        if not episode_cache_path.is_file():
            print(
                f"Episode cache not found at {episode_cache_path}. "
                "Run inventory.py --content-root <path> --refresh first.",
                file=sys.stderr,
            )
            return 1
        try:
            content_connection = episode_cache.connect_readonly(
                episode_cache_path
            )
        except sqlite3.Error as error:
            print(
                f"Error: Unable to read episode cache at "
                f"{episode_cache_path}: {error}",
                file=sys.stderr,
            )
            return 1
        try:
            for row in content_connection.execute(
                """
                SELECT filename, media_path, media_label, published
                FROM episodes
                """
            ):
                if not _has_published_date(row["published"]):
                    continue
                for value in (
                    row["filename"],
                    row["media_path"],
                    row["media_label"],
                ):
                    if value:
                        filename = Path(
                            str(value).strip().replace("\\", "/")
                        ).stem.casefold()
                        if filename:
                            published_dates.setdefault(
                                filename, str(row["published"]).strip()
                            )
        except sqlite3.Error as error:
            print(
                f"Error: Unable to query episode cache at "
                f"{episode_cache_path}: {error}",
                file=sys.stderr,
            )
            return 1
        finally:
            content_connection.close()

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
            SELECT path, filename, sidecar_path, duration_seconds
            FROM media
        """
        parameters = ()
        if not channel:
            query += " WHERE duration_seconds >= ?"
            parameters = (min_duration,)
        query += " ORDER BY path"

        for row in connection.execute(query, parameters):
            sidecar_reference = (
                Path(row["sidecar_path"]) if row["sidecar_path"] else None
            )
            sidecar_display_path = ""
            sidecar_path = sidecar_reference
            if sidecar_path is not None:
                if sidecar_path.is_absolute():
                    try:
                        sidecar_display_path = Path(
                            os.path.relpath(sidecar_path, media_root)
                        ).as_posix()
                    except ValueError:
                        print(
                            "Unable to express cached sidecar relative to "
                            "--media-root.",
                            file=sys.stderr,
                        )
                        continue
                else:
                    sidecar_display_path = sidecar_path.as_posix()
                    sidecar_path = media_root / sidecar_path
                sidecar_path = sidecar_path.resolve()
            metadata = {}

            if channel:
                if sidecar_path is None or not sidecar_path.is_file():
                    print(f"File Not Found, {sidecar_display_path}")
                    continue
                try:
                    metadata = parse_sidecar(sidecar_path)
                except (OSError, UnicodeDecodeError, FrontMatterError) as error:
                    print(
                        f"Unable to read sidecar "
                        f"{sidecar_display_path}: {error}",
                        file=sys.stderr,
                    )
                    continue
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
                except (OSError, UnicodeDecodeError, FrontMatterError) as error:
                    print(
                        f"Unable to read sidecar "
                        f"{sidecar_display_path}: {error}",
                        file=sys.stderr,
                    )
                    continue

            catalog_value = metadata.get("catalog", "N/A")
            published_value = metadata.get("published")
            if catalog_value is None:
                catalog_value = ""
            if not _has_published_date(published_value):
                published_value = published_dates.get(
                    str(row["filename"]).casefold(), ""
                )
            is_published = _has_published_date(published_value)
            if published is not None and is_published != published:
                continue
            if catalog and str(catalog_value) != catalog:
                continue

            results.append({
                'media_sidecar': sidecar_display_path,
                'duration': str(timedelta(seconds=duration_seconds)),
                'catalog': catalog_value,
                'published': published_value
            })
            if limit is not None and len(results) >= limit:
                break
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
    parser = argparse.ArgumentParser(
        description="Inventory podcast media files.", allow_abbrev=False
    )
    parser.add_argument('--catalog', type=str, help="Filter by catalog code.")
    parser.add_argument('--channel', type=str, help="Filter by media sidecar channel.")
    parser.add_argument('--min-duration', type=int, default=600, help="Minimum duration in seconds (default: 10 minutes).")
    parser.add_argument('--media-root', type=Path, help="Root directory for media files.")
    parser.add_argument(
        '--content-root', type=Path, help="Root directory for episode content."
    )
    parser.add_argument(
        '--published',
        choices=('true', 'false'),
        help=(
            "Filter media by whether an episode sidecar references its filename. "
            "Requires --content-root."
        ),
    )
    parser.add_argument(
        '--limit', type=int, help="Limit the number of records processed or displayed."
    )
    parser.add_argument(
        '--refresh', action='store_true',
        help="Refresh cache records from source sidecars."
    )
    parser.add_argument(
        '--yaml-type', action='append', metavar='TYPE',
        help=(
            "Filter episode sidecars by YAML type; repeat for multiple types. "
            "Defaults to Podcast, Webinar, and Training."
        ),
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be greater than zero")
    if args.content_root is None and args.media_root is None:
        parser.error("one of --media-root or --content-root is required")
    if args.published is not None and args.content_root is None:
        parser.error("--published requires --content-root")
    if args.content_root is not None and args.media_root is None:
        return list_episode_inventory(
            args.content_root,
            limit=args.limit,
            refresh=args.refresh,
            yaml_types=args.yaml_type,
        )
    if args.content_root is not None and args.refresh:
        result = refresh_episode_cache(
            args.content_root, args.limit, args.yaml_type
        )
        if result:
            return result

    return list_inventory(
        media_root=args.media_root,
        catalog=args.catalog,
        min_duration=args.min_duration,
        channel=args.channel,
        content_root=args.content_root,
        published=(
            args.published == 'true' if args.published is not None else None
        ),
        limit=args.limit,
    )

if __name__ == '__main__':
    sys.exit(main())