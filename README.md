# Eat Where?

A web-based, community-driven food review platform where users discover, write, and
read reviews of restaurants and eateries.

> ICT2516C Secure Software Development — Group 1. Built and deployed under the secure
> design documented in *Report 1: Secure Software Requirement Analysis and Design*.

## Tech Stack

| Tier | Technology |
|------|-----------|
| Edge / reverse proxy | Nginx (TLS, rate limiting, security headers) |
| Application | FastAPI (Python) |
| Session & cache | Redis |
| Persistence | MySQL 8 |
| Frontend | React (SPA) |
| Runtime | Docker Compose on AWS EC2 |

## Architecture (summary)

The client reaches **Nginx only**. Nginx terminates TLS and proxies inward to FastAPI,
which is the sole tier permitted to talk to Redis and MySQL. The data stores have **no
host port bindings** and are reachable only over the private `eatwhere_default` bridge
network. See [docs/](docs/) for the full architecture and diagrams.

```
Internet → Nginx (80/443) → FastAPI → { Redis, MySQL }   (internal bridge only)
```

## Repository Layout

| Path | Purpose |
|------|---------|
| `backend/` | FastAPI application (api, core, models, schemas, dependencies) |
| `frontend/` | React single-page application |
| `nginx/` | Reverse proxy config (TLS, rate limiting, headers) |
| `db/` | MySQL schema and init scripts |
| `docs/` | Architecture docs, class diagrams, deliverable write-ups |
| `.github/workflows/` | CI, security scanning, and deployment pipelines |

## Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) + Docker Compose v2
- [Git](https://git-scm.com/)
- Python 3.12 (only needed for installing the pre-commit hooks locally)

### 1. Clone the repository

```bash
git clone https://github.com/Ridzuan-M/ICT2516C-Team-1-eat-where.git eat-where
cd eat-where
```

### 2. Configure environment

```bash
cp .env.example .env        # then edit .env and fill in real values
```

`.env` is gitignored and must **never** be committed — it holds secrets (DB
password, JWT key, Redis password). See [SECURITY.md](SECURITY.md).

### 3. Install the pre-commit hooks (one-time, per machine)

These run automatically on every `git commit` to catch secrets, large files,
and lint issues before they reach GitHub (see `.pre-commit-config.yaml`).

```bash
pip install pre-commit      # or: pipx install pre-commit
pre-commit install          # registers the git hook in this clone

# optional: run all hooks against the whole repo once
pre-commit run --all-files
```

> The hook is per-clone, so each teammate runs `pre-commit install` after
> cloning. If a commit is blocked, fix the reported issue and commit again.

### 4. Run the stack

```bash
docker compose up -d --build   # dev mode (hot-reload, DB exposed on 3306)
docker compose ps              # all services should be healthy
```

- App: <https://localhost> (self-signed cert in dev — accept the browser warning)
- API health: <https://localhost/api/health>

Production config (no exposed DB port) uses the base file only:

```bash
docker compose -f docker-compose.yml up -d --build
```

For the full workflow — running tests, adding a feature module, changing the
schema, and issuing a real TLS cert — see [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## Security

Secrets are kept out of source control entirely — see [SECURITY.md](SECURITY.md) and
`.env.example`. Security controls (SR-01 to SR-11) are documented in Report 1 and
enforced across the Nginx, FastAPI, and data layers.
