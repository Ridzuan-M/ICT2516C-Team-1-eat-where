# Security Policy

## Secrets Management (SR-10, §8.2.4)

- **No secrets in source code or images.** All credentials (DB password, JWT signing
  key, Redis password, Maps API key) are stored in a `.env` file loaded at runtime via
  `pydantic-settings`.
- `.env` is excluded from Git via `.gitignore`; only `.env.example` (a template with no
  real values) is committed.
- The real `.env` lives only on the EC2 host. Deployment workflows never read or write it.
- Before sharing the repository (e.g. with module instructors), it is scanned for
  accidentally committed secrets. Automated secret scanning (Gitleaks) runs in CI on
  every push, and as a pre-commit hook locally.

## Reporting a Vulnerability

This is an academic project for ICT2516C. Internal team members should report any
discovered vulnerability by opening a **private** issue or contacting a CODEOWNER
directly, including reproduction steps and affected files. Do not disclose publicly.

## Security Controls Reference

The full set of security requirements (SR-01 to SR-11) and their implementation is
documented in *Report 1: Secure Software Requirement Analysis and Design*. Key controls:
| ID | Control |
|----|---------|
| SR-01 | bcrypt password hashing |
| SR-02 | JWT in HttpOnly cookies, session expiry |
| SR-03 | Rate limiting on auth endpoints (Nginx) |
| SR-04 | Pydantic validation + parameterized queries (SQLAlchemy) |
| SR-05 | RBAC + object-level ownership checks |
| SR-06 | Admin privilege control |
| SR-07 | Unauthenticated access restriction |
| SR-08 | DoS protection (rate limit, query timeout, Redis cache) |
| SR-09 | Secure frontend design (no secrets/tokens in DOM/URL) |
| SR-10 | Secrets management & code separation |
| SR-11 | Audit logging of privileged actions |
