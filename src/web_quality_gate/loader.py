from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence, Tuple

from .aggregation import aggregate_performance, is_finite_number
from .models import Baseline, Candidate, Policy, RegressionRule, Rule, Workspace

OPERATORS = {"eq", "exists", "gte", "lte"}
SEVERITIES = {"advisory", "blocker"}
CATEGORIES = {"accessibility", "performance", "reliability", "security", "seo"}
VALUE_TYPES = {"boolean", "integer", "number", "string"}
BETTER_DIRECTIONS = {"higher", "lower"}


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text())
    except FileNotFoundError as exc:
        raise ValueError(f"Missing required data file: {path.name}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path.name}: {exc.msg}") from exc


def _required(item: Mapping[str, Any], fields: Sequence[str], context: str) -> None:
    missing = [field for field in fields if field not in item]
    if missing:
        raise ValueError(f"{context} is missing required fields: {', '.join(missing)}")


def _parse_time(value: str, context: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context} is not a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{context} must include a timezone")
    return parsed


def _unique(values: Iterable[str], label: str) -> None:
    values = tuple(values)
    if len(values) != len(set(values)):
        raise ValueError(f"Duplicate {label}")


def _load_policy(raw: Mapping[str, Any]) -> Policy:
    if not isinstance(raw, Mapping):
        raise ValueError("policy must be an object")
    _required(raw, ["name", "reporting_as_of", "rules", "regression_rules"], "policy")
    if not isinstance(raw["rules"], list):
        raise ValueError("policy.rules must be an array")
    rules = []
    for item in raw["rules"]:
        if not isinstance(item, Mapping):
            raise ValueError("every policy rule must be an object")
        _required(
            item,
            [
                "id",
                "category",
                "label",
                "path",
                "operator",
                "threshold",
                "severity",
                "unit",
                "remediation",
                "source",
                "value_type",
                "minimum",
                "maximum",
            ],
            f"rule {item.get('id', '<unknown>')}",
        )
        if item["operator"] not in OPERATORS:
            raise ValueError(f"Rule {item['id']} has invalid operator: {item['operator']}")
        if item["severity"] not in SEVERITIES:
            raise ValueError(f"Rule {item['id']} has invalid severity: {item['severity']}")
        if item["category"] not in CATEGORIES:
            raise ValueError(f"Rule {item['id']} has invalid category: {item['category']}")
        if not item["path"] or "." not in item["path"]:
            raise ValueError(f"Rule {item['id']} must use a dotted evidence path")
        if item["value_type"] not in VALUE_TYPES:
            raise ValueError(f"Rule {item['id']} has invalid value type: {item['value_type']}")
        for bound in ("minimum", "maximum"):
            if item[bound] is not None and not is_finite_number(item[bound]):
                raise ValueError(f"Rule {item['id']} {bound} must be a finite number or null")
        threshold = item["threshold"]
        value_type = item["value_type"]
        if value_type == "boolean" and type(threshold) is not bool:
            raise ValueError(f"Rule {item['id']} threshold must be boolean")
        if value_type == "integer" and type(threshold) is not int:
            raise ValueError(f"Rule {item['id']} threshold must be an integer")
        if value_type == "number" and not is_finite_number(threshold):
            raise ValueError(f"Rule {item['id']} threshold must be a finite number")
        if value_type == "string" and not isinstance(threshold, str):
            raise ValueError(f"Rule {item['id']} threshold must be text")
        if (
            item["minimum"] is not None
            and item["maximum"] is not None
            and item["minimum"] > item["maximum"]
        ):
            raise ValueError(f"Rule {item['id']} minimum cannot exceed maximum")
        rules.append(Rule(**item))
    if not rules:
        raise ValueError("Policy must contain at least one rule")
    _unique((rule.id for rule in rules), "rule IDs")
    regression_rules = []
    if not isinstance(raw["regression_rules"], list):
        raise ValueError("policy.regression_rules must be an array")
    for item in raw["regression_rules"]:
        if not isinstance(item, Mapping):
            raise ValueError("every regression rule must be an object")
        _required(
            item,
            [
                "id",
                "category",
                "label",
                "path",
                "better",
                "max_regression",
                "severity",
                "unit",
                "remediation",
                "source",
            ],
            f"regression rule {item.get('id', '<unknown>')}",
        )
        if item["category"] not in CATEGORIES:
            raise ValueError(f"Regression rule {item['id']} has invalid category")
        if item["severity"] not in SEVERITIES:
            raise ValueError(f"Regression rule {item['id']} has invalid severity")
        if item["better"] not in BETTER_DIRECTIONS:
            raise ValueError(f"Regression rule {item['id']} has invalid better direction")
        if not is_finite_number(item["max_regression"]) or item["max_regression"] < 0:
            raise ValueError(f"Regression rule {item['id']} max_regression must be nonnegative")
        regression_rules.append(RegressionRule(**item))
    _unique((rule.id for rule in regression_rules), "regression rule IDs")
    _unique((rule.id for rule in (*rules, *regression_rules)), "policy rule IDs")
    return Policy(
        name=raw["name"],
        reporting_as_of=_parse_time(raw["reporting_as_of"], "policy.reporting_as_of"),
        rules=tuple(rules),
        regression_rules=tuple(regression_rules),
    )


