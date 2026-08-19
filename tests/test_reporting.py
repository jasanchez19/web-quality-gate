import json

from web_quality_gate.evaluator import evaluate_workspace
from web_quality_gate.reporting import _format_value, render_html, render_markdown, write_reports


def test_report_contains_filters_and_evidence(workspace):
    report = evaluate_workspace(workspace)

    html = render_html(report)

    assert 'id="decision-filter"' in html
    assert 'id="category-filter"' in html
    assert 'id="candidate-search"' in html
    assert 'id="kind-filter"' in html
    assert "Observed" in html
    assert "Required" in html
    assert "Remediation" in html
    assert "Baseline" in html
    assert "Change" in html
    assert "5-sample median" in html


def test_report_escapes_untrusted_candidate_text(workspace):
    report = evaluate_workspace(workspace)
    report.candidates[0].name = '<script>alert("x")</script>'

    html = render_html(report)

    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html


def test_markdown_names_release_decisions(workspace):
    report = evaluate_workspace(workspace)

    markdown = render_markdown(report)

    assert "Storefront release candidate" in markdown
    assert "PASS" in markdown
    assert "FAIL" in markdown
    assert "compared with baseline" in markdown


def test_markdown_escapes_candidate_table_markup(workspace):
    report = evaluate_workspace(workspace)
    report.candidates[0].name = "release | <script>"

    markdown = render_markdown(report)

    assert "release \\| &lt;script&gt;" in markdown


def test_float_formatting_removes_binary_noise():
    assert _format_value(-0.21999999999999997) == "-0.22"
    assert _format_value(0.13999999999999999) == "0.14"


def test_write_reports_produces_machine_readable_json(workspace, tmp_path):
    report = evaluate_workspace(workspace)

    paths = write_reports(report, tmp_path)
    payload = json.loads(paths["json"].read_text())

    assert payload["metadata"]["schema_version"] == "1.0"
    assert payload["summary"]["candidate_count"] == 4
