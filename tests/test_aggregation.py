import pytest

from web_quality_gate.aggregation import aggregate_performance


def _samples():
    return {
        "aggregation": "median",
        "samples": [
            {"score": 0.8, "lcp_ms": 2200, "cls": 0.08, "inp_ms": 180, "ttfb_ms": 500},
            {"score": 0.9, "lcp_ms": 2000, "cls": 0.06, "inp_ms": 160, "ttfb_ms": 450},
            {"score": 1.0, "lcp_ms": 1800, "cls": 0.04, "inp_ms": 140, "ttfb_ms": 400},
        ],
    }


def test_performance_samples_use_median():
    result = aggregate_performance(_samples(), "performance")

    assert result["sample_count"] == 3
    assert result["score"] == 0.9
    assert result["lcp_ms"] == 2000


def test_performance_samples_reject_boolean_numbers():
    raw = _samples()
    raw["samples"][0]["score"] = True

    with pytest.raises(ValueError, match="finite number"):
        aggregate_performance(raw, "performance")


def test_performance_samples_reject_single_noisy_measurement():
    raw = _samples()
    raw["samples"] = raw["samples"][:1]

    with pytest.raises(ValueError, match="at least three"):
        aggregate_performance(raw, "performance")
