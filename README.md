# Web Quality Gate

Web Quality Gate turns normalized browser and audit evidence into deterministic release decisions. It
checks accessibility, performance, SEO, security headers, and runtime reliability against a public
policy, then writes JSON, Markdown, and responsive HTML reports.

The bundled candidates and measurements are synthetic. They demonstrate the release workflow without
scanning a private or production website.

![Web Quality Gate release overview](docs/images/quality-gate-desktop-overview.png)

The report keeps the complete decision chain visible: the candidate median, dated baseline, allowed
change, severity, source, and remediation for every rule. Search and filters let a reviewer isolate one
build, decision, quality category, or regression without installing the package.

## What the gate evaluates

The versioned demonstration policy contains 22 absolute thresholds and four regression budgets:

| Category | Evidence |
| --- | --- |
| Accessibility | Critical, serious, and moderate automated findings; name-role-value behavior |
| Performance | Five-sample medians for Lighthouse score, LCP, CLS, INP, and TTFB; baseline deltas |
| SEO | Document title, meta description, canonical URL, and indexability |
| Security | HTTPS enforcement and selected response headers |
| Reliability | Broken links, failed requests, console errors, and mixed content |

Each candidate moves through the same small public seam:

```mermaid
flowchart LR
  Scanner[Trusted Lighthouse and axe results] --> Normalize[Bounded adapters]
  Normalize --> Samples[Repeated samples and median]
  Policy[Versioned policy] --> Evaluate[Rule evaluation]
  Baseline[Dated baseline] --> Evaluate
  Samples --> Evaluate
  Evaluate --> Decision{Pass, warn, or fail}
  Decision --> JSON[JSON evidence]
  Decision --> Markdown[Markdown summary]
  Decision --> HTML[Interactive report]
  Decision --> CI[CI exit code, summary, annotations]
```

## Quick start

With `uv`:

```bash
uv sync --extra dev
uv run webgate validate --data-dir data
uv run webgate analyze --data-dir data --output-dir reports
uv run webgate check storefront-release --data-dir data --github --fail-on-blocked
uv run webgate normalize lighthouse examples/raw/lighthouse.json
uv run webgate normalize axe examples/raw/axe.json
uv run pytest
uv run ruff check .
```

