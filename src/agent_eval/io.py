"""JSONL and report serialization helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from .schema import Attempt, RecordError, Task, parse_attempt, parse_task


def read_jsonl(path: str | Path, parser: Callable) -> list:
    source = Path(path)
    records = []
    with source.open("r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            if not raw_line.strip() or raw_line.lstrip().startswith("#"):
                continue
            try:
                payload = json.loads(raw_line)
            except json.JSONDecodeError as error:
                raise RecordError(
                    f"{source}:{line_number}: invalid JSON: {error.msg}"
                ) from error
            records.append(parser(payload, line=line_number))
    return records


def load_tasks(path: str | Path) -> list[Task]:
    return read_jsonl(path, parse_task)


def load_attempts(path: str | Path) -> list[Attempt]:
    return read_jsonl(path, parse_attempt)


def write_json(data: dict, path: str | Path) -> None:
    Path(path).write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def to_markdown(report: dict) -> str:
    summary = report["summary"]
    lines = [
        "# Agent evaluation report",
        "",
        "## Overall",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Tasks defined | {summary['tasks_defined']} |",
        f"| Attempts received | {summary['attempts_received']} |",
        f"| Attempts scored | {summary['attempts_scored']} |",
        f"| Pass rate | {summary['pass_rate']:.1%} |",
        f"| Mean weighted score | {summary['mean_score']:.3f} |",
        f"| Mean duration | {summary['mean_duration_ms'] if summary['mean_duration_ms'] is not None else 'n/a'} ms |",
        f"| Tasks without attempts | {summary['tasks_without_attempts']} |",
        f"| Unknown attempts | {summary['unknown_attempts']} |",
        f"| Ambiguous attempts | {summary['ambiguous_attempts']} |",
        "",
        "## By model",
        "",
        "| Model | Attempts | Pass rate | Mean score | Mean duration (ms) |",
        "|---|---:|---:|---:|---:|",
    ]

    for model, metrics in report["by_model"].items():
        duration = (
            metrics["mean_duration_ms"]
            if metrics["mean_duration_ms"] is not None else "n/a"
        )
        lines.append(
            f"| {model} | {metrics['attempts']} | "
            f"{metrics['pass_rate']:.1%} | {metrics['mean_score']:.3f} | "
            f"{duration} |"
        )

    lines.extend([
        "",
        "## By category",
        "",
        "| Category | Attempts | Pass rate | Mean score | Mean duration (ms) |",
        "|---|---:|---:|---:|---:|",
    ])

    for category, metrics in report["by_category"].items():
        duration = (
            metrics["mean_duration_ms"]
            if metrics["mean_duration_ms"] is not None else "n/a"
        )
        lines.append(
            f"| {category} | {metrics['attempts']} | "
            f"{metrics['pass_rate']:.1%} | {metrics['mean_score']:.3f} | "
            f"{duration} |"
        )

    lines.extend(["", "## Data-quality diagnostics", ""])
    if summary["duplicate_task_ids"]:
        lines.append(
            "- Duplicate task IDs: " + ", ".join(summary["duplicate_task_ids"])
        )
    if report["missing_tasks"]:
        lines.append(
            "- Tasks without attempts: " + ", ".join(report["missing_tasks"])
        )
    if report["unknown_attempts"]:
        ids = ", ".join(item["task_id"] for item in report["unknown_attempts"])
        lines.append("- Unknown task IDs in attempts: " + ids)
    if report["ambiguous_attempts"]:
        ids = ", ".join(item["task_id"] for item in report["ambiguous_attempts"])
        lines.append("- Attempts skipped due to duplicate task IDs: " + ids)
    if not any((
        summary["duplicate_task_ids"],
        report["missing_tasks"],
        report["unknown_attempts"],
        report["ambiguous_attempts"],
    )):
        lines.append("No task/attempt identity mismatches found.")

    lines.extend([
        "",
        "> Scores are deterministic outputs of the declared checks. They do not establish that the checks are valid, complete, or resistant to reward hacking.",
        "",
    ])
    return "\n".join(lines)
