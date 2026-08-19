from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Mapping, Optional, Tuple


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    label: str
    path: str
    operator: str
    threshold: Any
    severity: str
    unit: str
    remediation: str
    source: str
    value_type: str
    minimum: Optional[float]
    maximum: Optional[float]


@dataclass(frozen=True)
class RegressionRule:
    id: str
    category: str
    label: str
    path: str
    better: str
    max_regression: float
    severity: str
    unit: str
    remediation: str
    source: str


@dataclass(frozen=True)
class Policy:
    name: str
    reporting_as_of: datetime
    rules: Tuple[Rule, ...]
    regression_rules: Tuple[RegressionRule, ...]


@dataclass(frozen=True)
class Baseline:
    build_ref: str
    captured_at: datetime
    evidence: Mapping[str, Any]


@dataclass(frozen=True)
class Candidate:
    id: str
    name: str
    surface: str
    url: str
    build_ref: str
    captured_at: datetime
    evidence: Mapping[str, Any]
    collection: Mapping[str, Any]
    baseline: Baseline


@dataclass(frozen=True)
class Workspace:
    policy: Policy
    candidates: Tuple[Candidate, ...]

    def candidate_index(self) -> Dict[str, Candidate]:
        return {candidate.id: candidate for candidate in self.candidates}


@dataclass
class CheckResult:
    rule_id: str
    category: str
    label: str
    status: str
    severity: str
    observed: Any
    operator: str
    threshold: Any
    unit: str
    remediation: str
    source: str
    check_kind: str = "threshold"
    baseline: Any = None
    delta: Any = None


@dataclass
class CandidateResult:
    id: str
    name: str
    surface: str
    url: str
    build_ref: str
    captured_at: datetime
    decision: str
    total_checks: int
    passed_checks: int
    warning_failures: int
    blocking_failures: int
    score_percent: float
    category_summary: Mapping[str, Mapping[str, int]]
    checks: List[CheckResult]
    collection: Mapping[str, Any]
    baseline_build_ref: str
    baseline_captured_at: datetime


@dataclass
class QualityReport:
    generated_as_of: datetime
    policy_name: str
    summary: Mapping[str, Any]
    categories: Tuple[str, ...]
    candidates: List[CandidateResult]
