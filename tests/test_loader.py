import json
import shutil

import pytest

from web_quality_gate.loader import load_workspace


def _copy_data(data_dir, tmp_path):
    target = tmp_path / "data"
    shutil.copytree(data_dir, target)
    return target


def test_loads_policy_and_candidates(workspace):
    assert len(workspace.policy.rules) == 22
    assert len(workspace.policy.regression_rules) == 4
    assert len(workspace.candidates) == 4
    assert workspace.candidates[0].evidence["performance"]["sample_count"] == 5


def test_rejects_duplicate_rule_ids(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    policy = json.loads((target / "policy.json").read_text())
    policy["rules"].append(policy["rules"][0])
    (target / "policy.json").write_text(json.dumps(policy))

    with pytest.raises(ValueError, match="Duplicate rule IDs"):
        load_workspace(target)


def test_rejects_unknown_operator(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    policy = json.loads((target / "policy.json").read_text())
    policy["rules"][0]["operator"] = "approximately"
    (target / "policy.json").write_text(json.dumps(policy))

    with pytest.raises(ValueError, match="invalid operator"):
        load_workspace(target)


def test_rejects_naive_capture_timestamp(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    candidates = json.loads((target / "candidates.json").read_text())
    candidates[0]["captured_at"] = "2026-08-19T12:00:00"
    (target / "candidates.json").write_text(json.dumps(candidates))

    with pytest.raises(ValueError, match="must include a timezone"):
        load_workspace(target)


def test_rejects_duplicate_candidate_ids(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    candidates = json.loads((target / "candidates.json").read_text())
    candidates.append(candidates[0])
    (target / "candidates.json").write_text(json.dumps(candidates))

    with pytest.raises(ValueError, match="Duplicate candidate IDs"):
        load_workspace(target)


def test_rejects_empty_rule_policy(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    policy = json.loads((target / "policy.json").read_text())
    policy["rules"] = []
    (target / "policy.json").write_text(json.dumps(policy))

    with pytest.raises(ValueError, match="at least one rule"):
        load_workspace(target)


def test_rejects_empty_candidate_set(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    (target / "candidates.json").write_text("[]")

    with pytest.raises(ValueError, match="at least one candidate"):
        load_workspace(target)


def test_rejects_candidate_after_reporting_snapshot(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    candidates = json.loads((target / "candidates.json").read_text())
    candidates[0]["captured_at"] = "2026-08-19T19:00:00Z"
    (target / "candidates.json").write_text(json.dumps(candidates))

    with pytest.raises(ValueError, match="captured after the reporting snapshot"):
        load_workspace(target)


def test_rejects_invalid_rule_severity(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    policy = json.loads((target / "policy.json").read_text())
    policy["rules"][0]["severity"] = "maybe"
    (target / "policy.json").write_text(json.dumps(policy))

    with pytest.raises(ValueError, match="invalid severity"):
        load_workspace(target)


def test_rejects_invalid_rule_category(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    policy = json.loads((target / "policy.json").read_text())
    policy["rules"][0]["category"] = "vibes"
    (target / "policy.json").write_text(json.dumps(policy))

    with pytest.raises(ValueError, match="invalid category"):
        load_workspace(target)


def test_rejects_missing_policy_file(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    (target / "policy.json").unlink()

    with pytest.raises(ValueError, match="Missing required data file: policy.json"):
        load_workspace(target)


def test_rejects_baseline_captured_after_candidate(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    candidates = json.loads((target / "candidates.json").read_text())
    candidates[0]["baseline"]["captured_at"] = "2026-08-20T12:00:00Z"
    (target / "candidates.json").write_text(json.dumps(candidates))

    with pytest.raises(ValueError, match="baseline was captured after"):
        load_workspace(target)


def test_rejects_invalid_performance_sample(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    candidates = json.loads((target / "candidates.json").read_text())
    candidates[0]["evidence"]["performance"]["samples"][0]["lcp_ms"] = -10
    (target / "candidates.json").write_text(json.dumps(candidates))

    with pytest.raises(ValueError, match="cannot be negative"):
        load_workspace(target)


def test_rejects_boolean_numeric_policy_threshold(data_dir, tmp_path):
    target = _copy_data(data_dir, tmp_path)
    policy = json.loads((target / "policy.json").read_text())
    policy["rules"][4]["threshold"] = True
    (target / "policy.json").write_text(json.dumps(policy))

    with pytest.raises(ValueError, match="finite number"):
        load_workspace(target)
