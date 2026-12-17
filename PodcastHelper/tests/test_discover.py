import csv
import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "discover.py"
SPEC = importlib.util.spec_from_file_location("discover", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DiscoverCacheTests(unittest.TestCase):
    def test_update_cache_reconciles_references_without_deleting_media(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            existing_media = root / "existing.mp4"
            existing_media.write_bytes(b"media remains unchanged")
            (root / "existing.md").write_text(
                "---\nfilename: existing.mp4\n---\n", encoding="utf-8"
            )
            missing_sidecar_media = root / "missing-sidecar.mp4"
            missing_sidecar_media.write_bytes(b"also remains unchanged")
            unindexed_media = root / "unindexed.mp4"
            unindexed_media.write_bytes(b"not added during cache update")
            stale_sidecar = root / "deleted-media.md"
            stale_sidecar.write_text("Keep this file.", encoding="utf-8")

            index = root / "index.csv"
            with index.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["path", "minutes", "sidecar"])
                writer.writerow(["existing.mp4", "1200", "existing.md"])
                writer.writerow([
                    "missing-sidecar.mp4", "1200", "missing-sidecar.md"
                ])
                writer.writerow(["deleted-media.mp4", "1200", "deleted-media.md"])

            output = io.StringIO()
            with patch.object(MODULE, "ffprobe_duration", return_value=1234) as probe:
                with redirect_stdout(output):
                    result = MODULE.discover(
                        root,
                        min_duration=600,
                        index_file=index,
                        update_cache=True,
                    )

            self.assertEqual(result, 0)
            self.assertEqual(probe.call_count, 1)
            self.assertIn("Removing missing media reference from cache", output.getvalue())
            self.assertEqual(existing_media.read_bytes(), b"media remains unchanged")
            self.assertEqual(
                missing_sidecar_media.read_bytes(), b"also remains unchanged"
            )
            self.assertEqual(stale_sidecar.read_text(encoding="utf-8"), "Keep this file.")
            self.assertTrue(unindexed_media.exists())
            self.assertTrue((root / "missing-sidecar.md").is_file())
            self.assertIn("duration: 0:20:34", (root / "missing-sidecar.md").read_text(
                encoding="utf-8"
            ))

            with index.open("r", newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                rows = list(reader)
            self.assertEqual(
                [row["path"] for row in rows],
                ["existing.mp4", "missing-sidecar.mp4"],
            )
            self.assertTrue(all(row["cacheupdate"] == date.today().isoformat() for row in rows))


if __name__ == "__main__":
    unittest.main()
