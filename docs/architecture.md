# Architecture

Web Quality Gate separates evidence collection from release policy. That boundary keeps the included
demonstration deterministic and lets a CI pipeline normalize evidence from its own trusted scanners.

```text
raw Lighthouse / axe excerpts
            |
            v
bounded adapters -> repeated samples -> deterministic median
            |
            v
load_workspace() -> validate contracts -> evaluate_workspace()
                         ^                    ^
                         |                    |
                  strict types          dated baseline
                                              |
                                              v
                                 JSON / Markdown / HTML
                                              |
                                              v
                                 CI decision and review
```

## Modules

- `adapters.py` maps bounded Lighthouse and axe results without retaining raw page content.
- `aggregation.py` validates repeated lab samples and calculates deterministic medians.
- `loader.py` validates the policy, strict evidence domains, timestamps, baselines, and collection method.
- `evaluator.py` resolves dotted evidence paths, applies operators, fails closed on missing evidence,
  and derives pass, warn, or fail decisions.
- `reporting.py` serializes the complete evidence chain and escapes candidate-controlled report text.
- `github_output.py` produces Step Summaries and workflow annotations.
- `cli.py` exposes normalization, validation, aggregate analysis, and one-candidate CI checks.

The public seam is `load_workspace() -> evaluate_workspace() -> write_reports()`. Scanner-specific
adapters normalize Lighthouse and axe output before this seam. Link-crawl, browser-log, and response-
header adapters can occupy the same boundary without changing the policy engine.

## Decision model

Every rule is either a blocker or an advisory. A failed blocker produces `FAIL`. When all blockers pass
but an advisory fails, the candidate produces `WARN`. A candidate produces `PASS` only when every rule
passes. Missing evidence and values outside the declared type/domain fail according to the rule's severity
rather than disappearing from the result. Regression rules compare the candidate median with a dated
baseline and block changes beyond a public budget.
