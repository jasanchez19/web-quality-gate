from __future__ import annotations

from html import escape
from pathlib import Path

from .models import CandidateResult
from .reporting import _format_value, _requirement


def _command_text(value: str) -> str:
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _markdown(value: str) -> str:
    return escape(value, quote=False).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render_step_summary(result: CandidateResult) -> str:
    lines = [
        f"## Web Quality Gate: {result.decision.upper()}",
        "",
        f"**{_markdown(result.name)}** · `{_markdown(result.build_ref)}` · "
        f"baseline `{_markdown(result.baseline_build_ref)}`",
        "",
        f"{result.passed_checks}/{result.total_checks} checks passed; "
        f"{result.blocking_failures} blockers and {result.warning_failures} advisories.",
        "",
        "| Status | Check | Observed | Baseline | Required |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    findings = [check for check in result.checks if check.status != "pass"]
    if not findings:
        lines.append("| PASS | No failed checks or advisories | — | — | — |")
    for check in findings:
        baseline = _format_value(check.baseline, check.unit) if check.check_kind == "regression" else "—"
        lines.append(
            f"| {check.status.upper()} | {_markdown(check.label)} | "
            f"{_format_value(check.observed, check.unit)} | {baseline} | "
            f"{_requirement(check.operator, check.threshold, check.unit)} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_step_summary(result: CandidateResult, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(render_step_summary(result))


def render_annotations(result: CandidateResult) -> str:
    annotations = []
    for check in result.checks:
        if check.status == "pass":
            continue
        level = "error" if check.status == "fail" else "warning"
        evidence = f"observed {_format_value(check.observed, check.unit)}"
        if check.check_kind == "regression":
            evidence += (
                f"; baseline {_format_value(check.baseline, check.unit)}; "
                f"change {_format_value(check.delta, check.unit)}"
            )
        message = (
            f"{check.label}: {evidence}; "
            f"required {_requirement(check.operator, check.threshold, check.unit)}. "
            f"{check.remediation}"
        )
        annotations.append(
            f"::{level} title={_command_text('Web Quality Gate · ' + check.rule_id)}::"
            f"{_command_text(message)}"
        )
    return "\n".join(annotations)
