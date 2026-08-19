from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Optional, Sequence

from .adapters import normalize_axe, normalize_lighthouse
from .evaluator import evaluate_candidate, evaluate_workspace
from .github_output import render_annotations, write_step_summary
from .loader import load_workspace
from .reporting import write_reports


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="webgate", description="Evaluate normalized web QA evidence.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate policy and candidate evidence.")
    validate.add_argument("--data-dir", type=Path, default=Path("data"))

    analyze = subparsers.add_parser("analyze", help="Evaluate every candidate and write reports.")
    analyze.add_argument("--data-dir", type=Path, default=Path("data"))
    analyze.add_argument("--output-dir", type=Path, default=Path("reports"))

    check = subparsers.add_parser("check", help="Evaluate one candidate for a CI release decision.")
    check.add_argument("candidate_id")
    check.add_argument("--data-dir", type=Path, default=Path("data"))
    check.add_argument("--fail-on-blocked", action="store_true")
    check.add_argument("--github", action="store_true", help="Emit GitHub workflow annotations.")
    check.add_argument("--github-summary", type=Path, help="Append a GitHub Step Summary.")
    normalize = subparsers.add_parser("normalize", help="Normalize a bounded scanner result.")
    normalize.add_argument("scanner", choices=("lighthouse", "axe"))
    normalize.add_argument("input", type=Path)
    normalize.add_argument("--output", type=Path)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "normalize":
        try:
            raw = json.loads(args.input.read_text())
        except FileNotFoundError as exc:
            raise ValueError(f"Missing scanner result: {args.input}") from exc
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in scanner result: {exc.msg}") from exc
        payload = normalize_lighthouse(raw) if args.scanner == "lighthouse" else normalize_axe(raw)
        rendered = json.dumps(payload, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered)
            print(f"Normalized {args.scanner} evidence to {args.output}.")
        else:
            print(rendered, end="")
        return 0
    workspace = load_workspace(args.data_dir)
    if args.command == "validate":
        print(
            f"Validated {len(workspace.policy.rules)} thresholds, "
            f"{len(workspace.policy.regression_rules)} regression budgets, and "
            f"{len(workspace.candidates)} candidates."
        )
        return 0
    if args.command == "analyze":
        paths = write_reports(evaluate_workspace(workspace), args.output_dir)
        print(f"Wrote {len(paths)} reports to {args.output_dir}.")
        return 0
    candidate = workspace.candidate_index().get(args.candidate_id)
    if candidate is None:
        raise ValueError(f"Unknown candidate ID: {args.candidate_id}")
    result = evaluate_candidate(candidate, workspace.policy)
    print(
        f"{result.decision.upper()} {result.name}: {result.passed_checks}/{result.total_checks} "
        f"checks passed, {result.blocking_failures} blockers, "
        f"{result.warning_failures} advisories."
    )
    summary_path = args.github_summary
    if args.github and not summary_path and os.environ.get("GITHUB_STEP_SUMMARY"):
        summary_path = Path(os.environ["GITHUB_STEP_SUMMARY"])
    if summary_path:
        write_step_summary(result, summary_path)
    if args.github:
        annotations = render_annotations(result)
        if annotations:
            print(annotations)
    return 1 if args.fail_on_blocked and result.decision == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