With a standard virtual environment:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
webgate validate --data-dir data
webgate analyze --data-dir data --output-dir reports
```

The analysis command writes:

- `reports/quality-report.json` for automation and evidence inspection
- `reports/quality-report.md` for pull requests and repository review
- `reports/quality-report.html` for an interactive release view

`webgate normalize` demonstrates the adapter seam with sanitized, minimal scanner excerpts. The
Lighthouse adapter retains one performance sample and four SEO outcomes; the axe adapter retains finding
counts and the name-role-value outcome. It does not copy DOM snapshots, request bodies, or node HTML.

## Seeded release snapshot

The fixed report timestamp keeps CI output reproducible. The included fixture produces:

- 4 release candidates and 104 rule evaluations
- 1 candidate cleared to ship
- 1 candidate with a non-blocking advisory
- 2 blocked candidates with 15 blocking findings
- 3 advisory findings across the complete snapshot

These figures describe synthetic evidence, not measurements from a production website.

## Visual walkthrough

The report opens the first blocked release so its evidence is visible immediately. On a narrow screen,
the rule table becomes a labeled evidence sequence instead of forcing a desktop-width table.

<p align="center">
  <img src="docs/images/quality-gate-mobile.png" alt="Web Quality Gate mobile release report" width="31%">
  <img src="docs/images/quality-gate-evidence.png" alt="Blocked release with performance baselines, deltas, and remediation" width="66%">
</p>

## Deterministic decisions

Rules live in `data/policy.json`; report code does not contain a second hidden threshold set. Each rule
names a dotted evidence path, comparison operator, threshold, severity, remediation, and source.

```json
{
  "id": "perf-lcp",
  "path": "performance.lcp_ms",
  "operator": "lte",
  "threshold": 2500,
  "value_type": "number",
  "minimum": 0,
  "maximum": null,
  "severity": "blocker"
}
```

A failed blocker produces `FAIL`. A candidate with no blocker failures and at least one advisory produces
`WARN`. A candidate produces `PASS` only when every rule passes. Missing evidence, boolean-as-number
coercion, non-finite values, and impossible negative counts fail closed.

The CI-facing command returns exit code `1` for a blocked candidate:

```bash
webgate check storefront-release --data-dir data --github --fail-on-blocked
```

See [`docs/release-policy.md`](docs/release-policy.md),
[`docs/evidence-contract.md`](docs/evidence-contract.md), and
[`docs/architecture.md`](docs/architecture.md) for the complete contract.

## Collection boundary

This repository evaluates supplied evidence; it does not crawl arbitrary URLs or authenticate to a site.
A production pipeline should collect evidence with its approved Lighthouse, accessibility, header,
link-crawl, and browser-log tools. The included Lighthouse and axe adapters demonstrate the bounded
normalization step; the remaining evidence groups stay scanner-agnostic.

Keeping collection outside the gate has two useful consequences: the demonstration stays deterministic,
and raw cookies, request bodies, authenticated HTML, and private routes do not enter the public project.

## Repository map

```text
data/                    Synthetic release candidates and public policy
docs/                    Architecture, evidence contract, and rule rationale
examples/raw/            Sanitized minimal Lighthouse and axe adapter fixtures
reports/                 Reproducible JSON, Markdown, and HTML reports
scripts/audit_public.py  Secret, privacy, and scope scan
scripts/visual_qa.mjs    Bounded desktop/mobile interaction and screenshot QA
src/web_quality_gate/    Loader, policy evaluator, reporting, and CLI
tests/                   Contract, behavior, escaping, report, and CLI tests
```

## Quality and privacy gates

```bash
uv run ruff check .
uv run pytest
uv run webgate validate --data-dir data
uv run webgate analyze --data-dir data --output-dir reports
uv run python scripts/audit_public.py
uv run python scripts/check_visual_manifest.py
uv build
gitleaks detect --source . --no-banner --redact
```

GitHub Actions runs lint, tests, adapter normalization, validation, passing and blocked candidate checks,
Step Summary generation, pull-request annotations, deterministic report regeneration, visual-manifest
verification, the public-scope audit, and package builds on Python 3.9 and 3.12. Third-party actions are
pinned to full commit SHAs. The live report can deploy to GitHub Pages only after both test jobs pass.

## What this demonstrates

- Release criteria translated into explicit, inspectable CI policy
- Accessibility, Core Web Vitals, SEO, response-header, and browser-runtime QA judgment
- Fail-closed handling for incomplete evidence
- Strict type/domain validation that rejects Python boolean-number coercion
- Repeated measurement aggregation and candidate-versus-baseline regression budgets
- Bounded Lighthouse and axe adapters plus GitHub-native review output
- Machine-readable results and reviewer-friendly remediation detail
- Python packaging, CLI design, behavior tests, CI, and responsive reporting
- Public documentation designed around synthetic evidence and a clear collection boundary

## Limits

The evidence fixture is small and authored for this repository. It proves evaluator behavior, not scanner
accuracy. Automated accessibility checks cannot replace keyboard, screen-reader, zoom, motion, and content
review. Header presence does not prove that a policy is safe. Lab measurements also need a documented
device, network, cache, and sampling method before they should block a real deployment. The bundled five-
sample medians demonstrate the mechanism with synthetic measurements; they are not field data.

A production rollout would add adapters for the remaining evidence groups, route manifests, approved
exceptions with expiration dates, artifact signing, field-data handling, and separate policies for public,
authenticated, and high-risk surfaces.

## License

MIT
