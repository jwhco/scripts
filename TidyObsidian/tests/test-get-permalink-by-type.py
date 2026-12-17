import importlib.util
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path


SCRIPT_PATH = Path(__file__).parents[1] / "get-permalink-by-type.py"
SPEC = importlib.util.spec_from_file_location("get_permalink_by_type", SCRIPT_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GetPermalinkByTypeTest(unittest.TestCase):
    def test_filters_by_platform(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "spreaker.md").write_text(
                "---\n"
                "type: Podcast\n"
                "channel: ISR\n"
                "platform: Spreaker\n"
                "permalink: https://www.spreaker.com/episode/49780953\n"
                "---\n",
                encoding="utf-8",
            )
            (root / "youtube.md").write_text(
                "---\n"
                "type: Podcast\n"
                "channel: ISR\n"
                "platform: YouTube\n"
                "permalink: https://youtu.be/shgRvqyAlHc\n"
                "---\n",
                encoding="utf-8",
            )

            frame = MODULE.build_inventory(
                root,
                yaml_type="Podcast",
                channel="ISR",
                platform="Spreaker",
                workers=1,
            )

            self.assertEqual(len(frame), 1)
            self.assertEqual(frame.loc[0, "platform"], "Spreaker")

    def test_extracts_filtered_permalink_and_canonical(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "post.md").write_text(
                "---\n"
                "type: Post\n"
                "channel: ABR\n"
                "catalog: A1234B\n"
                "permalink: https://example.com/posts/one/?utm_source=test&utm_medium=rss\n"
                "canonical: https://example.com/posts/canonical\n"
                "---\n"
                "Body text.\n",
                encoding="utf-8",
            )

            frame = MODULE.build_inventory(
                root,
                yaml_type="post",
                channel="abr",
                catalog="A1234B",
                all_urls=False,
                workers=1,
            )

            self.assertEqual(len(frame), 2)
            self.assertEqual(
                set(frame["domain"]),
                {"example.com"},
            )
            self.assertEqual(frame.loc[0, "utm_source"], "test")
            self.assertTrue((root / ".tidyobsidian" / "url-inventory.csv").is_file())

    def test_all_urls_is_bound_by_yaml_filters(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "note.md").write_text(
                "---\n"
                "type: Post\n"
                "channel: ABR\n"
                "---\n"
                "See https://example.com/article and https://example.org/other.\n",
                encoding="utf-8",
            )

            frame = MODULE.build_inventory(
                root,
                channel="ABR",
                all_urls=True,
                workers=1,
            )

            self.assertEqual(
                set(frame["url"]),
                {"https://example.com/article", "https://example.org/other"},
            )

    def test_standardize_url_rejects_incomplete_url(self):
        self.assertIsNone(MODULE.standardize_url("example.com/article"))
        self.assertEqual(
            MODULE.standardize_url("HTTPS://Example.COM/article/?utm_source=test"),
            "https://example.com/article?utm_source=test",
        )

    def test_resolves_vault_relative_to_running_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / ".obsidian").mkdir()
            subdirectory = root / "notes"
            subdirectory.mkdir()
            previous = Path.cwd()
            try:
                os.chdir(subdirectory)
                resolved = MODULE.resolve_vault_root()
            finally:
                os.chdir(previous)

            self.assertEqual(resolved, root)

    def test_cache_stores_vault_relative_file_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            note = root / "notes" / "post.md"
            note.parent.mkdir()
            note.write_text(
                "---\n"
                "type: Post\n"
                "permalink: https://example.com/posts/one\n"
                "---\n",
                encoding="utf-8",
            )

            frame = MODULE.build_inventory(root, yaml_type="Post", workers=1)

            self.assertEqual(frame.loc[0, "file"], "notes/post.md")
            self.assertEqual(
                frame.loc[0, "file_key"],
                MODULE.filename_key("notes/post.md"),
            )

    def test_cache_keys_distinguish_same_filename_in_different_directories(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            for directory, url in (
                ("notes", "https://example.com/notes"),
                ("drafts", "https://example.com/drafts"),
            ):
                path = root / directory / "post.md"
                path.parent.mkdir()
                path.write_text(
                    f"---\npermalink: {url}\n---\n",
                    encoding="utf-8",
                )

            frame = MODULE.build_inventory(root, workers=1)

            self.assertEqual(len(frame["file_key"].unique()), 2)
            self.assertEqual(
                set(frame["file_key"]),
                {
                    MODULE.filename_key("notes/post.md"),
                    MODULE.filename_key("drafts/post.md"),
                },
            )

    def test_cache_key_is_stable_when_file_contents_are_updated(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            note = root / "post.md"
            note.write_text(
                "---\npermalink: https://example.com/old\n---\n",
                encoding="utf-8",
            )
            initial = MODULE.build_inventory(root, workers=1)

            note.write_text(
                "---\npermalink: https://example.com/new\n---\n",
                encoding="utf-8",
            )
            stat = note.stat()
            os.utime(note, (stat.st_atime, stat.st_mtime + 10))
            updated = MODULE.build_inventory(root, workers=1)

            self.assertEqual(set(updated["url"]), {"https://example.com/new"})
            self.assertEqual(initial.loc[0, "file_key"], updated.loc[0, "file_key"])

    def test_load_cache_adds_key_to_legacy_cache(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_path = Path(temp_dir) / "legacy.csv"
            MODULE.pd.DataFrame([{
                "file": "notes/post.md",
                "file_modified": datetime.now(timezone.utc).isoformat(),
            }]).to_csv(cache_path, index=False)

            cache = MODULE.load_cache(cache_path)

            self.assertEqual(
                cache.iloc[0]["file_key"],
                MODULE.filename_key("notes/post.md"),
            )

    def test_limit_stops_after_requested_records_without_writing_partial_cache(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "first.md").write_text(
                "---\n"
                "permalink: https://example.com/one\n"
                "canonical: https://example.com/two\n"
                "---\n",
                encoding="utf-8",
            )
            (root / "second.md").write_text(
                "---\n"
                "permalink: https://example.com/three\n"
                "---\n",
                encoding="utf-8",
            )

            limited = MODULE.build_inventory(root, workers=1, limit=1)
            cache_path = root / ".tidyobsidian" / "url-inventory.csv"

            self.assertEqual(len(limited), 1)
            self.assertFalse(cache_path.exists())

            complete = MODULE.build_inventory(root, workers=1)

            self.assertEqual(len(complete), 3)
            self.assertTrue(cache_path.is_file())

    def test_limit_can_reuse_cached_entries(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "first.md").write_text(
                "---\n"
                "permalink: https://example.com/one\n"
                "---\n",
                encoding="utf-8",
            )
            (root / "second.md").write_text(
                "---\n"
                "permalink: https://example.com/two\n"
                "---\n",
                encoding="utf-8",
            )
            MODULE.build_inventory(root, workers=1)
            cache_path = root / ".tidyobsidian" / "url-inventory.csv"
            original_cache = cache_path.read_text(encoding="utf-8")

            limited = MODULE.build_inventory(root, workers=1, limit=1)

            self.assertEqual(len(limited), 1)
            self.assertEqual(cache_path.read_text(encoding="utf-8"), original_cache)

    def test_zero_limit_returns_no_records_without_creating_cache(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "note.md").write_text(
                "---\n"
                "permalink: https://example.com/one\n"
                "---\n",
                encoding="utf-8",
            )

            frame = MODULE.build_inventory(root, limit=0)

            self.assertTrue(frame.empty)
            self.assertFalse((root / ".tidyobsidian" / "url-inventory.csv").exists())

    def test_report_defaults_to_unique_urls(self):
        frame = MODULE.pd.DataFrame({
            "url": [
                "https://example.com/two",
                "https://example.com/one",
                "https://example.com/two",
            ],
        })
        output = io.StringIO()

        with redirect_stdout(output):
            MODULE.print_report(frame)

        self.assertEqual(
            output.getvalue(),
            "https://example.com/one\nhttps://example.com/two\n",
        )

    def test_report_can_print_selected_cache_columns(self):
        frame = MODULE.pd.DataFrame({
            "url": ["https://example.com/one"],
            "domain": ["example.com"],
            "source": ["yaml"],
        })
        output = io.StringIO()

        with redirect_stdout(output):
            MODULE.print_report(frame, ["url", "domain", "source"])

        self.assertIn("url", output.getvalue())
        self.assertIn("domain", output.getvalue())
        self.assertIn("source", output.getvalue())
        self.assertIn("https://example.com/one", output.getvalue())


if __name__ == "__main__":
    unittest.main()
