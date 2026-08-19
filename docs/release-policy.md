# Release policy

The demonstration policy contains 22 absolute thresholds and four candidate-versus-baseline regression
budgets. Thresholds are public JSON, not hidden report logic.

Performance uses a Lighthouse score floor plus the good Core Web Vitals thresholds for LCP, CLS, and INP.
TTFB is advisory because it is diagnostic rather than a Core Web Vital. Accessibility blocks critical and
serious automated findings and broken name-role-value behavior. SEO, response headers, and runtime checks
cover common release failures. Performance score, LCP, CLS, and INP also have explicit regression budgets.

These rules are an example policy, not a universal standard. Teams should calibrate their rule set to the
tested surface, risk, collection method, and exception process. Automated accessibility checks do not
replace keyboard, screen-reader, zoom, motion, or content review. Header presence does not prove that a
policy is safe or correctly configured.

## CI behavior

```bash
webgate check storefront-release --data-dir data --github --fail-on-blocked
```

The command returns exit code `1` only for a blocked candidate. `--github` appends a Step Summary when
`GITHUB_STEP_SUMMARY` is present and emits warning/error workflow annotations for findings. Advisories
remain visible without failing the job. Remove `--fail-on-blocked` when a pipeline needs an informational
result during rollout.
