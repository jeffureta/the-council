# Security Policy for `the-council`

## Reporting a Vulnerability

If you discover a security issue or potential credential leak vector in `the-council`, please report it privately instead of opening a public issue:

- Use **GitHub Security Advisories** ("Report a vulnerability" under the repository's **Security** tab), or contact the maintainer directly.
- Include reproduction steps, affected files, and any suggested mitigation.

## Credential & Data Hygiene

- Never commit OpenMausBot admin tokens, OpenRouter API keys, or private `research/` outputs.
- Store credentials in environment variables or secure local keystores outside the repository.
