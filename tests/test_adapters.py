import json

import pytest

from web_quality_gate.adapters import normalize_axe, normalize_lighthouse


def _fixture(name):
    path = __import__("pathlib").Path(__file__).parents[1] / "examples" / "raw" / name
    return json.loads(path.read_text())


def test_lighthouse_adapter_extracts_policy_evidence():
    normalized = normalize_lighthouse(_fixture("lighthouse.json"))

    assert normalized["adapter"]["source"] == "lighthouse"
    assert normalized["performance_sample"]["lcp_ms"] == 1920
    assert normalized["seo"]["indexable"] is True


def test_lighthouse_adapter_rejects_boolean_performance_score():
    raw = _fixture("lighthouse.json")
    raw["categories"]["performance"]["score"] = True

    with pytest.raises(ValueError, match="between 0 and 1"):
        normalize_lighthouse(raw)


def test_axe_adapter_counts_impacts_and_name_role_value():
    normalized = normalize_axe(_fixture("axe.json"))

    assert normalized["accessibility"]["serious_violations"] == 1
    assert normalized["accessibility"]["moderate_violations"] == 1
    assert normalized["accessibility"]["name_role_value_passed"] is True


def test_axe_adapter_flags_name_role_value_rule():
    raw = _fixture("axe.json")
    raw["violations"].append({"id": "button-name", "impact": "critical", "nodes": []})

    normalized = normalize_axe(raw)

    assert normalized["accessibility"]["name_role_value_passed"] is False
