"""Command-line interface for validating and scoring evaluation runs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .io import load_attempts, load_tasks, to_markdown, write_json
from .schema import RecordError
from .scoring import score_runs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-eval",
        description="Validate and score coding-agent evaluation data.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser(
        "validate", help="validate task and attempt JSONL files"
    )
    validate.add_argument("--tasks", required=True, type=Path)
    validate.add_argument("--attempts", required=True, type=Path)

    score = subparsers.add_parser(
        "score", help="score attempts and write JSON/Markdown reports"
    )
    score.add_argument("--tasks", required=True, type=Path)
    score.add_argument("--attempts", required=True, type=Path)
    score.add_argument("--json-out", type=Path, default=Path("report.json"))
    score.add_argument("--markdown-out", type=Path, default=Path("report.md"))
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        tasks = load_tasks(args.tasks)
        attempts = load_attempts(args.attempts)

        if args.command == "validate":
            print(json.dumps({
                "valid": True,
                "tasks": len(tasks),
                "attempts": len(attempts),
            }, indent=2))
            return 0

        report = score_runs(tasks, attempts)
        write_json(report, args.json_out)
        args.markdown_out.write_text(
            to_markdown(report), encoding="utf-8"
        )
        print(json.dumps(report["summary"], indent=2))
        print(f"Wrote {args.json_out} and {args.markdown_out}")
        return 0
    except (OSError, RecordError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
