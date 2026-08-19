from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any, Dict

from .models import QualityReport


def _iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _serializable(value: Any) -> Any:
    if isinstance(value, datetime):
        return _iso(value)
    if isinstance(value, dict):
        return {key: _serializable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serializable(item) for item in value]
    return value


def report_payload(report: QualityReport) -> Dict[str, Any]:
    return {
        "metadata": {
            "schema_version": "1.0",
            "generated_as_of": _iso(report.generated_as_of),
            "policy_name": report.policy_name,
            "evidence_classification": "synthetic normalized audit evidence",
        },
        "summary": dict(report.summary),
        "categories": list(report.categories),
        "candidates": _serializable([asdict(candidate) for candidate in report.candidates]),
    }


def _format_value(value: Any, unit: str = "") -> str:
    if value is None:
        return "missing"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        value = f"{value:.4f}".rstrip("0").rstrip(".")
    if value == 1 and unit.endswith("s"):
        unit = unit[:-1]
    suffix = f" {unit}" if unit else ""
    return f"{value}{suffix}"


def _requirement(operator: str, threshold: Any, unit: str) -> str:
    labels = {
        "eq": "equal to",
        "exists": "present",
        "gte": "at least",
        "lte": "at most",
        "regression_lte": "regression at most",
    }
    if operator == "exists":
        return labels[operator]
    return f"{labels[operator]} {_format_value(threshold, unit)}"


def _format_delta(value: Any, unit: str) -> str:
    if value is None:
        return "—"
    prefix = "+" if value > 0 else ""
    return f"{prefix}{_format_value(value, unit)}"