def _load_collection(raw: Any, candidate_id: str) -> Mapping[str, Any]:
    if not isinstance(raw, Mapping):
        raise ValueError(f"candidate {candidate_id}.collection must be an object")
    required = ["method", "scanner_versions", "device_profile", "viewport", "cache_state"]
    _required(raw, required, f"candidate {candidate_id}.collection")
    for field in ("method", "device_profile", "viewport", "cache_state"):
        if not isinstance(raw[field], str) or not raw[field].strip():
            raise ValueError(f"candidate {candidate_id}.collection.{field} must be text")
    scanners = raw["scanner_versions"]
    if not isinstance(scanners, Mapping) or not scanners:
        raise ValueError(f"candidate {candidate_id}.collection.scanner_versions must be an object")
    if not all(isinstance(key, str) and isinstance(value, str) for key, value in scanners.items()):
        raise ValueError(f"candidate {candidate_id}.collection.scanner_versions must contain text")
    return dict(raw)


def _load_baseline(raw: Any, candidate_id: str, captured_at: datetime) -> Baseline:
    if not isinstance(raw, Mapping):
        raise ValueError(f"candidate {candidate_id}.baseline must be an object")
    _required(raw, ["build_ref", "captured_at", "performance"], f"candidate {candidate_id}.baseline")
    baseline_time = _parse_time(raw["captured_at"], f"candidate {candidate_id}.baseline.captured_at")
    if baseline_time > captured_at:
        raise ValueError(f"candidate {candidate_id} baseline was captured after the candidate")
    performance = aggregate_performance(
        raw["performance"], f"candidate {candidate_id}.baseline.performance"
    )
    return Baseline(
        build_ref=raw["build_ref"],
        captured_at=baseline_time,
        evidence={"performance": performance},
    )


def _load_candidates(raw: Sequence[Mapping[str, Any]], reporting_as_of: datetime) -> Tuple[Candidate, ...]:
    if not isinstance(raw, list):
        raise ValueError("candidates must be an array")
    candidates = []
    for item in raw:
        if not isinstance(item, Mapping):
            raise ValueError("every candidate must be an object")
        _required(
            item,
            [
                "id",
                "name",
                "surface",
                "url",
                "build_ref",
                "captured_at",
                "collection",
                "baseline",
                "evidence",
            ],
            f"candidate {item.get('id', '<unknown>')}",
        )
        captured_at = _parse_time(item["captured_at"], f"candidate {item['id']}.captured_at")
        if captured_at > reporting_as_of:
            raise ValueError(f"Candidate {item['id']} was captured after the reporting snapshot")
        if not isinstance(item["evidence"], dict):
            raise ValueError(f"Candidate {item['id']} evidence must be an object")
        evidence = dict(item["evidence"])
        if "performance" not in evidence:
            raise ValueError(f"Candidate {item['id']} evidence is missing performance")
        evidence["performance"] = aggregate_performance(
            evidence["performance"], f"candidate {item['id']}.evidence.performance"
        )
        collection = dict(_load_collection(item["collection"], item["id"]))
        collection["performance_samples"] = evidence["performance"]["sample_count"]
        candidates.append(
            Candidate(
                id=item["id"],
                name=item["name"],
                surface=item["surface"],
                url=item["url"],
                build_ref=item["build_ref"],
                captured_at=captured_at,
                evidence=evidence,
                collection=collection,
                baseline=_load_baseline(item["baseline"], item["id"], captured_at),
            )
        )
    if not candidates:
        raise ValueError("Workspace must contain at least one candidate")
    _unique((candidate.id for candidate in candidates), "candidate IDs")
    return tuple(candidates)


def load_workspace(data_dir: Path) -> Workspace:
    """Load and validate the public quality-gate data contract."""
    data_dir = Path(data_dir)
    policy = _load_policy(_read_json(data_dir / "policy.json"))
    candidates = _load_candidates(_read_json(data_dir / "candidates.json"), policy.reporting_as_of)
    return Workspace(policy=policy, candidates=candidates)
