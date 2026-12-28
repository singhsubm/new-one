# Agent Evaluation Toolkit

A dependency-free Python toolkit for validating coding-agent benchmark data and producing deterministic, inspectable score reports.

> **Scope:** This project demonstrates evaluation-data plumbing and weighted output checks. It is not a complete benchmark framework, does not execute submitted code, and cannot establish that a rubric is resistant to reward hacking. Task authors still need independent reference solutions, hidden tests, environment validation, and adversarial scorer calibration.

## Why this exists

Agent evaluations often fail for reasons that are easy to hide in a single aggregate number: malformed records, missing attempts, task-ID mismatches, duplicate definitions, partial rubric credit, or latency differences. This toolkit keeps those diagnostics visible alongside the score.

## Features

- Strict JSONL validation for task and attempt records.
- Weighted checks: `contains`, `not_contains`, `equals`, and regular-expression matches.
- Explicit distinction between **full task pass** and **partial weighted score**.
- Per-model and per-category metrics, mean latency, token usage fields, and data-quality diagnostics.
- JSON and Markdown report output.
- Standard-library unit tests and a GitHub Actions workflow.

## Requirements

- Python 3.10+
- No third-party runtime dependencies.

## Quick start

```bash
PYTHONPATH=src python -m agent_eval.cli validate --tasks examples/tasks.jsonl --attempts examples/attempts.jsonl

PYTHONPATH=src python -m agent_eval.cli score --tasks examples/tasks.jsonl --attempts examples/attempts.jsonl --json-out report.json --markdown-out report.md
```

Or install locally:

```bash
python -m pip install -e .
agent-eval validate --tasks examples/tasks.jsonl --attempts examples/attempts.jsonl
```

## Task record schema

Each line in `tasks.jsonl` is a JSON object:

```json
{
  "task_id": "python-001",
  "category": "python-correctness",
  "checks": [
    {"name": "returns-sorted-values", "kind": "contains", "value": "return sorted(values)", "weight": 2},
    {"name": "does-not-mutate-input", "kind": "not_contains", "value": "values.sort()", "weight": 1}
  ],
  "metadata": {"difficulty": "intermediate"}
}
```

Supported check kinds:

| Kind | Pass condition |
|---|---|
| `contains` | Expected substring occurs in output |
| `not_contains` | Forbidden substring does not occur in output |
| `equals` | Stripped output equals the expected value |
| `regex` | Expected regular expression matches output |

Every check has a unique name and positive weight. A task passes only when **all** checks pass; its weighted score remains available for diagnostics.

## Attempt record schema

Each line in `attempts.jsonl` is a JSON object with `task_id`, `model`, and `output`. Optional fields include `run_id`, `duration_ms`, `input_tokens`, `output_tokens`, and `metadata`.

## Reports

The JSON report includes:

- Overall task/attempt counts, pass rate, mean score, and latency.
- Per-model and per-category metrics.
- Missing tasks and attempts referencing unknown task IDs.
- Per-attempt check results and weighted scores.

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Evaluation design notes

1. Prefer outcome-based checks over fragile formatting matches.
2. Keep reference solutions and hidden grading assets out of agent-visible workspaces.
3. Test the scorer against a known-good reference, a no-op, and plausible near-misses.
4. Run repeated attempts when measuring stochastic models; do not over-interpret a single run.
5. Separate model failure, rubric weakness, infrastructure failure, and ambiguous task instructions.
6. Treat token/latency measurements as operational metrics, not correctness signals.

## Limitations

- Regex and substring checks are deterministic but can be brittle; they do not prove semantic correctness.
- The toolkit does not sandbox or execute code.
- The toolkit does not implement statistical confidence intervals or significance tests.
- Duplicate task IDs are surfaced in reports; authors should fix them before interpreting results.
- Do not commit private client tasks, hidden graders, answer keys, credentials, or restricted data.

## Provenance

Created as an independent, public demonstration of evaluation-data validation and reporting. It does not include private client benchmark tasks or restricted grader assets.

## License

MIT. See [LICENSE](LICENSE).
