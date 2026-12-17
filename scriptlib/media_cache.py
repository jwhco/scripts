"""Shared SQLite media-cache storage helpers."""

from __future__ import annotations

import sqlite3
from pathlib import Path


CACHE_DIRECTORY = ".podcasthelper"
CACHE_FILENAME = "media-cache.db"


def connect(media_root: Path) -> sqlite3.Connection:
    """Open the media-root cache, creating it and its schema when necessary."""
    cache_directory = media_root / CACHE_DIRECTORY
    cache_directory.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(cache_directory / CACHE_FILENAME, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = NORMAL")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS media (
            path TEXT PRIMARY KEY NOT NULL,
            filename TEXT NOT NULL,
            extension TEXT NOT NULL,
            duration_seconds INTEGER NOT NULL,
            sidecar_path TEXT,
            media_created TEXT,
            media_modified TEXT NOT NULL,
            media_mtime_ns INTEGER NOT NULL,
            media_size INTEGER NOT NULL,
            cache_created TEXT NOT NULL,
            cache_modified TEXT NOT NULL,
            cache_state TEXT NOT NULL DEFAULT 'discovered',
            tags TEXT NOT NULL DEFAULT '||',
            extra_meta TEXT NOT NULL DEFAULT '{}'
        ) WITHOUT ROWID
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS media_filename_idx ON media(filename)"
    )
    return connection


def connect_readonly(cache_path: Path) -> sqlite3.Connection:
    """Open an existing media cache without creating or changing it."""
    connection = sqlite3.connect(
        f"{cache_path.resolve().as_uri()}?mode=ro",
        timeout=30,
        uri=True,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


def get_media(connection: sqlite3.Connection, path: str) -> sqlite3.Row | None:
    """Return one cached media row by its root-relative path."""
    return connection.execute(
        "SELECT * FROM media WHERE path = ?", (path,)
    ).fetchone()


def remove_media(connection: sqlite3.Connection, path: str) -> None:
    """Remove a media row by its root-relative path."""
    with connection:
        connection.execute("DELETE FROM media WHERE path = ?", (path,))


def upsert_media(
    connection: sqlite3.Connection, records: list[tuple[object, ...]]
) -> None:
    """Insert or refresh a batch while preserving each row's creation time."""
    if not records:
        return
    with connection:
        connection.executemany(
            """
            INSERT INTO media (
                path, filename, extension, duration_seconds, sidecar_path,
                media_created, media_modified, media_mtime_ns, media_size,
                cache_created, cache_modified, cache_state, tags, extra_meta
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET
                filename = excluded.filename,
                extension = excluded.extension,
                duration_seconds = excluded.duration_seconds,
                sidecar_path = excluded.sidecar_path,
                media_created = excluded.media_created,
                media_modified = excluded.media_modified,
                media_mtime_ns = excluded.media_mtime_ns,
                media_size = excluded.media_size,
                cache_modified = excluded.cache_modified,
                cache_state = excluded.cache_state,
                tags = excluded.tags,
                extra_meta = excluded.extra_meta
            """,
            records,
        )
