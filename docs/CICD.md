# CI/CD & Secure Development Pipeline

This document describes how the team practises secure software development from a
developer's machine through to the production AWS VM, the tools used at each
stage, what each tool is, and the threats it mitigates. Control IDs (SR-xx) refer
to *Report 1: Secure Software Requirement Analysis and Design*.

## Pipeline at a glance

Security is enforced at every stage — local commit, the `dev` CI gate, the `main`
CI gate, deployment, and runtime — so a weakness that slips past one stage is
still caught by the next (defence in depth).

## Branch strategy & where the checks run

The project uses **two branch-specific workflows** so checks are comprehensive
where work is integrated and fast where it is released:

| Branch | Workflow | Trigger | Checks | Purpose |
|--------|----------|---------|--------|---------|
| `dev` | [`dev.yml`](../.github/workflows/dev.yml) | push/PR to `dev` + weekly schedule | **Heavy:** code hygiene (ruff + ruff-format + bandit + eslint), tests, compose validation, **and the full security suite** (Gitleaks, pip-audit, npm audit, Bandit + Semgrep SAST, Hadolint, Trivy) | Catch quality and security problems early, on the integration branch. |
| `main` | [`main.yml`](../.github/workflows/main.yml) | push/PR to `main` + manual | **Lean:** lint, tests, compose validation, Gitleaks, Trivy — then **deploy** on push | Fast confirmation of already-vetted code, then ship to the VM. |

Flow: feature branch → **PR into `dev`** (heavy gate) → merge → **PR `dev` → `main`**
(lean gate + code-owner review) → merge → **auto-deploy** to EC2.

**Security scan locations.** The full set of security scans runs in the `dev`
workflow ([`dev.yml`](../.github/workflows/dev.yml)) — Gitleaks (secrets), Bandit
(Python SAST) + Semgrep (Python & JS/React SAST), pip-audit + npm audit
(dependencies), Hadolint (container config), and Trivy (image CVEs). `main.yml`
re-runs the fast subset (Gitleaks + Trivy) on the exact artifact it deploys.
**DAST** (OWASP ZAP) runs in its own workflow ([`dast.yml`](../.github/workflows/dast.yml)).

> **Note on CodeQL:** GitHub's CodeQL code-scanning requires GitHub Advanced
> Security, which is not available on free **private** repositories. Python SAST
> is therefore provided by **Bandit**; CodeQL can be added if the repository is
> made public or GitHub Advanced Security is enabled.

