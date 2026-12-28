"""Outcome-focused scoring for task and model-attempt records."""

from __future__ import annotations

import re
import statistics
from collections import Counter, defaultdict
from typing import Iterable

from .schema import Attempt, Task


def _check_passes(kind: str, expected: str, output: str) -> bool:
    if kind == "contains":
        return expected in output
    if kind == "not_contains":
        return expected not in output
    if kind == "equals":
        return output.strip() == expected
    if kind == "regex":
        try:
            return re.search(expected, output, flags=re.MULTILINE) is not None
        except re.error:
            return False
    return False


def score_attempt(task: Task, attempt: Attempt) -> dict:
    """Score one attempt using explicit weighted output checks.

    A task passes only when every declared check passes. Partial weighted
    credit is retained for diagnosis, not treated as successful completion.
    """
    check_results = []
    total_weight = sum(check.weight for check in task.checks)
    earned_weight = 0.0

    for check in task.checks:
        passed = _check_passes(check.kind, check.value, attempt.output)
        if passed:
            earned_weight += check.weight
        check_results.append({
            "name": check.name,
            "kind": check.kind,
            "passed": passed,
            "weight": check.weight,
        })

    score = earned_weight / total_weight if total_weight else 0.0
    return {
        "task_id": task.task_id,
        "category": task.category,
        "model": attempt.model,
        "run_id": attempt.run_id,
        "passed": all(item["passed"] for item in check_results),
        "score": round(score, 6),
        "duration_ms": attempt.duration_ms,
        "input_tokens": attempt.input_tokens,
        "output_tokens": attempt.output_tokens,
        "checks": check_results,
    }


def score_runs(tasks: Iterable[Task], attempts: Iterable[Attempt]) -> dict:
    """Score attempts while isolating duplicate and unknown task identifiers."""
    task_list = list(tasks)
    attempt_list = list(attempts)
    counts = Counter(task.task_id for task in task_list)
    duplicate_task_ids = sorted(task_id for task_id, count in counts.items() if count > 1)
    ambiguous_ids = set(duplicate_task_ids)

    # A duplicated ID is ambiguous: do not silently choose one task definition.
    task_by_id = {
        task.task_id: task
        for task in task_list
        if counts[task.task_id] == 1
    }
    results = []
    unknown_attempts = []
    ambiguous_attempts = []
    attempts_per_task: dict[str, int] = defaultdict(int)

    for attempt in attempt_list:
        if attempt.task_id in ambiguous_ids:
            ambiguous_attempts.append({
                "task_id": attempt.task_id,
                "model": attempt.model,
                "run_id": attempt.run_id,
            })
            continue

        task = task_by_id.get(attempt.task_id)
        if task is None:
            unknown_attempts.append({
                "task_id": attempt.task_id,
                "model": attempt.model,
                "run_id": attempt.run_id,
            })
            continue

        attempts_per_task[attempt.task_id] += 1
        results.append(score_attempt(task, attempt))

    missing_tasks = [
        task_id for task_id in task_by_id
        if attempts_per_task[task_id] == 0
    ]

    by_model: dict[str, list[dict]] = defaultdict(list)
    by_category: dict[str, list[dict]] = defaultdict(list)
    for result in results:
        by_model[result["model"]].append(result)
        by_category[result["category"]].append(result)

    def aggregate(items: list[dict]) -> dict:
        durations = [
            item["duration_ms"] for item in items
            if item["duration_ms"] is not None
        ]
        return {
            "attempts": len(items),
            "pass_rate": round(
                sum(item["passed"] for item in items) / len(items), 6
            ) if items else 0.0,
            "mean_score": round(
                statistics.fmean(item["score"] for item in items), 6
            ) if items else 0.0,
            "mean_duration_ms": round(
                statistics.fmean(durations), 3
            ) if durations else None,
        }

    return {
        "summary": {
            "tasks_defined": len(task_list),
            "attempts_received": len(attempt_list),
            "attempts_scored": len(results),
            "tasks_without_attempts": len(missing_tasks),
            "unknown_attempts": len(unknown_attempts),
            "ambiguous_attempts": len(ambiguous_attempts),
            "duplicate_task_ids": duplicate_task_ids,
            **aggregate(results),
        },
        "by_model": {
            key: aggregate(value) for key, value in sorted(by_model.items())
        },
        "by_category": {
            key: aggregate(value) for key, value in sorted(by_category.items())
        },
        "missing_tasks": missing_tasks,
        "unknown_attempts": unknown_attempts,
        "ambiguous_attempts": ambiguous_attempts,
        "results": results,
    }
