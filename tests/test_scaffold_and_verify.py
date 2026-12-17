import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import scaffold_project as scaffold
import verify_checkpoint as verify


def demo_plan():
    return {
        "title": "Demo Project",
        "source_url": "https://www.youtube.com/watch?v=abc123",
        "creator": "Someone",
        "outcome": "a demo",
        "concepts": [{"name": "Loops", "explanation": "Repeating work."}],
        "steps": [
            {
                "title": "Setup",
                "start_seconds": 65,
                "summary": "Set it up.",
                "actions": ["Create main.py"],
                "commands": ["python3 main.py"],
                "files": [{"path": "main.py", "content": "# TODO\n"}],
                "checkpoint": "main.py uses argparse",
                "checkpoint_checks": [
                    {"type": "file_contains", "path": "starter/main.py",
                     "contains": "argparse"}
                ],
            },
            {
                "title": "Manual step",
                "start_seconds": 600,
                "summary": "Look at the page.",
                "checkpoint": "The page loads",
                "checkpoint_checks": [],
            },
        ],
        "break_challenges": [{
            "title": "Break the loop", "concept": "Loops",
            "setup": "Delete the increment.", "symptom": "Infinite loop.",
            "hints": ["Check the counter."], "solution": "Restore it.",
        }],
        "rebuild": {"goal": "Rebuild it.", "hints": ["Start with comments."]},
        "quiz": [{"question": "Why loops?", "answer": "Repetition."}],
    }


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "project"

    def tearDown(self):
        self.tmp.cleanup()

    def test_generates_full_watch_build_break_rebuild_tree(self):
        written = scaffold.scaffold(demo_plan(), self.out)
        names = {str(p.relative_to(self.out)) for p in written}
        for expected in [
            "README.md", "steps/01-setup.md", "steps/02-manual-step.md",
            "starter/main.py", "challenges/break-it.md",
            "challenges/rebuild.md", "quiz.md", "flashcards.tsv",
            "progress.html", "checkpoints.json",
        ]:
            self.assertIn(expected, names)
            self.assertTrue((self.out / expected).is_file())

    def test_content_is_filled_and_linked(self):
        scaffold.scaffold(demo_plan(), self.out)
        readme = (self.out / "README.md").read_text()
        self.assertIn("Watch → Build → Break → Rebuild", readme)
        self.assertIn("https://github.com/MOSTRE/tube2repo", readme)
        self.assertIn("t=65s", readme)
        step = (self.out / "steps/01-setup.md").read_text()
        self.assertIn("verify this", step)
        self.assertIn("Checkpoint", step)
        break_it = (self.out / "challenges/break-it.md").read_text()
        self.assertIn("<details>", break_it)
        self.assertIn("Predict first", break_it)
        rebuild = (self.out / "challenges/rebuild.md").read_text()
        self.assertIn("Hint 1", rebuild)
        progress = (self.out / "progress.html").read_text()
        self.assertIn("Demo Project", progress)
        self.assertIn("Break it", progress)
        self.assertNotIn("{{", progress)
        flashcards = (self.out / "flashcards.tsv").read_text()
        self.assertIn("\t", flashcards)  # generated from concepts
        payload = json.loads((self.out / "checkpoints.json").read_text())
        self.assertEqual(len(payload["checkpoints"]), 2)

    def test_refuses_overwrite_without_force(self):
        scaffold.scaffold(demo_plan(), self.out)
        with self.assertRaises(scaffold.PlanError):
            scaffold.scaffold(demo_plan(), self.out)
        # --force regenerates
        scaffold.scaffold(demo_plan(), self.out, force=True)

    def test_rejects_unsafe_starter_path(self):
        plan = demo_plan()
        plan["steps"][0]["files"] = [{"path": "../evil.py", "content": "x"}]
        with self.assertRaises(scaffold.PlanError):
            scaffold.scaffold(plan, self.out)

    def test_rejects_step_without_checkpoint(self):
        plan = demo_plan()
        del plan["steps"][0]["checkpoint"]
        with self.assertRaises(scaffold.PlanError):
            scaffold.scaffold(plan, self.out)

    def test_rejects_unknown_check_type(self):
        plan = demo_plan()
        plan["steps"][0]["checkpoint_checks"] = [
            {"type": "run_command", "path": "starter/main.py"}
        ]
        with self.assertRaises(scaffold.PlanError):
            scaffold.scaffold(plan, self.out)


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "project"
        scaffold.scaffold(demo_plan(), self.out)

    def tearDown(self):
        self.tmp.cleanup()

    def test_fresh_project_fails_until_learner_builds(self):
        results = verify.verify(self.out)
        self.assertIs(results[0]["passed"], False)   # stub lacks argparse
        self.assertIsNone(results[1]["passed"])      # manual checkpoint
        self.assertEqual(verify.main([str(self.out)]), 1)

    def test_passes_after_learner_completes_step(self):
        (self.out / "starter/main.py").write_text("import argparse\n")
        results = verify.verify(self.out)
        self.assertIs(results[0]["passed"], True)
        self.assertEqual(verify.main([str(self.out)]), 0)

    def test_missing_manifest_is_clear_error(self):
        empty = Path(self.tmp.name) / "empty"
        empty.mkdir()
        with self.assertRaises(verify.VerifyError):
            verify.verify(empty)
        self.assertEqual(verify.main([str(empty)]), 2)

    def test_json_mode(self):
        self.assertEqual(verify.main([str(self.out), "--json"]), 1)


if __name__ == "__main__":
    unittest.main()
