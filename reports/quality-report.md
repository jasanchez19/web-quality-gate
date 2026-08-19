# Web Quality Gate report

Generated as of `2026-08-19T18:30:00Z` from synthetic normalized audit evidence.

| Candidate | Decision | Passed | Blockers | Advisories |
| --- | --- | ---: | ---: | ---: |
| Storefront release candidate | PASS | 26/26 | 0 | 0 |
| Documentation preflight | WARN | 25/26 | 0 | 1 |
| Account settings regression | FAIL | 21/26 | 4 | 1 |
| Campaign landing-page regression | FAIL | 14/26 | 11 | 1 |

## Storefront release candidate

Candidate `release/2026.08.19-rc3` compared with baseline `release/2026.08.12`. Collection: Synthetic adapter contract rehearsal; 5 performance samples aggregated by median.

- No failed checks or advisories.

## Documentation preflight

Candidate `docs/1842` compared with baseline `docs/1811`. Collection: Synthetic adapter contract rehearsal; 5 performance samples aggregated by median.

- **WARN · Meta description is present:** observed `no`; required `equal to yes`. Write a concise page-specific meta description.

## Account settings regression

Candidate `feature/profile-controls@9f14c2a` compared with baseline `release/account-stable`. Collection: Synthetic adapter contract rehearsal; 5 performance samples aggregated by median.

- **FAIL · Critical accessibility violations:** observed `1 violation`; required `at most 0 violations`. Resolve every critical violation and rerun the accessibility scan.
- **FAIL · Serious accessibility violations:** observed `2 violations`; required `at most 0 violations`. Fix serious violations before approving the release.
- **WARN · Moderate accessibility violations:** observed `4 violations`; required `at most 2 violations`. Triage moderate findings and record accepted exceptions.
- **FAIL · Interactive controls expose name, role, and value:** observed `no`; required `equal to yes`. Add or repair accessible names, native roles, and state exposure for controls.
- **FAIL · Content-Security-Policy is present:** observed `no`; required `equal to yes`. Deploy a tested Content Security Policy that matches the page's real resource needs.

## Campaign landing-page regression

Candidate `campaign/fall-launch@71be620` compared with baseline `campaign/summer-stable`. Collection: Synthetic adapter contract rehearsal; 5 performance samples aggregated by median.

- **FAIL · Lighthouse performance score:** observed `0.72`; required `at least 0.9`. Profile the slow path and restore the score to 0.90 or higher.
- **FAIL · Largest Contentful Paint:** observed `4180 ms`; required `at most 2500 ms`. Reduce render delay, resource latency, or hero-asset cost until LCP is 2.5 seconds or less.
- **FAIL · Cumulative Layout Shift:** observed `0.18`; required `at most 0.1`. Reserve layout space and remove late shifts until CLS is 0.10 or less.
- **FAIL · Interaction to Next Paint:** observed `284 ms`; required `at most 200 ms`. Break up long tasks and reduce interaction work until INP is 200 ms or less.
- **WARN · Time to First Byte:** observed `940 ms`; required `at most 800 ms`. Inspect origin latency, cache policy, and redirects before the next release.
- **FAIL · Broken internal links:** observed `3 links`; required `at most 0 links`. Repair or remove every broken internal link.
- **FAIL · Failed network requests:** observed `1 request`; required `at most 0 requests`. Resolve failed first-party requests and classify any deliberate blocked request.
- **FAIL · Browser console errors:** observed `1 error`; required `at most 0 errors`. Remove uncaught errors and failed runtime assertions.
- **FAIL · Performance score regression:** observed `0.72`; required `regression at most 0.03`. Compare the candidate with its baseline and recover the lost Lighthouse score.
- **FAIL · Largest Contentful Paint regression:** observed `4180 ms`; required `regression at most 400 ms`. Inspect the changed render path and keep median LCP growth within 400 ms.
- **FAIL · Cumulative Layout Shift regression:** observed `0.18`; required `regression at most 0.03`. Identify new layout movement and keep median CLS growth within 0.03.
- **FAIL · Interaction to Next Paint regression:** observed `284 ms`; required `regression at most 40 ms`. Profile new interaction work and keep median INP growth within 40 ms.
