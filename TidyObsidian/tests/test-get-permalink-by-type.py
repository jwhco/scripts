import importlib.util
import os
import tempfile
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).parents[1] / "get-permalink-by-type.py"
SPEC = importlib.util.spec_from_file_location("get_permalink_by_type", SCRIPT_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GetPermalinkByTypeTest(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
