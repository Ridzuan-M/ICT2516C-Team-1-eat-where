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
| ID | Security Requirement | Implementation | References |
|----|----------------------|----------------|------------|
| SR-01 | Secure Password Storage | bcrypt password hashing | FR-AM01, FR-AM03, FR-AM05, NFR-01 |
| SR-02 | Session Management | JWT in HttpOnly cookies with session expiry | FR-AM05, NFR-01 |
| SR-03 | Rate Limiting on Login & Registration | Rate limiting on authentication endpoints (Nginx) | FR-AM01, FR-AM05 |
| SR-04 | Input Validation & Sanitisation | Pydantic validation and SQLAlchemy parameterized queries | FR-AM01, FR-AM03, FR-RV01 |
| SR-05 | Authorisation & Access Control (RBAC) | RBAC with object-level ownership checks | FR-AM02, FR-AM03, FR-AM04, FR-RV01 |
| SR-06 | Administrator Privilege Control | Server-side administrator privilege enforcement | FR-AM04, FR-RV01 |
| SR-07 | Unauthenticated Access Restriction | Restrict unauthenticated users to read-only access | FR-AM02, FR-RV02, FR-RV03 |
| SR-08 | DoS Protection & Caching | Rate limiting, query timeout, and Redis response caching | NFR-02 |
| SR-09 | Secure Frontend Design | No secrets or session tokens exposed in the DOM or URL | NFR-03 |
| SR-10 | Secrets Management & Code Separation | Runtime `.env` configuration with no hardcoded secrets | NFR-01 |
| SR-11 | Audit Logging | Audit logging of authentication and privileged administrative actions | FR-AM04, FR-AM05, FR-RV01 |

## Functional Requirements Reference

### Account Management

| ID | Requirement |
|----|-------------|
| FR-AM01 | User Registration (Create) |
| FR-AM02 | View Profile (Read) |
| FR-AM03 | Update Profile (Update) |
| FR-AM04 | Delete Account (Delete) |
| FR-AM05 | User Login |

### Core Features

| ID | Requirement |
|----|-------------|
| FR-RV01 | Write & Manage Reviews |
| FR-RV02 | Search & Filter Restaurants |
| FR-RV03 | Restaurant Maps |

## Non-Functional Requirements Reference

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-01 | Security | Authentication & Session Management |
| NFR-02 | Performance | Response Time |
| NFR-03 | Usability | Responsive Design |
