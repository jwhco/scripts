"""Regression tests for related-link sections in duplicate scans."""

import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from multiprocessing.pool import ThreadPool
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).parents[1] / "find-duplicate-blocks.py"
SPEC = importlib.util.spec_from_file_location("find_duplicate_blocks", SCRIPT)
scanner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scanner)


class DuplicateWikilinksTest(unittest.TestCase):
    def scan(self, first, second, ignore=True):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / "alpha.md", Path(tmp) / "beta.md"]
            for path, content in zip(paths, (first, second)):
                path.write_text(content, encoding="utf-8")
            with (
                patch.object(scanner, "Pool", ThreadPool),
                patch.object(scanner, "effective_cpu_count", return_value=2),
                redirect_stdout(io.StringIO()),
            ):
                return scanner.find_duplicates(paths, 5, 0.9, ignore_wikilink=ignore)

    def test_distinct_related_lists_are_not_duplicate_empty_notes(self):
        first = "## Related\n- See [[202405311442 First topic]]\n"
        second = "## Related\n- See [[202405311443 Other topic]]\n"
        self.assertEqual(({}, []), self.scan(first, second))

    def test_shared_link_list_does_not_form_a_duplicate_block(self):
        links = "".join(f"- See [[Topic number {i}]]\n" for i in range(5))
        first = "Apple orchards grow beside the river.\n" + links
        second = "Volcano craters form in remote islands.\n" + links
        self.assertEqual(1, len(self.scan(first, second, ignore=False)[1]))
        self.assertEqual(({}, []), self.scan(first, second))

    def test_identical_prose_still_counts_as_a_whole_file_duplicate(self):
        text = "The survey found several mature trees in this district.\n"
        whole, blocks = self.scan(text + "- See [[Oak]]", text + "- See [[Elm]]")
        self.assertEqual([2], [len(group) for group in whole.values()])
        self.assertEqual([], blocks)

    def test_meaningful_shared_block_still_matches(self):
        prose = "".join(
            f"The elevation measured at this point is {i} meters.\n" for i in range(5)
        )
        first = "The canyon trail begins by a campsite.\n" + prose
        second = "Boats depart from the eastern dock.\n" + prose
        whole, blocks = self.scan(first, second)
        self.assertEqual({}, whole)
        self.assertEqual([prose.rstrip()], [block for block, _ in blocks])


if __name__ == "__main__":
    unittest.main()
