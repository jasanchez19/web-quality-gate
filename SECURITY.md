# Security policy

## Supported version

Security fixes apply to the latest release on `main`.

## Reporting a vulnerability

Use GitHub's private vulnerability-reporting feature. Do not open a public issue with exploit details,
tokens, private URLs, or captured user data.

## Scope

This repository evaluates supplied JSON evidence. It does not crawl arbitrary URLs, authenticate to a
website, execute remediation, or change response headers. The HTML report escapes candidate-controlled
text before rendering it.

The bundled header rules are release-policy checks, not a complete penetration test. A passing result
does not prove that a website is secure. Scanner adapters retain only bounded numeric and boolean evidence;
review raw scanner exports for private DOM, request, account, and network data before normalization.
