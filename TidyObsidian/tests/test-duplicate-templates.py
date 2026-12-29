import io
import os
import runpy
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]


class DuplicateTemplatesTest(unittest.TestCase):
    def setUp(self):
        vault = tempfile.TemporaryDirectory()
        self.addCleanup(vault.cleanup)
        self.root = Path(vault.name)
        for name in (
            "Templates/202501011200 Note.md",
            "Work/Templates/Daily/202501011200 Note.md",
            "Notes/202501011200 Note.md",
            "Templates-old/202501011200 Note.md",
        ):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def test_block_scan_skips_template_directories_and_filenames(self):
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        Path("Daily Template.md").touch()
        Path("Notes/my-template-copy.markdown").touch()
        Path("Notes/keep.markdown").touch()
        subprocess.run(["git", "init", "-q"], check=True)
        subprocess.run(["git", "add", "-f", "."], check=True)

        scanner = runpy.run_path(str(SCRIPTS / "find-duplicate-blocks.py"))
        self.assertCountEqual(scanner["get_markdown_files"](), [
            "Notes/202501011200 Note.md",
            "Templates-old/202501011200 Note.md",
            "Notes/keep.markdown",
        ])

    def test_similar_filenames_still_reports_non_template_matches(self):
        scanner = runpy.run_path(str(SCRIPTS / "find-similar-filenames.py"))
        output = io.StringIO()
        with redirect_stdout(output):
            scanner["main"](self.root)
        files = [
            line.strip() for line in output.getvalue().splitlines()
            if line.endswith(".md")
        ]
        self.assertCountEqual(files, [
            str(self.root / "Notes/202501011200 Note.md"),
            str(self.root / "Templates-old/202501011200 Note.md"),
        ])

    def test_zettel_scan_skips_nested_and_top_level_templates(self):
        scanner = runpy.run_path(str(SCRIPTS / "find-zettel-duplicates.py"))
        files = scanner["find_markdown_files"](self.root)
        self.assertCountEqual(files, [
            str(self.root / "Notes/202501011200 Note.md"),
            str(self.root / "Templates-old/202501011200 Note.md"),
        ])


if __name__ == "__main__":
    unittest.main()
