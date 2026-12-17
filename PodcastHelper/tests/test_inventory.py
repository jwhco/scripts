import csv
import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "inventory.py"
SPEC = importlib.util.spec_from_file_location("inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class InventoryTests(unittest.TestCase):
    def test_channel_filter_matches_sidecar_before_other_filters(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "unready.md").write_text("---\ntitle: Draft\n---\n", encoding="utf-8")
            (root / "other-channel.md").write_text(
                "---\nchannel: OTHER\n---\n", encoding="utf-8"
            )
            (root / "ready.md").write_text(
                "---\nchannel: \"PHM\"\n---\n", encoding="utf-8"
            )
            index = root / "index.csv"
            with index.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["path", "minutes", "sidecar"])
                writer.writerow(["unready.mp4", "not-a-duration", "unready.md"])
                writer.writerow(["other.mp4", "1200", "other-channel.md"])
                writer.writerow(["ready.mp4", "1200", "ready.md"])

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(root, index_file=index, channel="PHM")

            self.assertIn("ready.mp4", output.getvalue())
            self.assertNotIn("unready.mp4", output.getvalue())
            self.assertNotIn("other.mp4", output.getvalue())

    def test_without_channel_filter_preserves_inventory_behavior(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "unready.md").write_text("---\ntitle: Draft\n---\n", encoding="utf-8")
            index = root / "index.csv"
            with index.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["path", "minutes", "sidecar"])
                writer.writerow(["unready.mp4", "1200", "unready.md"])

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(root, index_file=index)

            self.assertIn("unready.mp4", output.getvalue())

    def test_missing_sidecar_reports_error_and_continues(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "ready.md").write_text(
                "---\nchannel: ABR\n---\n", encoding="utf-8"
            )
            index = root / "index.csv"
            with index.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["path", "minutes", "sidecar"])
                writer.writerow(["missing.mp4", "not-a-duration", "missing.md"])
                writer.writerow(["ready.mp4", "1200", "ready.md"])

            output = io.StringIO()
            with redirect_stdout(output):
                MODULE.list_inventory(root, index_file=index, channel="ABR")

            self.assertIn(f"File Not Found, {root / 'missing.md'}", output.getvalue())
            self.assertIn("ready.mp4", output.getvalue())


if __name__ == "__main__":
    unittest.main()
