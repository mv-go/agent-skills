import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/mac-storage-cleanup/scripts/project_review.py"
spec = importlib.util.spec_from_file_location("project_review", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
review = module.review

DATA = (b"worktree /repo\0HEAD a\0branch refs/heads/main\0\0"
        b"worktree /repo/.trees/a b\n1\0HEAD b\0detached\0locked busy\0\0"
        b"worktree /old\0HEAD c\0prunable gone\0\0")


class ProjectReviewTest(unittest.TestCase):
    def test_deepest_match_and_unmatched(self):
        result = review(DATA, [
            {"app": "claude", "cwd": "/repo/.trees/a b\n1/src", "title": "private"},
            {"app": "codex", "cwd": "/repo", "archived": True},
            {"app": "codex", "cwd": "/repo-other"},
        ])
        primary, linked, missing = result["worktrees"]
        self.assertEqual(primary["flags"], ["primary"])
        self.assertEqual(primary["references"], [{"app": "codex", "archived": True}])
        self.assertEqual(linked["references"], [{"app": "claude", "archived": False}])
        self.assertEqual(linked["flags"], ["detached", "locked"])
        self.assertEqual(missing["flags"], ["prunable"])
        self.assertEqual(result["unmatched"], ["/repo-other"])
        self.assertNotIn("private", str(result))

    def test_reject_incomplete_or_ambiguous_input(self):
        for data in (b"", DATA[:-1], DATA + DATA, b"HEAD x\0\0"):
            with self.assertRaises(ValueError):
                review(data, [])
        for cwd in (None, "relative", "/repo/../other", "//mount", "/x//y", "/"):
            with self.assertRaises(ValueError):
                review(DATA, [{"app": "codex", "cwd": cwd}])
        with self.assertRaises(ValueError):
            review(DATA, [{"app": "unknown", "cwd": "/repo"}])
