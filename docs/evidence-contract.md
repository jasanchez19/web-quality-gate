# Evidence contract

`data/candidates.json` contains normalized release snapshots. Each candidate has an ID, display name,
surface, reserved demonstration URL, build reference, capture timestamp, collection method, dated
baseline, and evidence object.

The included policy expects five evidence groups:

- `accessibility`: violation counts and the name-role-value outcome
- `performance`: at least three complete samples of Lighthouse score, LCP, CLS, INP, and TTFB, aggregated
  by median
- `seo`: title, meta description, canonical, and indexability state
- `security`: HTTPS and selected response-header presence
- `reliability`: broken links, failed requests, console errors, and mixed content

The loader calculates every performance median from the supplied sample array. The evaluator does not
trust a candidate-supplied aggregate or overall score. Numeric values must be finite and cannot be
booleans; count and timing domains cannot be negative.

## Adapter boundary

A production pipeline should collect evidence with tools it already trusts, then map the results into this
contract. `webgate normalize lighthouse` and `webgate normalize axe` implement the first two adapters with
minimal retained fields. Keep raw authenticated browser artifacts outside the public repository. Every
candidate names its scanner versions, viewport or device profile, cache state, and collection time.

The bundled adapter fixtures use reserved `.test` URLs and synthetic findings. They contain no DOM dump,
request body, cookie, account identifier, private hostname, or client material.
