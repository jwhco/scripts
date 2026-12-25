"""Shared SQLite episode-cache storage helpers."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


CACHE_DIRECTORY = ".podcasthelper"
CACHE_FILENAME = "episode-cache.db"

_COLUMNS = (
    "path",
    "filename",
    "type",
    "permalink",
    "canonical",
    "channel",
    "catalog",
    "published",
    "status",
    "media_label",
    "media_path",
    "source_mtime_ns",
    "source_size",
    "cache_created",
    "cache_modified",
    "cache_state",
    "tags",
    "extra_meta",
)


def connect(content_root: Path) -> sqlite3.Connection:
    """Open the content-root cache, creating it and its schema when necessary."""
    cache_directory = content_root / CACHE_DIRECTORY
    cache_directory.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(
        cache_directory / CACHE_FILENAME, timeout=30
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = NORMAL")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS episodes (
            path TEXT PRIMARY KEY NOT NULL,
            filename TEXT,
            type TEXT,
            permalink TEXT,
            canonical TEXT,
            channel TEXT,
            catalog TEXT,
            published TEXT,
            status TEXT,
            media_label TEXT,
            media_path TEXT,
            source_mtime_ns INTEGER NOT NULL,
            source_size INTEGER NOT NULL,
            cache_created TEXT NOT NULL,
            cache_modified TEXT NOT NULL,
            cache_state TEXT NOT NULL DEFAULT 'indexed',
            tags TEXT NOT NULL DEFAULT '||',
            extra_meta TEXT NOT NULL DEFAULT '{}'
        ) WITHOUT ROWID
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS episodes_filename_idx "
        "ON episodes(filename)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS episodes_permalink_idx "
        "ON episodes(permalink)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS episodes_canonical_idx "
        "ON episodes(canonical)"
    )
    return connection


def connect_readonly(cache_path: Path) -> sqlite3.Connection:
    """Open an existing episode cache without creating or changing it."""
    connection = sqlite3.connect(
        f"{cache_path.resolve().as_uri()}?mode=ro",
        timeout=30,
        uri=True,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


def get_episode(connection: sqlite3.Connection, path: str) -> sqlite3.Row | None:
    """Return one cached episode-sidecar row by its root-relative path."""
    return connection.execute(
        "SELECT * FROM episodes WHERE path = ?", (path,)
    ).fetchone()


def remove_episode(connection: sqlite3.Connection, path: str) -> None:
    """Remove a cached episode-sidecar row by its root-relative path."""
    with connection:
        connection.execute("DELETE FROM episodes WHERE path = ?", (path,))


def remove_episodes_by_type(
    connection: sqlite3.Connection, sidecar_types: set[str]
) -> None:
    """Remove cached episode rows whose YAML type is no longer in scope."""
    if not sidecar_types:
        return
    placeholders = ", ".join("?" for _ in sidecar_types)
    with connection:
        connection.execute(
            f"DELETE FROM episodes WHERE lower(type) IN ({placeholders})",
            tuple(sorted(sidecar_types)),
        )


def upsert_episode(
    connection: sqlite3.Connection, record: dict[str, Any]
) -> None:
    """Add or update one episode record while preserving its creation time."""
    upsert_episodes(connection, [record])


def upsert_episodes(
    connection: sqlite3.Connection, records: list[dict[str, Any]]
) -> None:
    """Add or update a batch of episode records."""
    if not records:
        return

    placeholders = ", ".join("?" for _ in _COLUMNS)
    update_columns = ", ".join(
        f"{column} = excluded.{column}"
        for column in _COLUMNS
        if column not in ("path", "cache_created")
    )
    with connection:
        connection.executemany(
            f"""
            INSERT INTO episodes ({", ".join(_COLUMNS)})
            VALUES ({placeholders})
            ON CONFLICT(path) DO UPDATE SET {update_columns}
            """,
            [
                tuple(record[column] for column in _COLUMNS)
                for record in records
            ],
        )
