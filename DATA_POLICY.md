# Data policy

All candidate names, URLs, build references, timestamps, measurements, and findings in this repository
are synthetic. The examples use the reserved `.test` domain and do not identify a real organization,
customer, employer, application, or deployment.

The project intentionally stores normalized audit evidence rather than raw browser archives. Do not add
cookies, authenticated HTML, request bodies, session recordings, access tokens, private hostnames,
customer analytics, or screenshots from a private system.

Do not add real client, employer, school, team, project, product, campaign, or infrastructure identifiers,
even when the underlying technical detail seems harmless. Use neutral synthetic labels and reserved
`.test` domains. Remove personal email addresses, phone numbers, home paths, IP or MAC addresses, query
strings, account IDs, and image metadata before publication.

Public contributions should use synthetic fixtures or evidence from a site the contributor is authorized
to test and publish. Redact query strings, internal routes, account identifiers, and infrastructure details
before committing any real audit material.

`scripts/audit_public.py` checks committed text, fixture URLs, and PNG metadata. A private local denylist
can be supplied through `PUBLIC_AUDIT_DENY_TERMS` for names that should not be written into the public
scanner itself. Gitleaks and a full-history author/secret review remain separate publication gates.
