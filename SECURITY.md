# Security Policy

## Supported versions

Only the latest `main` branch is supported with security updates.

## Reporting a vulnerability

Please report vulnerabilities privately via GitHub's
[Security Advisories](https://github.com/Raf-Hs/eduflow-ai/security/advisories/new)
or by emailing the maintainer. Do not open a public issue with exploit details.
We aim to acknowledge reports within 72 hours.

## Security design

- **Authentication:** JWT bearer tokens (HS256) with configurable expiry.
- **Authorization:** role-based access control (`admin`, `advisor`, `analyst`,
  `viewer`) enforced per route and per agent tool.
- **Rate limiting:** sliding window per client, Redis-backed when available.
- **Input validation:** Pydantic schemas on every endpoint; prompt-injection
  pattern rejection and untrusted-content delimiting for agent inputs.
- **Secrets:** environment variables only. `.env` is git-ignored and
  `.env.example` contains no real credentials.
- **PII minimization:** OULAD identifiers are pseudonymous; no re-identification
  is attempted. Only the fields needed for academic support are exposed.
- **Human oversight:** external communication and consequential actions
  require an authorized human approval; all decisions are audited.
- **Auditability:** support case reviews, agent executions and report
  generation write to an audit log.

## Known limitations

- The default development secret key and SQLite database are for local use
  only. Production deployments must set a strong `SECRET_KEY` and use
  PostgreSQL with TLS.
- The in-memory rate limiter and LangGraph checkpointer are per-process.
- Demo accounts are seeded only when `SEED_DEMO_USERS=true`; disable this in
  production and integrate an institutional identity provider.
