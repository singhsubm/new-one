import unittest

from agent_eval.schema import RecordError, parse_attempt, parse_task


class SchemaTests(unittest.TestCase):
    def test_task_requires_unique_named_checks(self):
        with self.assertRaises(RecordError):
            parse_task({"task_id": "t1", "category": "python", "checks": [
                {"name": "same", "kind": "contains", "value": "a"},
                {"name": "same", "kind": "contains", "value": "b"}
            ]})

    def test_task_rejects_unsupported_check_kind(self):
        with self.assertRaises(RecordError):
            parse_task({"task_id": "t1", "category": "python", "checks": [
                {"name": "x", "kind": "magic", "value": "a"}
            ]})

    def test_attempt_requires_string_output(self):
        with self.assertRaises(RecordError):
            parse_attempt({"task_id": "t1", "model": "m1", "output": 123})

    def test_attempt_rejects_negative_duration(self):
        with self.assertRaises(RecordError):
            parse_attempt({
                "task_id": "t1", "model": "m1",
                "output": "ok", "duration_ms": -1
            })

    def test_attempt_accepts_optional_usage_metrics(self):
        parsed = parse_attempt({
            "task_id": "t1", "model": "m1", "output": "ok"
        })
        self.assertIsNone(parsed.duration_ms)
        self.assertEqual(parsed.run_id, "default")


if __name__ == "__main__":
    unittest.main()
