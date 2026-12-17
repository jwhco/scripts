import importlib.util
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "build-podcast-syndication.py"
SPEC = importlib.util.spec_from_file_location("build_podcast_syndication", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class BuildPodcastSyndicationTests(unittest.TestCase):
    def test_spreaker_episode_id_from_numeric_url(self):
        metadata = {"platform": ["Spreaker"]}
        value = MODULE.extract_platform_value(
            "Spreaker",
            "https://www.spreaker.com/episode/49780953",
            metadata,
        )
        self.assertEqual(value, "49780953")

    def test_spreaker_episode_id_from_slug_url(self):
        metadata = {"platform": ["Spreaker"]}
        value = MODULE.extract_platform_value(
            "Spreaker",
            "https://www.spreaker.com/episode/"
            "one-exercise-that-guarantees-better-copy-conversion--53412860",
            metadata,
        )
        self.assertEqual(value, "53412860")

    def test_spreaker_episode_id_prefers_existing_metadata(self):
        metadata = {"platform": ["Spreaker"], "spreaker": "56980702"}
        value = MODULE.extract_platform_value(
            "Spreaker",
            "https://www.spreaker.com/episode/49780953",
            metadata,
        )
        self.assertEqual(value, "56980702")

    def test_spreaker_without_episode_id_preserves_permalink_fallback(self):
        permalink = "https://www.spreaker.com/show/example"
        value = MODULE.extract_platform_value("Spreaker", permalink, {})
        self.assertEqual(value, permalink)

    def test_spreaker_still_creates_syndication_sidecar(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            episode = root / "episode.md"
            episode.write_text(
                "---\n"
                "type: Podcast\n"
                "platform: Spreaker\n"
                "permalink: https://www.spreaker.com/episode/49780953\n"
                "---\n",
                encoding="utf-8",
            )
            (root / "content-note.md").write_text(
                "---\n"
                "type: Article\n"
                "canonical: https://www.spreaker.com/episode/49780953\n"
                "---\n",
                encoding="utf-8",
            )
            MODULE.update_cache(root, MODULE.scan_documents(root, workers=1))

            with patch("sys.argv", [
                "build-podcast-syndication.py",
                "--vault-root", str(root),
                "--platform", "Spreaker",
                "--limit", "10",
            ]):
                result = MODULE.main()

            self.assertEqual(result, 0)
            targets = [
                path for path in root.glob("*.md")
                if path.name not in {"episode.md", "content-note.md"}
            ]
            self.assertEqual(len(targets), 1)
            self.assertTrue(targets[0].is_file())
            metadata = MODULE.load_frontmatter(targets[0])
            self.assertEqual(metadata["type"], "Syndication")
            self.assertEqual(metadata["canonical"], "https://www.spreaker.com/episode/49780953")
            self.assertEqual(str(metadata["spreaker"]), "49780953")

    def test_existing_syndication_outside_cache_prevents_duplicate(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            canonical = "https://www.spreaker.com/episode/49780953"
            (root / "episode.md").write_text(
                f"---\ntype: Podcast\nplatform: Spreaker\npermalink: {canonical}\n---\n",
                encoding="utf-8",
            )
            (root / "manually-updated-sidecar.md").write_text(
                f"---\ntype: Syndication\ncanonical: {canonical}\npermalink: https://example.com/show-notes\n---\n",
                encoding="utf-8",
            )

            with patch("sys.argv", [
                "build-podcast-syndication.py",
                "--vault-root", str(root),
                "--platform", "Spreaker",
                "--limit", "10",
            ]):
                result = MODULE.main()

            self.assertEqual(result, 0)
            self.assertEqual(len(list(root.glob("*.md"))), 2)

    def test_create_syndication_in_episode_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            episode = root / "episodes" / "202610260101 Value Of Manure.md"
            episode.parent.mkdir()
            episode.write_text(
                "---\n"
                "tags:\n"
                "  - organic-farming\n"
                "  - soil-health\n"
                "  - compost\n"
                "author: Test Author\n"
                "date: 2026-10-26\n"
                "type: Podcast\n"
                "channel: PHM\n"
                "catalog: P123\n"
                "platform:\n"
                "  - YouTube\n"
                "youtube: shgRvqyAlHc\n"
                "permalink: https://prosperityhomestead.org/episode\n"
                "title: Value of Manure\n"
                "---\n",
                encoding="utf-8",
            )
            podcast = MODULE.scan_markdown(episode, root)
            target = MODULE.create_syndication(root, podcast, dry_run=False)

            self.assertIsNotNone(target)
            metadata = MODULE.load_frontmatter(target)
            self.assertEqual(metadata["type"], "Syndication")
            self.assertEqual(metadata["canonical"], "https://prosperityhomestead.org/episode")
            self.assertFalse(metadata["permalink"])
            self.assertEqual(metadata["channel"], "PHM")
            self.assertEqual(metadata["catalog"], "P123")
            self.assertEqual(metadata["youtube"], "shgRvqyAlHc")
            self.assertTrue(target.is_file())
            self.assertIn("date: 2026-", target.read_text(encoding="utf-8"))
            self.assertIn("permalink: ", target.read_text(encoding="utf-8"))
            self.assertNotIn("null", target.read_text(encoding="utf-8").lower())
            self.assertRegex(target.name, r"^\d{12} [A-Z]")
            self.assertTrue(target.name.endswith(" Value Of Manure.md"))

    def test_dry_run_does_not_write(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            episode = root / "source.md"
            episode.write_text(
                "---\n"
                "type: Podcast\n"
                "permalink: https://jwhco.com/episode\n"
                "channel: FMD\n"
                "tags:\n"
                "  - video\n"
                "---\n",
                encoding="utf-8",
            )
            podcast = MODULE.scan_markdown(episode, root)
            target = MODULE.create_syndication(root, podcast, dry_run=True)

            self.assertIsNotNone(target)
            self.assertFalse(target.exists())

    def test_filename_key_is_selected_at_write_time(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            episode = root / "202610260101 Value Of Manure.md"
            episode.write_text(
                "---\n"
                "type: Podcast\n"
                "permalink: https://jwhco.com/episode\n"
                "channel: FMD\n"
                "---\n",
                encoding="utf-8",
            )
            podcast = MODULE.scan_markdown(episode, root)

            first = MODULE.create_syndication(root, podcast, dry_run=False)
            second = MODULE.create_syndication(root, podcast, dry_run=False)

            self.assertRegex(first.name, r"^\d{12} ")
            self.assertRegex(second.name, r"^\d{12} ")
            self.assertNotEqual(first.name[:12], second.name[:12])
            self.assertEqual(first.name[:8], second.name[:8])
            now = datetime.now(MODULE.timezone.utc)
            first_sequence = int(first.name[8:12])
            second_sequence = int(second.name[8:12])
            seed = int(now.strftime("%H%M"))
            self.assertGreaterEqual(first_sequence, seed)
            self.assertEqual(second_sequence, first_sequence + 1)
            self.assertEqual(first.name[13:], "Value Of Manure.md")
            self.assertEqual(second.name[13:], "Value Of Manure.md")

    def test_sequence_starts_at_current_hour_and_minute(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            episode = root / "202610260101 Value Of Manure.md"
            episode.write_text(
                "---\n"
                "type: Podcast\n"
                "permalink: https://jwhco.com/episode\n"
                "channel: FMD\n"
                "---\n",
                encoding="utf-8",
            )
            podcast = MODULE.scan_markdown(episode, root)

            target = MODULE.create_syndication(root, podcast, dry_run=False)
            seed = datetime.now(MODULE.timezone.utc).strftime("%H%M")

            self.assertGreaterEqual(int(target.name[8:12]), int(seed))

    def test_duplicate_canonical_is_reported_by_audit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            podcast_path = root / "podcast.md"
            first = root / "one.md"
            second = root / "two.md"
            podcast_path.write_text(
                "---\ntype: Podcast\nchannel: FMD\ncatalog: C1\n"
                "permalink: https://jwhco.com/episode\n---\n",
                encoding="utf-8",
            )
            for path in (first, second):
                path.write_text(
                    "---\ntype: Syndication\nchannel: FMD\ncatalog: C1\n"
                    "canonical: https://jwhco.com/episode\n---\n",
                    encoding="utf-8",
                )
            documents = MODULE.scan_documents(root, workers=1)

            exit_code = MODULE.audit(root, documents, None, None, None)

            self.assertEqual(exit_code, 1)


if __name__ == "__main__":
    unittest.main()
