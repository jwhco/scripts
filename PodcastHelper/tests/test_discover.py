import contextlib
import importlib.util
import io
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "discover.py"
SPEC = importlib.util.spec_from_file_location("discover", SCRIPT)
if SPEC is None:
    raise ImportError(f"Unable to load {SCRIPT}")
MODULE = importlib.util.module_from_spec(SPEC)
if SPEC.loader is None:
    raise ImportError(f"Unable to load {SCRIPT}")
SPEC.loader.exec_module(MODULE)


class DiscoverCacheTests(unittest.TestCase):
    def test_duration_probe_failure_skips_file_and_continues(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            unreadable_media = root / "a-unreadable.mp4"
            readable_media = root / "b-readable.mp4"
            unreadable_media.write_bytes(b"corrupt")
            readable_media.write_bytes(b"readable")
            stderr = io.StringIO()
            stdout = io.StringIO()

            with (
                patch.object(
                    MODULE,
                    "ffprobe_duration",
                    side_effect=[
                        MODULE.MediaProbeError(
                            f"Unable to read media duration for {unreadable_media}: "
                            "moov atom not found"
                        ),
                        900,
                    ],
                ) as probe,
                contextlib.redirect_stderr(stderr),
                contextlib.redirect_stdout(stdout),
            ):
                result = MODULE.discover(root)

            self.assertEqual(result, 0)
            self.assertEqual(probe.call_count, 2)
            self.assertIn("moov atom not found", stderr.getvalue())
            self.assertIn(
                "skipped 1 due to duration-probe errors", stdout.getvalue()
            )
            with sqlite3.connect(root / ".podcasthelper" / "media-cache.db") as connection:
                cached_paths = connection.execute(
                    "SELECT path FROM media ORDER BY path"
                ).fetchall()
            self.assertEqual(cached_paths, [("b-readable.mp4",)])
            self.assertFalse((root / "a-unreadable.md").exists())
            self.assertTrue((root / "b-readable.md").is_file())

    def test_probe_environment_error_still_aborts_scan(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "a.mp4").write_bytes(b"media")
            (root / "b.mp4").write_bytes(b"media")

            with (
                patch.object(
                    MODULE,
                    "ffprobe_duration",
                    side_effect=RuntimeError(
                        "ffprobe not found; install ffmpeg and ensure ffprobe is on PATH"
                    ),
                ) as probe,
                contextlib.redirect_stderr(io.StringIO()),
            ):
                result = MODULE.discover(root)

            self.assertEqual(result, 1)
            self.assertEqual(probe.call_count, 1)

    def test_builds_sqlite_cache_and_sidecars_for_supported_media(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dated_media = root / "events" / "PXL_20261118_184412795.mp4"
            short_media = root / "audio" / "short.wav"
            dated_media.parent.mkdir()
            short_media.parent.mkdir()
            dated_media.write_bytes(b"video")
            short_media.write_bytes(b"audio")
            (root / "notes.txt").write_text("not media", encoding="utf-8")

            with patch.object(
                MODULE, "ffprobe_duration", side_effect=[20, 1200]
            ) as probe:
                result = MODULE.discover(root, min_duration=600)

            self.assertEqual(result, 0)
            self.assertEqual(probe.call_count, 2)
            cache_path = root / ".podcasthelper" / "media-cache.db"
            self.assertTrue(cache_path.is_file())
            with sqlite3.connect(cache_path) as connection:
                rows = connection.execute(
                    """
                    SELECT path, filename, extension, duration_seconds,
                           sidecar_path, media_created, cache_state, tags,
                           extra_meta
                    FROM media ORDER BY path
                    """
                ).fetchall()
                cached_paths = connection.execute(
                    "SELECT path FROM media ORDER BY path"
                ).fetchall()
                table_sql = connection.execute(
                    "SELECT sql FROM sqlite_master WHERE name = 'media'"
                ).fetchone()[0]

            self.assertEqual(
                rows,
                [
                    (
                        "events/PXL_20261118_184412795.mp4",
                        "PXL_20261118_184412795",
                        ".mp4",
                        1200,
                        "events/PXL_20261118_184412795.md",
                        "2026-11-18",
                        "discovered",
                        "||",
                        "{}",
                    ),
                ],
            )
            self.assertEqual(
                cached_paths, [("events/PXL_20261118_184412795.mp4",)]
            )
            self.assertIn("WITHOUT ROWID", table_sql)
            self.assertTrue(
                (root / "events" / "PXL_20261118_184412795.md").is_file()
            )
            self.assertFalse((root / "audio" / "short.md").exists())

    def test_unchanged_files_are_not_reprobed_or_existing_sidecars_replaced(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            media = root / "episode.mp4"
            media.write_bytes(b"media")
            sidecar = root / "episode.md"
            sidecar.write_text("Human-authored notes.\n", encoding="utf-8")

            with patch.object(MODULE, "ffprobe_duration", return_value=900) as probe:
                self.assertEqual(MODULE.discover(root), 0)
                self.assertEqual(MODULE.discover(root), 0)

            self.assertEqual(probe.call_count, 1)
            self.assertEqual(
                sidecar.read_text(encoding="utf-8"), "Human-authored notes.\n"
            )
            with sqlite3.connect(root / ".podcasthelper" / "media-cache.db") as connection:
                row = connection.execute(
                    "SELECT duration_seconds, sidecar_path FROM media WHERE path = ?",
                    ("episode.mp4",),
                ).fetchone()
            self.assertEqual(row, (900, "episode.md"))

    def test_removes_existing_below_threshold_cache_rows(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            media = root / "short.mp4"
            media.write_bytes(b"short media")
            stat_result = media.stat()
            timestamp = "2026-01-01T00:00:00+00:00"
            connection = MODULE.media_cache.connect(root)
            try:
                MODULE.media_cache.upsert_media(
                    connection,
                    [
                        (
                            "short.mp4",
                            "short",
                            ".mp4",
                            20,
                            "short.md",
                            None,
                            timestamp,
                            stat_result.st_mtime_ns,
                            stat_result.st_size,
                            timestamp,
                            timestamp,
                            "discovered",
                            "||",
                            "{}",
                        )
                    ],
                )
            finally:
                connection.close()

            with patch.object(MODULE, "ffprobe_duration") as probe:
                self.assertEqual(MODULE.discover(root, min_duration=600), 0)

            probe.assert_not_called()
            with sqlite3.connect(root / ".podcasthelper" / "media-cache.db") as connection:
                count = connection.execute(
                    "SELECT COUNT(*) FROM media WHERE path = ?", ("short.mp4",)
                ).fetchone()[0]
            self.assertEqual(count, 0)
            self.assertFalse((root / "short.md").exists())

    def test_recreates_missing_sidecar_for_unchanged_eligible_media(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            media = root / "episode.mp4"
            media.write_bytes(b"media")
            sidecar = root / "episode.md"

            with patch.object(MODULE, "ffprobe_duration", return_value=900) as probe:
                self.assertEqual(MODULE.discover(root), 0)
                sidecar.unlink()
                self.assertEqual(MODULE.discover(root), 0)

            self.assertEqual(probe.call_count, 1)
            self.assertIn("filename: \"episode.mp4\"", sidecar.read_text(encoding="utf-8"))
            self.assertIn("duration: 0:15:00", sidecar.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
