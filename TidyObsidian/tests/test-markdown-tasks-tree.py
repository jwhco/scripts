import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).parents[1] / "markdown-tasks-tree.py"


def run_tree(*args, stdin=""):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPT_PATH), *args],
        input=stdin,
        encoding="utf-8",
        capture_output=True,
        check=True,
    ).stdout.splitlines()


class MarkdownTasksTreeTest(unittest.TestCase):
    def test_hashtag_selects_roots_by_whole_tag_and_keeps_dependents(self):
        tasks = (
            "- [ ] Plan #Project, draft [id:: a]\n"
            "- [ ] Review [dependsOn:: a] [id:: b]\n"
            "- [ ] Other #Projects\n"
            "- [ ] Separate #Project-Plan\n"
            "- [ ] Project in plain text\n"
        )
        for tag in ("Project", "project", "#PrOjEcT"):
            with self.subTest(tag=tag):
                self.assertEqual(run_tree("--hashtag", tag, "-", stdin=tasks), [
                    f"Showing 1 tasks with hashtag '{tag}'",
                    "[ ] Plan #Project, draft [id:: a]",
                    " └── [ ] Review [dependsOn:: a] [id:: b]",
                ])

    def test_hashtag_matches_hyphenated_tags(self):
        tasks = "- [ ] Plan #Project\n- [ ] Review #Other #Project-Plan.\n"
        self.assertEqual(run_tree("--hashtag", "project-plan", "-", stdin=tasks), [
            "Showing 1 tasks with hashtag 'project-plan'",
            "[ ] Review #Other #Project-Plan.",
        ])

    def test_outline_aligns_siblings_and_preserves_status_without_checkboxes(self):
        tasks = (
            "- [ ] Plan #demo [id:: a]\n"
            "- [/] Start [dependsOn:: a] [id:: b]\n"
            "- [ ] Next [dependsOn:: b] [id:: c]\n"
            "- [x] Done [dependsOn:: a] [id:: d]\n"
        )
        lines = run_tree("--outline", "--include-completed", "--hashtag", "demo", "-", stdin=tasks)
        self.assertEqual(lines[1:], [
            "```text",
            "Plan #demo [id:: a]",
            "├── Start [dependsOn:: a] [id:: b] (in progress)",
            "│   └── Next [dependsOn:: b] [id:: c]",
            "└── Done [dependsOn:: a] [id:: d] (done)",
            "```",
        ])
        self.assertEqual(run_tree("-", stdin="\n".join(lines)), ["Showing 0 tasks"])

    def test_outline_respects_depth_and_skips_empty_fences(self):
        tasks = "- [ ] Parent #demo [id:: a]\n- [ ] Child [dependsOn:: a] [id:: b]\n"
        lines = run_tree("--outline", "--max-depth", "1", "--hashtag", "demo", "-", stdin=tasks)
        self.assertEqual(lines[1:], ["```text", "Parent #demo [id:: a]", "```"])
        self.assertEqual(run_tree("--outline", "-", stdin="- [x] Done\n"), ["Showing 0 tasks"])

    def test_stdin_shows_open_and_in_progress_by_default(self):
        lines = run_tree("-", stdin="- [ ] Open\n- [/] Started\n- [x] Done\n")
        self.assertEqual(lines[0], "Showing 2 tasks")
        self.assertCountEqual(lines[1:], ["[ ] Open", "[/] Started"])

    def test_completed_tasks_do_not_count_toward_limit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            note = Path(temp_dir) / "tasks.md"
            note.write_text(
                "- [x] Done #demo\n- [ ] First #demo\n- [ ] Second #demo\n",
                encoding="utf-8",
            )
            lines = run_tree("--hashtag", "demo", "--limit", "1", str(note))
            self.assertEqual(lines, [
                "Showing top 1 of 2 tasks with hashtag 'demo'",
                "[ ] First #demo",
            ])

    def test_completed_dependents_are_optional_across_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "project.md").write_text("- [ ] Plan #demo [id:: a]\n", encoding="utf-8")
            (root / "tasks.md").write_text(
                "- [x] Done [dependsOn:: a] [id:: b]\n"
                "- [/] Started [dependsOn:: a] [id:: c]\n",
                encoding="utf-8",
            )
            args = ("--hashtag", "demo", str(root))
            lines = run_tree(*args)
            self.assertEqual(lines[1:], [
                "[ ] Plan #demo [id:: a]",
                " └── [/] Started [dependsOn:: a] [id:: c]",
            ])
            self.assertIn(" └── [x] Done [dependsOn:: a] [id:: b]",
                          run_tree("--include-completed", *args))

    def test_completed_only_input(self):
        tasks = "- [x] Done\n- [X] Finished\n"
        self.assertEqual(run_tree("-", stdin=tasks), ["Showing 0 tasks"])
        self.assertEqual(run_tree("--include-completed", "-", stdin=tasks),
                         ["Showing 2 tasks", "[x] Done", "[x] Finished"])


if __name__ == "__main__":
    unittest.main()
