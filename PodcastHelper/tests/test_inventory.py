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
    def test_published_filter_limit_caps_displayed_media_rows(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            media_root = root / "media"
            content_root = root / "content"
            media_root.mkdir()
            content_root.mkdir()
            build_cache(
                media_root,
                [
                    (f"unpublished-{index:02}.mp4", 1200, f"{index:02}.md")
                    for index in range(12)
                ],
            )
            connection = MODULE.episode_cache.connect(content_root)
            connection.close()

            output = io.StringIO()
            with (
                patch.object(
                    MODULE.sys,
                    "argv",
                    [
                        "inventory.py",
                        "--media-root",
                        str(media_root),
                        "--content-root",
                        str(content_root),
                        "--published",
                        "false",
                        "--limit",
                        "10",
                    ],
                ),
                redirect_stdout(output),
            ):
                MODULE.main()

            rows = output.getvalue().splitlines()[1:]
            self.assertEqual(len(rows), 10)

    def test_published_filter_matches_episode_filename_and_sidecar_media_fields(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            media_root = root / "media"
            content_root = root / "content"
            media_root.mkdir()
            content_root.mkdir()
            build_cache(
                media_root,
                [
                    ("published.mp4", 1200, "published.md"),
                    ("sidecar-linked.mp4", 1200, "sidecar-linked.md"),
                    ("unpublished.mp4", 1200, "unpublished.md"),
                ],
            )
            connection = MODULE.episode_cache.connect(content_root)
            try:
                with connection:
                    connection.executemany(
                        """
                        INSERT INTO episodes (
                            path, filename, media_path, published,
                            source_mtime_ns, source_size, cache_created,
                            cache_modified
                        ) VALUES (?, ?, ?, '2026-01-02', 0, 0, 'now', 'now')
                        """,
                        [
                            ("published-episode.md", "PUBLISHED.mov", None),
                            (
                                "sidecar-episode.md",
                                None,
                                "folder/sidecar-linked.mp4",
                            ),
                        ],
                    )
            finally:
                connection.close()

            output = io.StringIO()
            with (
                patch.object(
                    MODULE.sys,
                    "argv",
                    [
                        "inventory.py",
                        "--media-root",
                        str(media_root),
                        "--content-root",
                        str(content_root),
                        "--published",
                        "false",
                    ],
                ),
                redirect_stdout(output),
            ):
                MODULE.main()
            listed_sidecars = {
                line.split("\t", 1)[0]
                for line in output.getvalue().splitlines()[1:]
            }
            self.assertEqual(listed_sidecars, {"unpublished.md"})

            output = io.StringIO()
            with (
                patch.object(
                    MODULE.sys,
                    "argv",
                    [
                        "inventory.py",
                        "--media-root",
                        str(media_root),
                        "--content-root",
                        str(content_root),
                        "--published",
                        "true",
                    ],
                ),
                redirect_stdout(output),
            ):
                MODULE.main()
            listed_sidecars = {
                line.split("\t", 1)[0]
                for line in output.getvalue().splitlines()[1:]
            }
            self.assertEqual(
                listed_sidecars, {"published.md", "sidecar-linked.md"}
            )

    def test_published_filter_uses_date_from_media_or_episode_cache(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            media_root = root / "media"
            content_root = root / "content"
            media_root.mkdir()
            content_root.mkdir()
            build_cache(
                media_root,
                [
                    ("media-yes.mp4", 1200, "media-yes.md"),
                    ("media-no.mp4", 1200, "media-no.md"),
                    ("episode-yes.mp4", 1200, "episode-yes.md"),
                    ("episode-no.mp4", 1200, "episode-no.md"),
                ],
            )
            (media_root / "media-yes.md").write_text(
                "---\npublished: 2026-01-02\n---\n", encoding="utf-8"
            )
            (media_root / "media-no.md").write_text(
                "---\npublished: null\n---\n", encoding="utf-8"
            )
            connection = MODULE.episode_cache.connect(content_root)
            try:
                with connection:
                    connection.executemany(
                        """
                        INSERT INTO episodes (
                            path, filename, published, source_mtime_ns,
                            source_size, cache_created, cache_modified
                        ) VALUES (?, ?, ?, 0, 0, 'now', 'now')
                        """,
                        [
                            ("episode-yes.md", "episode-yes.mp4", "2026-01-02"),
                            ("episode-no.md", "episode-no.mp4", "Yes"),
                        ],
                    )
            finally:
                connection.close()

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(
                    media_root,
                    content_root=content_root,
                    published=True,
                )
            published_rows = {
                line.split("\t", 1)[0]
                for line in output.getvalue().splitlines()[1:]
            }
            self.assertEqual(
                published_rows, {"media-yes.md", "episode-yes.md"}
            )
            published_dates = {
                line.split("\t", 1)[0]: line.split("\t")[-1]
                for line in output.getvalue().splitlines()[1:]
            }
            self.assertEqual(
                published_dates,
                {
                    "media-yes.md": "2026-01-02",
                    "episode-yes.md": "2026-01-02",
                },
            )

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(
                    media_root,
                    content_root=content_root,
                    published=False,
                )
            unpublished_rows = {
                line.split("\t", 1)[0]
                for line in output.getvalue().splitlines()[1:]
            }
            self.assertEqual(
                unpublished_rows, {"media-no.md", "episode-no.md"}
            )

    def test_publish_alias_is_not_supported(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            error_output = io.StringIO()
            with (
                patch.object(
                    MODULE.sys,
                    "argv",
                    [
                        "inventory.py",
                        "--media-root",
                        temp_dir,
                        "--content-root",
                        temp_dir,
                        "--publish",
                        "true",
                    ],
                ),
                redirect_stderr(error_output),
            ):
                with self.assertRaises(SystemExit) as error:
                    MODULE.main()

        self.assertEqual(error.exception.code, 2)
        self.assertIn("unrecognized arguments: --publish", error_output.getvalue())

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
                "plain.md\t0:20:00\t\tN/A\t", output.getvalue()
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
