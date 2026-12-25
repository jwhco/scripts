import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "PodcastHelper" / "inventory.py"
SPEC = importlib.util.spec_from_file_location("inventory_episode_cache", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class EpisodeCacheTests(unittest.TestCase):
    def test_sidecar_reader_safe_loads_front_matter_without_reading_body(self):
        class FrontMatterOnlyReader:
            def __init__(self):
                self.lines = [
                    "---\n",
                    "type: Podcast\n",
                    "metadata:\n",
                    "  score: 3\n",
                    "---\n",
                ]

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return None

            def __iter__(self):
                while self.lines:
                    yield self.lines.pop(0)
                raise AssertionError("reader consumed Markdown body")

            def readline(self):
                if not self.lines:
                    raise AssertionError("reader consumed Markdown body")
                return self.lines.pop(0)

        reader = FrontMatterOnlyReader()
        with patch.object(Path, "open", return_value=reader):
            metadata = MODULE.parse_sidecar(Path("episode.md"))
        self.assertEqual(metadata, {"type": "Podcast", "metadata": {"score": 3}})

    def test_malformed_sidecar_front_matter_is_reported(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            sidecar = Path(temp_dir) / "episode.md"
            sidecar.write_text(
                "---\ntype: [Podcast\n---\nbody\n", encoding="utf-8"
            )
            with self.assertRaises(MODULE.FrontMatterError):
                MODULE.parse_sidecar(sidecar)

    def test_refresh_adds_and_changes_rows_and_remove_deletes(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            content_root = Path(temp_dir)
            sidecar = content_root / "episode.md"
            sidecar.write_text(
                "---\n"
                "type: Podcast\n"
                "filename: source-video\n"
                "published: 2026-01-02\n"
                "permalink: https://example.com/episode\n"
                "channel: Example\n"
                "catalog: C1\n"
                "tags: [audio, published]\n"
                "---\n",
                encoding="utf-8",
            )

            self.assertEqual(MODULE.refresh_episode_cache(content_root), 0)
            cache_path = (
                content_root / ".podcasthelper" / "episode-cache.db"
            )
            connection = MODULE.episode_cache.connect_readonly(cache_path)
            try:
                row = MODULE.episode_cache.get_episode(connection, "episode.md")
                self.assertEqual(row["filename"], "source-video")
                self.assertEqual(row["type"], "Podcast")
                self.assertEqual(row["published"], "2026-01-02")
                self.assertEqual(row["tags"], "|audio|published|")
                original_created = row["cache_created"]
                self.assertEqual(
                    json.loads(row["extra_meta"])["catalog"], "C1"
                )
            finally:
                connection.close()

            sidecar.write_text(
                "---\ntype: Webinar\nfilename: changed-video\n---\n",
                encoding="utf-8",
            )
            self.assertEqual(MODULE.refresh_episode_cache(content_root), 0)
            connection = MODULE.episode_cache.connect(cache_path.parent.parent)
            try:
                row = MODULE.episode_cache.get_episode(connection, "episode.md")
                self.assertEqual(row["filename"], "changed-video")
                self.assertEqual(row["type"], "Webinar")
                self.assertEqual(row["cache_created"], original_created)
                MODULE.episode_cache.remove_episode(connection, "episode.md")
                self.assertIsNone(
                    MODULE.episode_cache.get_episode(connection, "episode.md")
                )
            finally:
                connection.close()

            self.assertEqual(MODULE.refresh_episode_cache(content_root), 0)
            sidecar.write_text("---\ntype: Notes\n---\n", encoding="utf-8")
            self.assertEqual(MODULE.refresh_episode_cache(content_root), 0)
            connection = MODULE.episode_cache.connect_readonly(cache_path)
            try:
                self.assertIsNone(
                    MODULE.episode_cache.get_episode(connection, "episode.md")
                )
            finally:
                connection.close()

    def test_inventory_refresh_honors_limit_and_ignores_hidden_content(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            content_root = Path(temp_dir)
            (content_root / "00.md").write_text("---\ntype: Notes\n---\n")
            (content_root / "a.md").write_text("---\ntype: Webinar\n---\n")
            (content_root / "b.md").write_text("---\ntype: Podcast\n---\n")
            (content_root / "proposal.md").write_text("---\ntype: Proposal\n---\n")
            (content_root / "transcript.md").write_text(
                "---\ntype: Transcript\n---\n"
            )
            (content_root / "Podcast-Template.md").write_text(
                "---\ntype: Podcast\n---\n"
            )
            templates = content_root / "Templates"
            templates.mkdir()
            (templates / "hidden-episode.md").write_text(
                "---\ntype: Podcast\n---\n"
            )
            hidden = content_root / ".private"
            hidden.mkdir()
            (hidden / "hidden.md").write_text("---\ntype: Podcast\n---\n")
            connection = MODULE.episode_cache.connect(content_root)
            try:
                with connection:
                    connection.executemany(
                        """
                        INSERT INTO episodes (
                            path, type, source_mtime_ns, source_size,
                            cache_created, cache_modified
                        ) VALUES (?, ?, 0, 0, 'old', 'old')
                        """,
                        [
                            ("old-proposal.md", "Proposal"),
                            ("old-transcript.md", "Transcript"),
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
                        "--content-root",
                        str(content_root),
                        "--limit",
                        "1",
                        "--refresh",
                        "--yaml-type",
                        "Podcast",
                    ],
                ),
                redirect_stdout(output),
            ):
                MODULE.main()

            connection = MODULE.episode_cache.connect_readonly(
                content_root / ".podcasthelper" / "episode-cache.db"
            )
            try:
                paths = [
                    row["path"]
                    for row in connection.execute(
                        "SELECT path FROM episodes ORDER BY path"
                    )
                ]
            finally:
                connection.close()
            self.assertEqual(paths, ["b.md"])
            self.assertIn("b.md", output.getvalue())
            self.assertNotIn(str(content_root), output.getvalue())

    def test_default_yaml_types_include_podcast_webinar_and_training(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            content_root = Path(temp_dir)
            for name, yaml_type in (
                ("podcast.md", "Podcast"),
                ("alternate.markdown", "Podcast"),
                ("webinar.md", "Webinar"),
                ("training.md", "Training"),
                ("short.md", "Short"),
            ):
                (content_root / name).write_text(
                    f"---\ntype: {yaml_type}\n---\n", encoding="utf-8"
                )

            self.assertEqual(MODULE.refresh_episode_cache(content_root), 0)
            connection = MODULE.episode_cache.connect_readonly(
                content_root / ".podcasthelper" / "episode-cache.db"
            )
            try:
                types = {
                    row["type"]
                    for row in connection.execute("SELECT type FROM episodes")
                }
                paths = {
                    row["path"]
                    for row in connection.execute("SELECT path FROM episodes")
                }
            finally:
                connection.close()
            self.assertEqual(types, {"Podcast", "Webinar", "Training"})
            self.assertIn("alternate.markdown", paths)


if __name__ == "__main__":
    unittest.main()
