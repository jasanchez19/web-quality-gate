import pytest

from web_quality_gate.cli import main


def test_validate_command(data_dir, capsys):
    exit_code = main(["validate", "--data-dir", str(data_dir)])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert "22 thresholds" in output
    assert "4 regression budgets" in output


def test_check_passes_release_ready_candidate(data_dir, capsys):
    exit_code = main(
        ["check", "storefront-release", "--data-dir", str(data_dir), "--fail-on-blocked"]
    )

    assert exit_code == 0
    assert "PASS" in capsys.readouterr().out


def test_check_returns_failure_for_blocked_candidate(data_dir, capsys):
    exit_code = main(
        ["check", "account-regression", "--data-dir", str(data_dir), "--fail-on-blocked"]
    )

    assert exit_code == 1
    assert "FAIL" in capsys.readouterr().out


def test_analyze_writes_reports(data_dir, tmp_path):
    exit_code = main(
        ["analyze", "--data-dir", str(data_dir), "--output-dir", str(tmp_path)]
    )

    assert exit_code == 0
    assert (tmp_path / "quality-report.html").exists()


def test_check_rejects_unknown_candidate(data_dir):
    with pytest.raises(ValueError, match="Unknown candidate ID"):
        main(["check", "missing-candidate", "--data-dir", str(data_dir)])


def test_normalize_lighthouse_writes_bounded_evidence(tmp_path):
    fixture = __import__("pathlib").Path(__file__).parents[1] / "examples/raw/lighthouse.json"
    output = tmp_path / "lighthouse-normalized.json"

    exit_code = main(["normalize", "lighthouse", str(fixture), "--output", str(output)])

    assert exit_code == 0
    assert __import__("json").loads(output.read_text())["performance_sample"]["score"] == 0.94


def test_check_writes_github_summary(data_dir, tmp_path):
    summary = tmp_path / "summary.md"

    exit_code = main(
        [
            "check",
            "account-regression",
            "--data-dir",
            str(data_dir),
            "--github-summary",
            str(summary),
        ]
    )

    assert exit_code == 0
    assert "Web Quality Gate: FAIL" in summary.read_text()