The diagram source is [`diagrams/secure-pipeline.puml`](diagrams/secure-pipeline.puml)
(PlantUML). Render it to SVG/PNG for the report with the PlantUML CLI, the
[online server](https://www.plantuml.com/plantuml), or the VS Code PlantUML
extension:

```bash
# from docs/diagrams/
docker run --rm -v "$PWD":/data plantuml/plantuml -tsvg secure-pipeline.puml
```

![Secure development pipeline](diagrams/secure-pipeline.svg)

> If the image above does not render on GitHub, generate `secure-pipeline.svg`
> with the command above (GitHub does not render `.puml` inline).

---

## Stage ① — Local: pre-commit hooks

Configured in [`.pre-commit-config.yaml`](../.pre-commit-config.yaml). They run
automatically on `git commit` (after each teammate runs `pre-commit install`),
catching problems **before** code ever leaves the machine — the cheapest place
to fix them.

| Hook | What it is | What it mitigates |
|------|-----------|-------------------|
| **Gitleaks** | Scans staged changes for secrets (API keys, passwords, tokens) using regex/entropy rules. | Committing credentials to git history — **SR-10**. A leaked secret in history is exposed even if later deleted. |
| **detect-private-key** | Flags PEM/SSH private keys in a commit. | Accidentally committing the deploy key or TLS private key — **SR-10**. |
| **check-added-large-files** | Blocks files over 1 MB. | Bloating the repo and accidentally committing build artifacts, DB dumps, or binaries that may contain data. |
| **check-yaml** | Parses YAML files for validity. | Broken workflow/compose YAML reaching CI and wasting runner time. |
| **check-merge-conflict** | Detects leftover `<<<<<<<` conflict markers. | Shipping unresolved merge conflicts into the codebase. |
| **trailing-whitespace / end-of-file-fixer** | Normalises whitespace and final newlines. | Noisy diffs and inconsistent formatting across a 7-person team. |
| **ruff** | Fast Python linter (pyflakes + pycodestyle + more) and formatter. | Bugs (undefined names, unused imports) and style drift before review. |

> Pre-commit is the *first* secret-scanning layer; Gitleaks also runs in CI as a
> backstop in case a teammate hasn't installed the hooks locally.

---

## Stage ② — CI on `dev` (heavy gate: `dev.yml`)

Every push/PR to `dev` runs the full suite below, plus a weekly scheduled run to
catch newly-disclosed CVEs. A PR cannot merge until all checks pass and a code
owner approves.

### Code hygiene & tests

| Tool | What it is | What it mitigates |
|------|-----------|-------------------|
| **ruff** | Python linter for the backend. | Latent bugs and inconsistent code reaching `dev`. |
| **ruff format --check** | Verifies code matches the canonical format. | Formatting drift and noisy diffs across a 7-person team. |
| **Bandit** | Python **security** linter — flags insecure code patterns (eval, weak crypto, hard-coded passwords, etc.). | Code-level security anti-patterns — best-practice **SAST** for Python. |
| **ESLint** | JavaScript/React linter for the frontend. | Frontend bugs, unsafe patterns, and style drift. |
| **pytest** | Backend test runner. | Regressions in API/business logic. |
| **Vitest** | Frontend test runner. | Regressions in React components. |
| **docker compose config** | Validates the compose file resolves and parses. | Broken infrastructure definitions reaching deployment. |

### Security scans

| Tool | What it is | What it mitigates |
|------|-----------|-------------------|
| **Gitleaks** | Secret scanner over the full git history. | Hard-coded credentials in the repo — **SR-10**. Backstops the local hook. |
| **pip-audit** | Checks Python dependencies against the vulnerability database (PyPA/OSV). | Known-vulnerable backend libraries — software supply-chain risk (**§9.2**, OWASP A03:2025). |
| **npm audit** | Checks **production** JavaScript dependencies for known advisories (`--omit=dev`). | Known-vulnerable frontend libraries that ship to production — supply-chain risk (**§9.2**). |
| **Bandit** | Python SAST — flags insecure code patterns (eval, weak crypto, hard-coded secrets, etc.). | Injection and other code-level flaws in the backend — **SR-04**. (Runs in the backend-quality job.) |
| **Semgrep** | Cross-language SAST (Python + JS/React rulesets). Works on free private repos (no GHAS needed). | Code-level flaws across backend **and** frontend — XSS sinks, injection, unsafe patterns (**SR-04**, **SR-09**). Report-only initially. |
| **Hadolint** | Dockerfile linter for best practices. | Insecure container builds — e.g. running as root, unpinned base images (**§7**). |
| **Trivy** | Container image vulnerability scanner. | Vulnerable OS packages/libraries baked into images; fails the build on **fixable** HIGH/CRITICAL CVEs (**§7**, **§9.2**). |

## Stage ③ — CI on `main` (lean gate: `main.yml`)

Code reaching `main` was already vetted on `dev`, so `main` runs a fast
confirmation before deploying:

| Check | Why it still runs on `main` |
|-------|------------------------------|
| **ruff + ESLint** | Catch anything introduced in the release PR. |
| **pytest + Vitest** | Confirm the release still passes all tests. |
| **docker compose config** | Confirm the infra definition is valid before deploy. |
| **Gitleaks** | Final secret check before code reaches production. |
| **Trivy** | Scan the exact image artifact that will be deployed. |

Only after all of the above pass does the **deploy** job run (on push to `main`).

### Supporting automation — Dependabot

| Tool | What it is | What it mitigates |
|------|-----------|-------------------|
| **Dependabot** | GitHub bot that opens weekly PRs to update vulnerable/outdated dependencies (pip, npm, GitHub Actions). | Dependencies drifting out of date and accumulating known CVEs — **§9.2** supply-chain failures. |

### Dynamic scanning — DAST ([`dast.yml`](../.github/workflows/dast.yml))

The scans above are **static** (SAST — they read code/config). DAST complements
them by testing the **running** application like an external attacker.

| Tool | What it is | What it mitigates |
|------|-----------|-------------------|
| **OWASP ZAP** (baseline) | Brings the full stack up in the runner and probes it over HTTP — checks security headers, looks for reflected XSS, injection, and misconfigurations against the live app. | Runtime/behavioural flaws SAST can't see — validates **SR-04** (injection) and **SR-09** (headers) end-to-end. |

It runs on a manual trigger and weekly schedule (not per-push — it's slow and
needs the app running), and is **report-only** until the application has real
endpoints (Layers 5/6) worth attacking. The HTML report uploads as a run artifact.

---

## Stage ④ — Continuous Deployment (deploy job in `main.yml`)

On push to `main`, the deploy job runs (after the lean checks pass) and ships to
the AWS EC2 VM. Full setup is in [DEPLOYMENT.md](DEPLOYMENT.md).

| Tool / practice | What it is | What it mitigates |
|-----------------|-----------|-------------------|
| **appleboy/ssh-action** | GitHub Action that opens an SSH session to the VM and runs the deploy script. | Manual, error-prone deployments; ensures every release follows the same audited steps. |
| **GitHub Encrypted Secrets** | `EC2_HOST`, `EC2_USER`, `EC2_SSH_KEY` stored encrypted, injected at runtime. | Credentials in source code or logs — **SR-10**. |
| **`production` Environment + approval gate** | Scopes deploy secrets and allows a required-reviewer gate. | Unauthorised or accidental production deploys. |
| **Dedicated deploy key** | An SSH key used only for deployment, not a personal key. | Blast radius if the key leaks; supports easy rotation. |
| **Production compose file only** | Deploy uses `docker-compose.yml` (no dev override). | The database/cache ports are never exposed in production — **§9.3**. |

---

## Stage ⑤ — Production runtime (AWS EC2)

The controls the pipeline delivers are enforced at runtime by the architecture
(see [DEVELOPMENT.md](DEVELOPMENT.md) and Report 1 §8):

| Layer | Control | Mitigates |
|-------|---------|-----------|
| **Nginx** | TLS 1.2+, rate limiting, security headers (HSTS/CSP/X-Frame-Options) | Eavesdropping, brute-force (**SR-03**), clickjacking/XSS (**SR-09**) |
| **FastAPI** | JWT in HttpOnly cookies, RBAC, Pydantic validation | Session theft (**SR-02**), privilege escalation (**SR-05/06**), injection (**SR-04**) |
| **MySQL** | Internal-only, least-privilege app user (DML only) | Direct DB access, destructive DDL via a compromised app (**§8.3**) |
| **Redis** | Internal-only, password-protected | Unauthorised cache/session access |
| **Two firewalls** | AWS Security Group + UFW | Network exposure if one layer is misconfigured (**§8.2**) |

---

## How this maps to the assignment (D2)

- **CI/CD process & tools** — this document + the two workflow files
  (`dev.yml`, `main.yml`).
- **Early, repeated auto-triggering** — every push/PR to `dev` runs the full
  quality + security suite; the Actions tab is the timestamped evidence.
- **Auto-trigger to the AWS VM** — the deploy job in `main.yml` (run logs; see
  DEPLOYMENT.md).
- **Technical detail** — named tools, config files, and the controls they map to.
