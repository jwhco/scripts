import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "inventory.py"
SPEC = importlib.util.spec_from_file_location("inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def build_cache(root: Path, records: list[tuple[str, int, str]]) -> None:
    connection = MODULE.media_cache.connect(root)
    try:
        with connection:
            connection.executemany(
                """
                INSERT INTO media (
                    path, filename, extension, duration_seconds, sidecar_path,
                    media_modified, media_mtime_ns, media_size, cache_created,
                    cache_modified
                ) VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
                """,
                [
                    (
                        path,
                        Path(path).stem,
                        Path(path).suffix,
                        duration,
                        sidecar,
                        "2026-01-01T00:00:00+00:00",
                        "2026-01-01T00:00:00+00:00",
                        "2026-01-01T00:00:00+00:00",
                    )
                    for path, duration, sidecar in records
                ],
            )
    finally:
        connection.close()


class InventoryTests(unittest.TestCase):
    def test_index_option_is_not_supported(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            argv = [
                "inventory.py",
                "--media-root",
                temp_dir,
                "--index",
                str(Path(temp_dir) / "media-cache.db"),
            ]
            error_output = io.StringIO()
            with (
                patch.object(MODULE.sys, "argv", argv),
                redirect_stderr(error_output),
            ):
                with self.assertRaises(SystemExit) as error:
                    MODULE.main()

        self.assertEqual(error.exception.code, 2)
        self.assertIn("unrecognized arguments: --index", error_output.getvalue())

    def test_channel_filter_matches_sidecar_before_duration_filter(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "unready.md").write_text(
                "---\ntitle: Draft\nchannel: OTHER\n---\n", encoding="utf-8"
            )
            (root / "other-channel.md").write_text(
                "---\nchannel: OTHER\n---\n", encoding="utf-8"
            )
            (root / "ready.md").write_text(
                "---\nchannel: PHM\ncatalog: C123\npublished: 2026-01-02\n---\n",
                encoding="utf-8",
            )
            build_cache(
                root,
                [
                    ("unready.mp4", 100, "unready.md"),
                    ("other.mp4", 1200, "other-channel.md"),
                    ("ready.mp4", 1200, "ready.md"),
                ],
            )

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(root, channel="PHM")

            text = output.getvalue()
            self.assertIn("ready.md", text)
            self.assertNotIn(str(root), text)
            self.assertIn("C123", text)
            self.assertNotIn("unready.md", text)
            self.assertNotIn("other-channel.md", text)

    def test_catalog_published_and_defaults_are_read_from_sidecars(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "episode.md").write_text(
                "---\ncatalog: C1\npublished: 2026-01-02\n---\n",
                encoding="utf-8",
            )
            (root / "plain.md").write_text("No front matter.\n", encoding="utf-8")
            build_cache(
                root,
                [
                    ("episode.mp4", 1200, str(root / "episode.md")),
                    ("plain.mp4", 1200, "plain.md"),
                ],
            )

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(root, catalog="C1")

            text = output.getvalue()
            self.assertIn(
                "episode.md\t0:20:00\t\tC1\t2026-01-02", text
            )
            self.assertNotIn(str(root), text)
            self.assertNotIn("plain.mp4", text)

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(root)
            self.assertIn(
                "plain.md\t0:20:00\t\tN/A\tNo", output.getvalue()
            )
            self.assertNotIn(str(root), output.getvalue())

    def test_missing_sidecar_reports_error_and_continues(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "ready.md").write_text(
                "---\nchannel: ABR\n---\n", encoding="utf-8"
            )
            build_cache(
                root,
                [
                    ("missing.mp4", 1200, "missing.md"),
                    ("ready.mp4", 1200, "ready.md"),
                ],
            )

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(root, channel="ABR")

            text = output.getvalue()
            self.assertIn("File Not Found, missing.md", text)
            self.assertIn("ready.md", text)
            self.assertNotIn(str(root), text)


if __name__ == "__main__":
    unittest.main()
