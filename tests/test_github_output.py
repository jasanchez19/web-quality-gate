from web_quality_gate.evaluator import evaluate_candidate
from web_quality_gate.github_output import (
    render_annotations,
    render_step_summary,
    write_step_summary,
)


def test_step_summary_includes_baseline_and_findings(workspace):
    result = evaluate_candidate(workspace.candidate_index()["campaign-regression"], workspace.policy)

    summary = render_step_summary(result)

    assert "baseline `campaign/summer-stable`" in summary
    assert "Largest Contentful Paint regression" in summary
    assert "4180 ms" in summary
    assert "2100 ms" in summary


def test_annotations_use_error_and_warning_workflow_commands(workspace):
    result = evaluate_candidate(workspace.candidate_index()["campaign-regression"], workspace.policy)

    annotations = render_annotations(result)

    assert "::error title=Web Quality Gate · perf-score::" in annotations
    assert "::warning title=Web Quality Gate · perf-ttfb::" in annotations
    assert "baseline 2100 ms; change 2080 ms" in annotations


def test_step_summary_appends_to_existing_file(workspace, tmp_path):
    result = evaluate_candidate(workspace.candidate_index()["storefront-release"], workspace.policy)
    path = tmp_path / "summary.md"
    path.write_text("existing\n")

    write_step_summary(result, path)

    assert path.read_text().startswith("existing\n## Web Quality Gate: PASS")
