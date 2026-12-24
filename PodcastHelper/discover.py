#!/usr/bin/env python3
"""Build or extend the SQLite media cache for a media library."""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scriptlib import media_cache


MEDIA_EXTENSIONS = {
    ".aac", ".aif", ".aiff", ".avi", ".flac", ".flv", ".m4a", ".m4v",
    ".mkv", ".mov", ".mp3", ".mpg", ".mpeg", ".mp4", ".ogg", ".opus",
    ".wav", ".webm", ".wma", ".wmv", ".3gp",
}
BATCH_SIZE = 500


class MediaProbeError(RuntimeError):
    """A media file could not be probed for its duration."""


def ffprobe_duration(path: Path) -> int:
    """Return media duration in seconds, or raise an explicit probe error."""
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as error:
        raise RuntimeError(
            "ffprobe not found; install ffmpeg and ensure ffprobe is on PATH"
        ) from error

    output = result.stdout.strip()
    if result.returncode:
        detail = result.stderr.strip() or "ffprobe could not read the file"
        raise MediaProbeError(
            f"Unable to read media duration for {path}: {detail}"
        )
    if not output:
        return 0
    try:
        return max(0, int(round(float(output))))
    except (OverflowError, ValueError) as error:
        raise MediaProbeError(
            f"ffprobe returned an invalid duration for {path}: {output}"
        ) from error


def filename_created(filename: str) -> str | None:
    """Read the creation date from the documented PXL_YYYYMMDD filename form."""
    match = re.match(r"^PXL_(\d{8})_", filename, re.IGNORECASE)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%Y%m%d").date().isoformat()
    except ValueError:
        return None


def create_sidecar(sidecar_path: Path, relative_media_path: str, duration: int) -> bool:
    """Create a sidecar for eligible media without replacing existing notes."""
    sidecar_path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        "---\n"
        f"filename: {json.dumps(relative_media_path, ensure_ascii=False)}\n"
        f"duration: {timedelta(seconds=duration)}\n"
        "---\n\n"
    )
    try:
        with sidecar_path.open("x", encoding="utf-8") as sidecar:
            sidecar.write(content)
    except FileExistsError:
        return False
    return True


def discover(
    media_root: Path,
    min_duration: int = 600,
    limit: int | None = None,
) -> int:
    """Scan supported media and add its metadata to the root's SQLite cache."""
    media_root = media_root.resolve()
    if not media_root.is_dir():
        print(f"Media root is not a directory: {media_root}", file=sys.stderr)
        return 2
    if min_duration < 0:
        print("--min-duration must be zero or greater", file=sys.stderr)
        return 2
    if limit is not None and limit < 1:
        print("--limit must be greater than zero", file=sys.stderr)
        return 2

    try:
        connection = media_cache.connect(media_root)
    except (OSError, sqlite3.Error) as error:
        print(f"Unable to open media cache: {error}", file=sys.stderr)
        return 1

    scanned = 0
    refreshed = 0
    unchanged = 0
    ineligible_removed = 0
    sidecars_created = 0
    duration_probe_failures = 0
    pending_records: list[tuple[object, ...]] = []

    try:
        def raise_walk_error(error: OSError) -> None:
            raise error

        for root, directories, filenames in os.walk(
            media_root, onerror=raise_walk_error
        ):
            directories.sort()
            for filename in sorted(filenames):
                media_path = Path(root) / filename
                if media_path.suffix.lower() not in MEDIA_EXTENSIONS:
                    continue
                if limit is not None and scanned >= limit:
                    break

                scanned += 1
                relative_path = media_path.relative_to(media_root).as_posix()
                sidecar_path = media_path.with_suffix(".md")
                try:
                    stat_result = media_path.stat()
                    cached = media_cache.get_media(connection, relative_path)
                    if (
                        cached is not None
                        and cached["media_mtime_ns"] == stat_result.st_mtime_ns
                        and cached["media_size"] == stat_result.st_size
                    ):
                        duration = cached["duration_seconds"]
                        unchanged += 1
                    else:
                        duration = ffprobe_duration(media_path)

                    if duration < min_duration:
                        if cached is not None:
                            media_cache.remove_media(connection, relative_path)
                            ineligible_removed += 1
                        continue

                    if not (
                        cached is not None
                        and cached["media_mtime_ns"] == stat_result.st_mtime_ns
                        and cached["media_size"] == stat_result.st_size
                    ):
                        timestamp = datetime.now(timezone.utc).isoformat(
                            timespec="seconds"
                        )
                        pending_records.append(
                            (
                                relative_path,
                                media_path.stem,
                                media_path.suffix.lower(),
                                duration,
                                sidecar_path.relative_to(media_root).as_posix(),
                                filename_created(media_path.name),
                                datetime.fromtimestamp(
                                    stat_result.st_mtime, timezone.utc
                                ).isoformat(timespec="microseconds"),
                                stat_result.st_mtime_ns,
                                stat_result.st_size,
                                cached["cache_created"] if cached else timestamp,
                                timestamp,
                                "discovered",
                                "||",
                                "{}",
                            )
                        )
                        refreshed += 1

                    if create_sidecar(sidecar_path, relative_path, duration):
                        sidecars_created += 1

                    if len(pending_records) >= BATCH_SIZE:
                        media_cache.upsert_media(connection, pending_records)
                        pending_records.clear()
                except MediaProbeError as error:
                    print(f"ERROR: {error}", file=sys.stderr)
                    duration_probe_failures += 1
                    continue
                except (OSError, RuntimeError, sqlite3.Error) as error:
                    print(f"ERROR: {error}", file=sys.stderr)
                    return 1
            if limit is not None and scanned >= limit:
                break

        media_cache.upsert_media(connection, pending_records)
    except (OSError, sqlite3.Error) as error:
        print(f"Unable to scan media or update cache: {error}", file=sys.stderr)
        return 1
    finally:
        connection.close()

    print(
        f"Scanned {scanned} media files; added or refreshed {refreshed}, "
        f"unchanged {unchanged}, removed {ineligible_removed} below-threshold "
        f"cache rows, skipped {duration_probe_failures} due to duration-probe "
        f"errors, created {sidecars_created} sidecars "
        f"(cache: {media_root / media_cache.CACHE_DIRECTORY / media_cache.CACHE_FILENAME})"
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build or extend the SQLite media cache."
    )
    parser.add_argument(
        "--media-root",
        required=True,
        type=Path,
        help="Media library root; the cache is created inside it.",
    )
    parser.add_argument(
        "--min-duration",
        type=int,
        default=600,
        help="Create sidecars for media at least this many seconds long (default: 600).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Maximum number of supported media files to scan.",
    )
    args = parser.parse_args()
    raise SystemExit(discover(args.media_root, args.min_duration, args.limit))


if __name__ == "__main__":
    main()
