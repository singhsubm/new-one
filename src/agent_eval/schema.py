"""Input validation and typed records for task and attempt JSONL files."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class RecordError(ValueError):
    """Raised when a JSON record does not satisfy the evaluation schema."""


@dataclass(frozen=True)
class Check:
    name: str
    kind: str
    value: str
    weight: float = 1.0


@dataclass(frozen=True)
class Task:
    task_id: str
    category: str
    checks: tuple[Check, ...]
    metadata: dict[str, Any]


@dataclass(frozen=True)
class Attempt:
    task_id: str
    model: str
    output: str
    duration_ms: float | None
    input_tokens: int | None
    output_tokens: int | None
    run_id: str
    metadata: dict[str, Any]


def _non_empty_string(record: dict[str, Any], key: str, *, where: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise RecordError(f"{where}: '{key}' must be a non-empty string")
    return value


def _optional_non_negative_number(record: dict[str, Any], key: str, *, where: str) -> float | None:
    value = record.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise RecordError(f"{where}: '{key}' must be a non-negative number or null")
    return float(value)


def parse_task(record: Any, *, line: int = 0) -> Task:
    where = f"tasks line {line}" if line else "task"
    if not isinstance(record, dict):
        raise RecordError(f"{where}: expected a JSON object")

    task_id = _non_empty_string(record, "task_id", where=where)
    category = _non_empty_string(record, "category", where=where)
    raw_checks = record.get("checks")
    if not isinstance(raw_checks, list) or not raw_checks:
        raise RecordError(f"{where}: 'checks' must be a non-empty array")

    checks: list[Check] = []
    names: set[str] = set()
    for index, raw in enumerate(raw_checks, start=1):
        check_where = f"{where}, check {index}"
        if not isinstance(raw, dict):
            raise RecordError(f"{check_where}: expected an object")
        name = _non_empty_string(raw, "name", where=check_where)
        kind = _non_empty_string(raw, "kind", where=check_where)
        value = _non_empty_string(raw, "value", where=check_where)
        if name in names:
            raise RecordError(f"{check_where}: duplicate check name '{name}'")
        names.add(name)
        if kind not in {"contains", "not_contains", "equals", "regex"}:
            raise RecordError(f"{check_where}: unsupported check kind '{kind}'")
        weight = raw.get("weight", 1.0)
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
            raise RecordError(f"{check_where}: 'weight' must be a positive number")
        checks.append(Check(name=name, kind=kind, value=value, weight=float(weight)))

    metadata = record.get("metadata", {})
    if not isinstance(metadata, dict):
        raise RecordError(f"{where}: 'metadata' must be an object")
    return Task(task_id=task_id, category=category, checks=tuple(checks), metadata=metadata)


def parse_attempt(record: Any, *, line: int = 0) -> Attempt:
    where = f"attempts line {line}" if line else "attempt"
    if not isinstance(record, dict):
        raise RecordError(f"{where}: expected a JSON object")

    task_id = _non_empty_string(record, "task_id", where=where)
    model = _non_empty_string(record, "model", where=where)
    output = record.get("output")
    if not isinstance(output, str):
        raise RecordError(f"{where}: 'output' must be a string")
    run_id = record.get("run_id", "default")
    if not isinstance(run_id, str) or not run_id.strip():
        raise RecordError(f"{where}: 'run_id' must be a non-empty string")

    duration_ms = _optional_non_negative_number(record, "duration_ms", where=where)
    input_tokens = record.get("input_tokens")
    output_tokens = record.get("output_tokens")
    for key, value in (("input_tokens", input_tokens), ("output_tokens", output_tokens)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
            raise RecordError(f"{where}: '{key}' must be a non-negative integer or null")

    metadata = record.get("metadata", {})
    if not isinstance(metadata, dict):
        raise RecordError(f"{where}: 'metadata' must be an object")
    return Attempt(
        task_id=task_id,
        model=model,
        output=output,
        duration_ms=duration_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        run_id=run_id,
        metadata=metadata,
    )
