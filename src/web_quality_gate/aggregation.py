from __future__ import annotations

import math
from statistics import median
from typing import Any, Dict, Mapping

PERFORMANCE_METRICS = ("score", "lcp_ms", "cls", "inp_ms", "ttfb_ms")


def is_finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def aggregate_performance(raw: Mapping[str, Any], context: str) -> Dict[str, Any]:
    """Validate repeated lab samples and expose their deterministic median."""
    if not isinstance(raw, Mapping):
        raise ValueError(f"{context} must be an object")
    if raw.get("aggregation") != "median":
        raise ValueError(f"{context}.aggregation must be 'median'")
    samples = raw.get("samples")
    if not isinstance(samples, list) or len(samples) < 3:
        raise ValueError(f"{context}.samples must contain at least three measurements")

    columns = {metric: [] for metric in PERFORMANCE_METRICS}
    for index, sample in enumerate(samples):
        if not isinstance(sample, Mapping):
            raise ValueError(f"{context}.samples[{index}] must be an object")
        for metric in PERFORMANCE_METRICS:
            value = sample.get(metric)
            if not is_finite_number(value):
                raise ValueError(f"{context}.samples[{index}].{metric} must be a finite number")
            if value < 0:
                raise ValueError(f"{context}.samples[{index}].{metric} cannot be negative")
            if metric == "score" and value > 1:
                raise ValueError(f"{context}.samples[{index}].score cannot exceed 1")
            columns[metric].append(value)

    aggregated = dict(raw)
    aggregated["sample_count"] = len(samples)
    aggregated.update({metric: median(values) for metric, values in columns.items()})
    return aggregated
