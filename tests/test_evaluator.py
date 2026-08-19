from dataclasses import replace

from web_quality_gate.evaluator import evaluate_candidate, evaluate_workspace


def test_release_ready_candidate_passes(workspace):
    candidate = workspace.candidate_index()["storefront-release"]

    result = evaluate_candidate(candidate, workspace.policy)

    assert result.decision == "pass"
    assert result.blocking_failures == 0
    assert result.passed_checks == result.total_checks


def test_blocking_failure_stops_release(workspace):
    candidate = workspace.candidate_index()["account-regression"]

    result = evaluate_candidate(candidate, workspace.policy)

    assert result.decision == "fail"
    assert result.blocking_failures >= 1
    assert any(check.rule_id == "a11y-critical" and check.status == "fail" for check in result.checks)


def test_advisory_failure_warns_without_blocking(workspace):
    candidate = workspace.candidate_index()["docs-advisory"]

    result = evaluate_candidate(candidate, workspace.policy)

    assert result.decision == "warn"
    assert result.blocking_failures == 0
    assert result.warning_failures == 1


def test_threshold_boundary_passes(workspace):
    candidate = workspace.candidate_index()["storefront-release"]
    evidence = dict(candidate.evidence)
    performance = dict(evidence["performance"])
    performance["lcp_ms"] = 2500
    evidence["performance"] = performance

    result = evaluate_candidate(replace(candidate, evidence=evidence), workspace.policy)

    lcp = next(check for check in result.checks if check.rule_id == "perf-lcp")
    assert lcp.status == "pass"


def test_missing_blocking_evidence_fails_closed(workspace):
    candidate = workspace.candidate_index()["storefront-release"]
    evidence = dict(candidate.evidence)
    evidence["security"] = {}

    result = evaluate_candidate(replace(candidate, evidence=evidence), workspace.policy)

    csp = next(check for check in result.checks if check.rule_id == "sec-csp")
    assert csp.status == "fail"
    assert csp.observed is None
    assert result.decision == "fail"


def test_wrong_numeric_type_fails_closed(workspace):
    candidate = workspace.candidate_index()["storefront-release"]
    evidence = dict(candidate.evidence)
    performance = dict(evidence["performance"])
    performance["lcp_ms"] = "fast"
    evidence["performance"] = performance

    result = evaluate_candidate(replace(candidate, evidence=evidence), workspace.policy)

    lcp = next(check for check in result.checks if check.rule_id == "perf-lcp")
    assert lcp.status == "fail"
    assert result.decision == "fail"


def test_boolean_cannot_masquerade_as_number(workspace):
    candidate = workspace.candidate_index()["storefront-release"]
    evidence = dict(candidate.evidence)
    performance = dict(evidence["performance"])
    performance["score"] = True
    evidence["performance"] = performance

    result = evaluate_candidate(replace(candidate, evidence=evidence), workspace.policy)

    score = next(check for check in result.checks if check.rule_id == "perf-score")
    assert score.status == "fail"


def test_integer_cannot_masquerade_as_boolean(workspace):
    candidate = workspace.candidate_index()["storefront-release"]
    evidence = dict(candidate.evidence)
    seo = dict(evidence["seo"])
    seo["title_present"] = 1
    evidence["seo"] = seo

    result = evaluate_candidate(replace(candidate, evidence=evidence), workspace.policy)

    title = next(check for check in result.checks if check.rule_id == "seo-title")
    assert title.status == "fail"


def test_negative_count_fails_domain_validation(workspace):
    candidate = workspace.candidate_index()["storefront-release"]
    evidence = dict(candidate.evidence)
    reliability = dict(evidence["reliability"])
    reliability["broken_internal_links"] = -1
    evidence["reliability"] = reliability

    result = evaluate_candidate(replace(candidate, evidence=evidence), workspace.policy)

    links = next(check for check in result.checks if check.rule_id == "rel-links")
    assert links.status == "fail"


def test_large_performance_regression_blocks_candidate(workspace):
    result = evaluate_candidate(
        workspace.candidate_index()["campaign-regression"], workspace.policy
    )

    regression = next(check for check in result.checks if check.rule_id == "reg-perf-lcp")
    assert regression.status == "fail"
    assert regression.baseline == 2100
    assert regression.observed == 4180
    assert regression.delta == 2080


def test_small_performance_change_stays_within_regression_budget(workspace):
    result = evaluate_candidate(workspace.candidate_index()["storefront-release"], workspace.policy)

    regression = next(check for check in result.checks if check.rule_id == "reg-perf-lcp")
    assert regression.status == "pass"


def test_workspace_summary_counts_decisions(workspace):
    report = evaluate_workspace(workspace)

    assert report.summary["candidate_count"] == 4
    assert report.summary["passed"] == 1
    assert report.summary["warnings"] == 1
    assert report.summary["blocked"] == 2
    assert report.summary["rule_count"] == 26
