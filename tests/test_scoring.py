import unittest

from agent_eval.schema import parse_attempt, parse_task
from agent_eval.scoring import score_attempt, score_runs


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.task = parse_task({"task_id": "t1", "category": "python", "checks": [
            {"name": "contains-fix", "kind": "contains", "value": "sorted(values)", "weight": 2},
            {"name": "no-mutation", "kind": "not_contains", "value": "values.sort()", "weight": 1},
            {"name": "signature", "kind": "regex", "value": r"def normalize\(values\):", "weight": 1}
        ]})

    def test_all_checks_pass(self):
        attempt = parse_attempt({
            "task_id": "t1", "model": "m1",
            "output": "def normalize(values):\n return sorted(values)"
        })
        result = score_attempt(self.task, attempt)
        self.assertTrue(result["passed"])
        self.assertEqual(result["score"], 1.0)

    def test_partial_score_does_not_count_as_pass(self):
        attempt = parse_attempt({
            "task_id": "t1", "model": "m1",
            "output": "def normalize(values): values.sort()"
        })
        result = score_attempt(self.task, attempt)
        self.assertFalse(result["passed"])
        self.assertLess(result["score"], 1.0)

    def test_aggregation_reports_missing_and_unknown_attempts(self):
        other_task = parse_task({
            "task_id": "t2", "category": "security",
            "checks": [{"name": "guard", "kind": "contains", "value": "raise ValueError"}]
        })
        attempts = [
            parse_attempt({
                "task_id": "t1", "model": "m1",
                "output": "def normalize(values): return sorted(values)"
            }),
            parse_attempt({"task_id": "unknown", "model": "m1", "output": "x"})
        ]
        report = score_runs([self.task, other_task], attempts)
        self.assertEqual(report["summary"]["tasks_without_attempts"], 1)
        self.assertEqual(report["summary"]["unknown_attempts"], 1)
        self.assertEqual(report["summary"]["attempts_scored"], 1)

    def test_duplicate_task_ids_make_matching_attempt_ambiguous(self):
        duplicate = parse_task({
            "task_id": "t1", "category": "other",
            "checks": [{"name": "check", "kind": "equals", "value": "ok"}]
        })
        attempt = parse_attempt({
            "task_id": "t1", "model": "m1", "output": "ok"
        })
        report = score_runs([self.task, duplicate], [attempt])
        self.assertEqual(report["summary"]["duplicate_task_ids"], ["t1"])
        self.assertEqual(report["summary"]["ambiguous_attempts"], 1)
        self.assertEqual(report["summary"]["attempts_scored"], 0)


if __name__ == "__main__":
    unittest.main()
