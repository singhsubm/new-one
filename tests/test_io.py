import tempfile
import unittest
from pathlib import Path

from agent_eval.io import load_attempts, load_tasks, to_markdown
from agent_eval.scoring import score_runs


class IOTests(unittest.TestCase):
    def test_example_data_loads_and_renders_markdown(self):
        root = Path(__file__).resolve().parents[1]
        tasks = load_tasks(root / "examples" / "tasks.jsonl")
        attempts = load_attempts(root / "examples" / "attempts.jsonl")
        report = score_runs(tasks, attempts)
        markdown = to_markdown(report)
        self.assertEqual(report["summary"]["tasks_defined"], 2)
        self.assertIn("## By model", markdown)
        self.assertIn("Data-quality diagnostics", markdown)

    def test_invalid_jsonl_reports_line_number(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.jsonl"
            path.write_text('{not json}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "bad.jsonl:1"):
                load_tasks(path)


if __name__ == "__main__":
    unittest.main()