def _markdown_text(value: Any) -> str:
    return escape(str(value), quote=False).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render_markdown(report: QualityReport) -> str:
    lines = [
        "# Web Quality Gate report",
        "",
        f"Generated as of `{_iso(report.generated_as_of)}` from synthetic normalized audit evidence.",
        "",
        "| Candidate | Decision | Passed | Blockers | Advisories |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for candidate in report.candidates:
        lines.append(
            f"| {_markdown_text(candidate.name)} | {candidate.decision.upper()} | "
            f"{candidate.passed_checks}/{candidate.total_checks} | "
            f"{candidate.blocking_failures} | {candidate.warning_failures} |"
        )
    for candidate in report.candidates:
        performance_samples = candidate.collection.get("performance_samples", "repeated")
        lines.extend(
            [
                "",
                f"## {_markdown_text(candidate.name)}",
                "",
                f"Candidate `{_markdown_text(candidate.build_ref)}` compared with baseline "
                f"`{_markdown_text(candidate.baseline_build_ref)}`. Collection: "
                f"{_markdown_text(candidate.collection['method'])}; {performance_samples} "
                "performance samples aggregated by median.",
                "",
            ]
        )
        findings = 0
        for check in candidate.checks:
            if check.status == "pass":
                continue
            findings += 1
            lines.append(
                f"- **{check.status.upper()} · {_markdown_text(check.label)}:** observed "
                f"`{_format_value(check.observed, check.unit)}`; required "
                f"`{_requirement(check.operator, check.threshold, check.unit)}`. "
                f"{_markdown_text(check.remediation)}"
            )
        if not findings:
            lines.append("- No failed checks or advisories.")
    lines.append("")
    return "\n".join(lines)


def render_html(report: QualityReport) -> str:
    decision_options = "".join(
        f'<option value="{value}">{label}</option>'
        for value, label in (("", "All decisions"), ("pass", "Pass"), ("warn", "Warn"), ("fail", "Fail"))
    )
    category_options = '<option value="">All categories</option>' + "".join(
        f'<option value="{escape(category)}">{escape(category.title())}</option>'
        for category in report.categories
    )
    kind_options = (
        '<option value="">All checks</option>'
        '<option value="threshold">Thresholds</option>'
        '<option value="regression">Regressions</option>'
    )
    candidate_sections = []
    opened_failure = False
    for candidate in report.candidates:
        checks = []
        scanners = ", ".join(
            f"{name} {version}"
            for name, version in sorted(candidate.collection["scanner_versions"].items())
        )
        for check in candidate.checks:
            baseline = (
                _format_value(check.baseline, check.unit)
                if check.check_kind == "regression"
                else "—"
            )
            checks.append(
                f'<tr data-status="{check.status}" data-category="{escape(check.category)}" '
                f'data-kind="{check.check_kind}">'
                f'<td data-label="Status"><span class="check-state {check.status}">{check.status.upper()}</span></td>'
                f'<th scope="row" data-label="Check">{escape(check.label)}<small>{escape(check.category.title())} · {escape(check.source)}</small></th>'
                f'<td data-label="Observed">{escape(_format_value(check.observed, check.unit))}</td>'
                f'<td data-label="Baseline">{escape(baseline)}</td>'
                f'<td data-label="Change">{escape(_format_delta(check.delta, check.unit))}</td>'
                f'<td data-label="Required">{escape(_requirement(check.operator, check.threshold, check.unit))}</td>'
                f'<td data-label="Remediation">{escape(check.remediation)}</td>'
                "</tr>"
            )
        category_strip = "".join(
            f'<li><span>{escape(category.title())}</span><strong>{counts["passed"]}/{counts["total"]}</strong>'
            f'<i class="category-state {"has-failure" if counts["failed"] else ("has-warning" if counts["warnings"] else "is-clear")}"></i></li>'
            for category, counts in candidate.category_summary.items()
        )
        open_attribute = ""
        if candidate.decision == "fail" and not opened_failure:
            open_attribute = " open"
            opened_failure = True
        candidate_sections.append(
            f'<details class="candidate" data-decision="{candidate.decision}"{open_attribute} '
            f'data-search="{escape((candidate.name + " " + candidate.surface + " " + candidate.build_ref).lower())}">'
            f'<summary><span class="summary-copy"><span class="candidate-name">{escape(candidate.name)}</span>'
            f'<span class="candidate-meta">{escape(candidate.surface)} · {escape(candidate.build_ref)}</span></span>'
            f'<span class="summary-result"><span class="score">{candidate.passed_checks}/{candidate.total_checks}</span>'
            f'<span class="decision {candidate.decision}">{candidate.decision.upper()}</span></span></summary>'
            f'<div class="candidate-summary"><strong>{candidate.blocking_failures}</strong> blockers · '
            f'{candidate.warning_failures} advisories · candidate {escape(candidate.build_ref)} vs '
            f'baseline {escape(candidate.baseline_build_ref)} · '
            f'{escape(str(candidate.collection.get("performance_samples", "repeated")))}-sample median · '
            f'evidence captured {_iso(candidate.captured_at)}</div>'
            f'<div class="collection-line">{escape(candidate.collection["method"])} · '
            f'{escape(candidate.collection["device_profile"])} at '
            f'{escape(candidate.collection["viewport"])} · '
            f'{escape(candidate.collection["cache_state"])} cache · {escape(scanners)}</div>'
            f'<ul class="category-strip" aria-label="Category results">{category_strip}</ul>'
            '<div class="table-wrap"><table><caption>Rule evidence and remediation</caption>'
            '<thead><tr><th>Status</th><th>Check</th><th>Observed</th><th>Baseline</th><th>Change</th><th>Required</th><th>Remediation</th></tr></thead>'
            f'<tbody>{"".join(checks)}</tbody></table></div></details>'
        )
    summary = report.summary
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="description" content="Inspect deterministic web release decisions across accessibility, performance, SEO, security, and runtime reliability.">
  <meta property="og:title" content="Web Quality Gate">
  <meta property="og:description" content="A deterministic release decision backed by {summary['rule_count']} visible web-quality rules.">
  <meta property="og:image" content="web-quality-gate-social-preview.png">
  <title>Web Quality Gate report</title>
  <style>
    :root {{ color-scheme: dark; --ink:#f3f6f8; --muted:#9cabb4; --line:#2a3a42; --panel:#101b21; --panel-raised:#14242c; --base:#071116; --pass:#65dda2; --warn:#f3cb69; --fail:#ff8383; --accent:#8bdcff; }}
    * {{ box-sizing:border-box; }}
    html {{ scroll-behavior:smooth; }}
    body {{ margin:0; background:var(--base); color:var(--ink); font:16px/1.55 ui-sans-serif,system-ui,-apple-system,sans-serif; accent-color:var(--accent); }}
    ::selection {{ color:var(--base); background:var(--accent); }}
    .skip-link {{ position:fixed; left:16px; top:12px; z-index:10; padding:10px 14px; color:var(--base); background:var(--accent); transform:translateY(-180%); }} .skip-link:focus {{ transform:none; }}
    main {{ width:min(1180px,calc(100% - 32px)); margin:auto; padding:64px 0 96px; }}
    .policy-line {{ display:flex; justify-content:space-between; gap:24px; margin-bottom:64px; padding-bottom:14px; border-bottom:1px solid var(--line); color:var(--muted); font-size:.82rem; letter-spacing:.04em; }}
    h1 {{ max-width:850px; font-family:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif; font-size:clamp(3rem,7.5vw,6.2rem); font-weight:500; line-height:.92; letter-spacing:-.045em; text-wrap:balance; margin:0; }}
    .lede {{ max-width:68ch; color:var(--muted); font-size:1.12rem; margin:28px 0 44px; }}
    .summary {{ display:grid; grid-template-columns:repeat(4,1fr); border-block:1px solid var(--line); }}
    .metric {{ padding:22px 20px; border-right:1px solid var(--line); }} .metric:last-child {{ border:0; }}
    .metric strong {{ display:block; font-family:"Iowan Old Style",Georgia,serif; font-size:2.35rem; font-weight:500; line-height:1; font-variant-numeric:tabular-nums; }} .metric span {{ display:block; color:var(--muted); margin-top:8px; }}
    .filters {{ display:grid; grid-template-columns:2fr 1fr 1fr 1fr; gap:12px; margin:48px 0 16px; padding:18px; border:1px solid var(--line); background:var(--panel); }}
    label {{ color:var(--muted); font-size:.82rem; }} input,select {{ width:100%; min-height:46px; margin-top:6px; border:1px solid var(--line); border-radius:3px; background:#0b171d; color:var(--ink); padding:0 12px; }}
    input:hover,select:hover {{ border-color:#49616d; }} input:focus-visible,select:focus-visible,summary:focus-visible {{ outline:3px solid var(--accent); outline-offset:3px; }}
    .candidate {{ margin-top:14px; border:1px solid var(--line); background:var(--panel); }}
    .candidate[open] {{ background:var(--panel-raised); box-shadow:0 18px 42px rgba(0,0,0,.22); }}
    summary {{ display:flex; align-items:center; justify-content:space-between; gap:24px; min-height:92px; padding:20px 24px; cursor:pointer; list-style:none; }} summary::-webkit-details-marker {{ display:none; }} summary::before {{ content:"+"; flex:0 0 auto; width:24px; color:var(--muted); font:1.4rem/1 ui-monospace,monospace; }} details[open]>summary::before {{ content:"−"; color:var(--accent); }}
    .summary-copy {{ display:flex; flex:1; min-width:0; flex-direction:column; }} .candidate-name {{ font-size:1.24rem; font-weight:750; }} .candidate-meta {{ overflow:hidden; color:var(--muted); text-overflow:ellipsis; white-space:nowrap; margin-top:4px; }}
    .summary-result {{ display:flex; align-items:center; gap:18px; }} .score {{ color:var(--muted); font-variant-numeric:tabular-nums; }}
    .decision,.check-state {{ font-weight:850; letter-spacing:.09em; font-size:.71rem; }} .pass {{ color:var(--pass); }} .warn {{ color:var(--warn); }} .fail {{ color:var(--fail); }}
    .candidate-summary,.collection-line {{ padding:14px 24px; border-top:1px solid var(--line); color:var(--muted); font-size:.9rem; }} .candidate-summary strong {{ color:var(--ink); }} .collection-line {{ padding-top:0; border-top:0; font-size:.78rem; }}
    .category-strip {{ display:grid; grid-template-columns:repeat(5,1fr); margin:0; padding:0; border-top:1px solid var(--line); list-style:none; }} .category-strip li {{ position:relative; display:flex; justify-content:space-between; gap:8px; padding:14px 16px; border-right:1px solid var(--line); color:var(--muted); font-size:.76rem; }} .category-strip li:last-child {{ border:0; }} .category-strip strong {{ color:var(--ink); font-variant-numeric:tabular-nums; }} .category-state {{ position:absolute; inset:auto 0 0; height:2px; }} .category-state.is-clear {{ background:var(--pass); }} .category-state.has-warning {{ background:var(--warn); }} .category-state.has-failure {{ background:var(--fail); }}
    .table-wrap {{ overflow:auto; border-top:1px solid var(--line); }} table {{ width:100%; border-collapse:collapse; min-width:1120px; }} caption {{ position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); }}
    th,td {{ text-align:left; vertical-align:top; padding:15px 18px; border-top:1px solid var(--line); }} thead th {{ border-top:0; color:var(--muted); font-size:.73rem; text-transform:uppercase; letter-spacing:.09em; }} tbody th {{ min-width:230px; }} tbody th small {{ display:block; max-width:42ch; color:var(--muted); font-weight:400; line-height:1.35; margin-top:4px; }} tbody tr[data-status="fail"] {{ background:rgba(255,131,131,.025); }} tbody tr[data-status="warn"] {{ background:rgba(243,203,105,.025); }}
    [hidden] {{ display:none!important; }} #result-count {{ color:var(--muted); margin:0 0 22px; }} .empty-state {{ padding:36px; border:1px dashed var(--line); color:var(--muted); text-align:center; }}
    @media(max-width:760px) {{ main {{ width:min(100% - 20px,1180px); padding:32px 0 72px; }} .policy-line {{ align-items:flex-start; flex-direction:column; gap:4px; margin-bottom:44px; }} .summary {{ grid-template-columns:1fr 1fr; }} .metric:nth-child(2) {{ border-right:0; }} .metric:nth-child(-n+2) {{ border-bottom:1px solid var(--line); }} .filters {{ grid-template-columns:1fr; margin-top:36px; }} summary {{ align-items:flex-start; min-height:0; padding:18px 16px; gap:12px; }} .summary-result {{ align-items:flex-end; flex-direction:column-reverse; gap:3px; }} .candidate-meta {{ max-width:60vw; }} .category-strip {{ grid-template-columns:1fr 1fr; }} .category-strip li {{ border-bottom:1px solid var(--line); }} .category-strip li:nth-child(2n) {{ border-right:0; }} .category-strip li:last-child {{ grid-column:1/-1; }} .table-wrap {{ overflow:visible; }} table {{ min-width:0; }} thead {{ position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); }} tbody,tr,th,td {{ display:block; }} tbody tr {{ padding:16px; border-top:1px solid var(--line); }} tbody th,tbody td {{ min-width:0; padding:5px 0; border:0; }} tbody th::before,tbody td::before {{ content:attr(data-label); display:block; color:var(--muted); font-size:.68rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; margin-bottom:2px; }} tbody th {{ margin:6px 0; }} }}
    @media(prefers-reduced-motion:reduce) {{ html {{ scroll-behavior:auto; }} }}
  </style>
</head>
<body>
<a class="skip-link" href="#candidates">Skip to release candidates</a>
<main>
  <div class="policy-line"><span>Web Quality Gate · {escape(report.policy_name)}</span><span>Snapshot {_iso(report.generated_as_of)}</span></div>
  <h1>Ship when the evidence clears.</h1>
  <p class="lede">A deterministic release review across {summary['rule_count']} public rules. Every decision names the observed value, baseline, allowed change, and concrete remediation.</p>
  <section class="summary" aria-label="Gate summary">
    <div class="metric"><strong>{summary['candidate_count']}</strong><span>release candidates</span></div>
    <div class="metric"><strong>{summary['passed']}</strong><span>cleared to ship</span></div>
    <div class="metric"><strong>{summary['blocked']}</strong><span>blocked releases</span></div>
    <div class="metric"><strong>{summary['checks_evaluated']}</strong><span>checks evaluated</span></div>
  </section>
  <section class="filters" aria-label="Report filters">
    <label>Search candidates<input id="candidate-search" type="search" placeholder="Name, surface, or build"></label>
    <label>Decision<select id="decision-filter">{decision_options}</select></label>
    <label>Category<select id="category-filter">{category_options}</select></label>
    <label>Check type<select id="kind-filter">{kind_options}</select></label>
  </section>
  <p id="result-count" aria-live="polite">{summary['candidate_count']} candidates shown.</p>
  <section id="candidates">{"".join(candidate_sections)}</section>
  <p id="empty-state" class="empty-state" hidden>No candidates match these filters.</p>
</main>
<script>
  const search = document.querySelector('#candidate-search');
  const decision = document.querySelector('#decision-filter');
  const category = document.querySelector('#category-filter');
  const kind = document.querySelector('#kind-filter');
  const candidates = [...document.querySelectorAll('.candidate')];
  const count = document.querySelector('#result-count');
  const empty = document.querySelector('#empty-state');
  function applyFilters() {{
    const term = search.value.trim().toLowerCase();
    let visible = 0;
    candidates.forEach((candidate) => {{
      const showCandidate = (!term || candidate.dataset.search.includes(term)) && (!decision.value || candidate.dataset.decision === decision.value);
      let visibleChecks = 0;
      candidate.querySelectorAll('tbody tr').forEach((row) => {{
        const showCategory = !category.value || row.dataset.category === category.value;
        const showKind = !kind.value || row.dataset.kind === kind.value;
        const showCheck = showCategory && showKind;
        row.hidden = !showCheck;
        if (showCheck) visibleChecks += 1;
      }});
      candidate.hidden = !showCandidate || visibleChecks === 0;
      if (!candidate.hidden) {{
        visible += 1;
        if (category.value || kind.value) candidate.open = true;
      }}
    }});
    count.textContent = `${{visible}} candidate${{visible === 1 ? '' : 's'}} shown.`;
    empty.hidden = visible !== 0;
  }}
  [search, decision, category, kind].forEach((control) => control.addEventListener('input', applyFilters));
</script>
</body>
</html>
"""


def write_reports(report: QualityReport, output_dir: Path) -> Dict[str, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "json": output_dir / "quality-report.json",
        "markdown": output_dir / "quality-report.md",
        "html": output_dir / "quality-report.html",
    }
    paths["json"].write_text(json.dumps(report_payload(report), indent=2) + "\n")
    paths["markdown"].write_text(render_markdown(report))
    paths["html"].write_text(render_html(report))
    return paths
