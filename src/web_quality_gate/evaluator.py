from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Mapping

from .aggregation import is_finite_number
from .models import Candidate, CandidateResult, CheckResult, Policy, QualityReport, Rule, Workspace

MISSING = object()


def _read_path(payload: Mapping[str, Any], path: str) -> Any:
    value: Any = payload
    for part in path.split("."):
        if not isinstance(value, Mapping) or part not in value:
            return MISSING
        value = value[part]
    return value


def _valid_observation(observed: Any, rule: Rule) -> bool:
    if observed is MISSING:
        return False
    if rule.value_type == "boolean":
        valid = type(observed) is bool
    elif rule.value_type == "integer":
        valid = type(observed) is int
    elif rule.value_type == "number":
        valid = is_finite_number(observed)
    else:
        valid = isinstance(observed, str) and bool(observed.strip())
    if not valid:
        return False
    if rule.minimum is not None and observed < rule.minimum:
        return False
    return rule.maximum is None or observed <= rule.maximum


def _passes(observed: Any, rule: Rule) -> bool:
    if not _valid_observation(observed, rule):
        return False
    if rule.operator == "exists":
        return True
    if rule.operator == "eq":
        return type(observed) is type(rule.threshold) and observed == rule.threshold
    if rule.operator == "gte":
        return observed >= rule.threshold
    if rule.operator == "lte":
        return observed <= rule.threshold
    raise ValueError(f"Unsupported operator: {rule.operator}")


def evaluate_candidate(candidate: Candidate, policy: Policy) -> CandidateResult:
    """Apply every policy rule to one normalized evidence snapshot."""
    checks = []
    category_counts = defaultdict(Counter)
    for rule in policy.rules:
        observed = _read_path(candidate.evidence, rule.path)
        passed = _passes(observed, rule)
        status = "pass" if passed else ("fail" if rule.severity == "blocker" else "warn")
        category_counts[rule.category][status] += 1
        checks.append(
            CheckResult(
                rule_id=rule.id,
                category=rule.category,
                label=rule.label,
                status=status,
                severity=rule.severity,
                observed=None if observed is MISSING else observed,
                operator=rule.operator,
                threshold=rule.threshold,
                unit=rule.unit,
                remediation=rule.remediation,
                source=rule.source,
            )
        )

    for rule in policy.regression_rules:
        observed = _read_path(candidate.evidence, rule.path)
        baseline = _read_path(candidate.baseline.evidence, rule.path)
        valid = is_finite_number(observed) and is_finite_number(baseline)
        regression = None
        delta = None
        if valid:
            delta = observed - baseline
            regression = -delta if rule.better == "higher" else delta
        passed = valid and regression <= rule.max_regression
        status = "pass" if passed else ("fail" if rule.severity == "blocker" else "warn")
        category_counts[rule.category][status] += 1
        checks.append(
            CheckResult(
                rule_id=rule.id,
                category=rule.category,
                label=rule.label,
                status=status,
                severity=rule.severity,
                observed=None if observed is MISSING else observed,
                operator="regression_lte",
                threshold=rule.max_regression,
                unit=rule.unit,
                remediation=rule.remediation,
                source=rule.source,
                check_kind="regression",
                baseline=None if baseline is MISSING else baseline,
                delta=delta,
            )
        )

    blocking_failures = sum(check.status == "fail" for check in checks)
    warning_failures = sum(check.status == "warn" for check in checks)
    passed_checks = sum(check.status == "pass" for check in checks)
    decision = "fail" if blocking_failures else ("warn" if warning_failures else "pass")
    category_summary = {
        category: {
            "passed": counts["pass"],
            "warnings": counts["warn"],
            "failed": counts["fail"],
            "total": sum(counts.values()),
        }
        for category, counts in sorted(category_counts.items())
    }
    return CandidateResult(
        id=candidate.id,
        name=candidate.name,
        surface=candidate.surface,
        url=candidate.url,
        build_ref=candidate.build_ref,
        captured_at=candidate.captured_at,
        decision=decision,
        total_checks=len(checks),
        passed_checks=passed_checks,
        warning_failures=warning_failures,
        blocking_failures=blocking_failures,
        score_percent=round(100 * passed_checks / len(checks), 1),
        category_summary=category_summary,
        checks=checks,
        collection=candidate.collection,
        baseline_build_ref=candidate.baseline.build_ref,
        baseline_captured_at=candidate.baseline.captured_at,
    )


def evaluate_workspace(workspace: Workspace) -> QualityReport:
    """Evaluate every candidate and produce the aggregate release snapshot."""
    candidates = [evaluate_candidate(candidate, workspace.policy) for candidate in workspace.candidates]
    decisions = Counter(candidate.decision for candidate in candidates)
    return QualityReport(
        generated_as_of=workspace.policy.reporting_as_of,
        policy_name=workspace.policy.name,
        summary={
            "candidate_count": len(candidates),
            "passed": decisions["pass"],
            "warnings": decisions["warn"],
            "blocked": decisions["fail"],
            "rule_count": len(workspace.policy.rules) + len(workspace.policy.regression_rules),
            "checks_evaluated":
            (len(workspace.policy.rules) + len(workspace.policy.regression_rules)) * len(candidates),
            "blocking_findings": sum(candidate.blocking_failures for candidate in candidates),
            "advisory_findings": sum(candidate.warning_failures for candidate in candidates),
        },
        categories=tuple(sorted({rule.category for rule in workspace.policy.rules})),
        candidates=candidates,
    )
