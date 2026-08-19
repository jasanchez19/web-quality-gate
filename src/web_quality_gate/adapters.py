from __future__ import annotations

from typing import Any, Dict, Mapping

from .aggregation import is_finite_number

NAME_ROLE_VALUE_RULES = {
    "aria-allowed-attr",
    "aria-required-attr",
    "aria-valid-attr-value",
    "button-name",
    "input-button-name",
    "link-name",
}


def _object(value: Any, context: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{context} must be an object")
    return value


def _text(value: Any, context: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context} must be text")
    return value


def _audit_score(audits: Mapping[str, Any], audit_id: str) -> bool:
    audit = _object(audits.get(audit_id), f"Lighthouse audit {audit_id}")
    score = audit.get("score")
    if not is_finite_number(score):
        raise ValueError(f"Lighthouse audit {audit_id}.score must be a finite number")
    return score == 1


def _audit_number(audits: Mapping[str, Any], audit_id: str) -> float:
    audit = _object(audits.get(audit_id), f"Lighthouse audit {audit_id}")
    value = audit.get("numericValue")
    if not is_finite_number(value) or value < 0:
        raise ValueError(f"Lighthouse audit {audit_id}.numericValue must be nonnegative")
    return value


def normalize_lighthouse(raw: Mapping[str, Any]) -> Dict[str, Any]:
    """Normalize a bounded Lighthouse result without retaining raw page content."""
    raw = _object(raw, "Lighthouse result")
    version = _text(raw.get("lighthouseVersion"), "Lighthouse lighthouseVersion")
    url = _text(raw.get("finalUrl"), "Lighthouse finalUrl")
    categories = _object(raw.get("categories"), "Lighthouse categories")
    performance = _object(categories.get("performance"), "Lighthouse performance category")
    score = performance.get("score")
    if not is_finite_number(score) or not 0 <= score <= 1:
        raise ValueError("Lighthouse performance score must be between 0 and 1")
    audits = _object(raw.get("audits"), "Lighthouse audits")

    return {
        "adapter": {
            "source": "lighthouse",
            "source_version": version,
            "schema_version": "1.0",
        },
        "url": url,
        "performance_sample": {
            "score": score,
            "lcp_ms": _audit_number(audits, "largest-contentful-paint"),
            "cls": _audit_number(audits, "cumulative-layout-shift"),
            "inp_ms": _audit_number(audits, "interaction-to-next-paint"),
            "ttfb_ms": _audit_number(audits, "server-response-time"),
        },
        "seo": {
            "title_present": _audit_score(audits, "document-title"),
            "meta_description_present": _audit_score(audits, "meta-description"),
            "canonical_present": _audit_score(audits, "canonical"),
            "indexable": _audit_score(audits, "is-crawlable"),
        },
    }


def normalize_axe(raw: Mapping[str, Any]) -> Dict[str, Any]:
    """Normalize the bounded finding counts needed by the accessibility policy."""
    raw = _object(raw, "axe result")
    engine = _object(raw.get("testEngine"), "axe testEngine")
    version = _text(engine.get("version"), "axe testEngine.version")
    url = _text(raw.get("url"), "axe url")
    violations = raw.get("violations")
    if not isinstance(violations, list):
        raise ValueError("axe violations must be an array")

    counts = {"critical": 0, "serious": 0, "moderate": 0, "minor": 0}
    failed_rule_ids = set()
    for index, violation in enumerate(violations):
        violation = _object(violation, f"axe violations[{index}]")
        rule_id = _text(violation.get("id"), f"axe violations[{index}].id")
        impact = violation.get("impact")
        if impact not in counts:
            raise ValueError(f"axe violations[{index}].impact is unsupported: {impact}")
        counts[impact] += 1
        failed_rule_ids.add(rule_id)

    return {
        "adapter": {"source": "axe-core", "source_version": version, "schema_version": "1.0"},
        "url": url,
        "accessibility": {
            "critical_violations": counts["critical"],
            "serious_violations": counts["serious"],
            "moderate_violations": counts["moderate"],
            "minor_violations": counts["minor"],
            "name_role_value_passed": not bool(failed_rule_ids & NAME_ROLE_VALUE_RULES),
        },
    }
