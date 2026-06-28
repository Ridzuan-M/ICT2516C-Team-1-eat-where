# Development Guide

This repository provides the application's infrastructure, configuration, and
worked modules for each layer. For detailed reference on each tier, see:

- [BACKEND.md](BACKEND.md) — API inventory, security controls, data layer, tests
- [FRONTEND.md](FRONTEND.md) — pages, routing, security requirements, mock API
- [CICD.md](CICD.md) — pipeline stages, branch strategy, security scans
- [DEPLOYMENT.md](DEPLOYMENT.md) — AWS VM setup, secrets, CD workflow

## Run the stack locally

```bash
cp .env.example .env          # fill in real values (never commit .env)
docker compose up -d --build  # dev mode (hot-reload + db exposed on 3306)
docker compose ps             # all services should be healthy
```

- App: <https://localhost> (self-signed cert in dev — accept the warning)
- API health: <https://localhost/api/health>

Production config (no exposed DB port) is the base file only:
```bash
docker compose -f docker-compose.yml up -d --build
```

## Run tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

## HTTPS / TLS certificates

Nginx terminates TLS on port 443. How the certificate is obtained depends on
environment:

- **Local dev:** on first start, the Nginx entrypoint generates a **self-signed**
  certificate into the `nginx_certs` volume. Browsers show a "not trusted"
  warning — click through; traffic is still encrypted (TLS 1.2/1.3).
- **On the AWS VM (trusted cert, no domain needed):** run the helper once to get
  a real Let's Encrypt certificate via a free `sslip.io` hostname derived from
  the instance's public IP:

  ```bash
  ./scripts/issue-cert.sh you@example.com
  ```

  It briefly stops Nginx (to free port 80 for the ACME challenge), obtains the
  cert, installs it into the `nginx_certs` volume as `server.crt`/`server.key`,
  and restarts Nginx — which then serves the trusted cert automatically. The
  site becomes reachable at `https://<ip-with-dashes>.sslip.io`.

  Requires ports **80 and 443** open in the AWS Security Group **and** UFW.
  Certs last 90 days; re-run the script (or cron it monthly) to renew.

## Changing the database schema

The schema lives in `db/init.sql` and is applied **once**, when the database
container is first created. To apply a change you edit `init.sql` and then
recreate the database.

> ⚠️ This **wipes all data** in the local database. That is fine during
> development — treat the local DB as disposable. Never run this against a
> database whose data you want to keep.

```bash
# 1. Edit db/init.sql (and the matching ORM model in backend/app/models/)
# 2. Recreate the DB so init.sql re-runs:
docker compose down -v        # removes the db volume
docker compose up -d --build  # fresh DB, schema re-applied
```

Keep `db/init.sql` and the ORM models in `backend/app/models/` in sync — they
describe the same tables and must remain consistent.

> A migration tool (e.g. Alembic) can be introduced to evolve the schema without
> dropping data. `init.sql` is currently the single source of truth for the schema.

## Project layout

| Path | What goes here | Owner pattern |
|------|----------------|---------------|
| `backend/app/core/` | Config, DB plumbing, security, CSRF, audit helpers |
| `backend/app/models/` | One SQLAlchemy model per table (§9.4) — `user.py`, `restaurant.py`, `review.py`, `report.py`, `audit_log.py` |
| `backend/app/schemas/` | Pydantic request/response schemas per module |
| `backend/app/api/` | One router per feature — `auth.py`, `users.py`, `restaurants.py`, `reviews.py`, `admin.py`, `reports.py` |
| `backend/app/dependencies/` | Auth/RBAC dependencies — `get_current_user`, `require_role`, `admin_required` |
| `backend/tests/` | One test module per feature — `test_auth.py`, `test_users.py`, `test_restaurants.py`, `test_reviews.py` |
| `db/init.sql` | The shared database schema (§9.4) |
| `nginx/` | Reverse proxy, TLS, rate limiting, headers |
| `frontend/` | React SPA |

## How to add a feature module (the pattern)

Pick an existing module closest to what you need and follow its structure. For example, to add a new entity:


1. **Model** — follow the pattern in `app/models/review.py`; map the new table
   from `db/init.sql`. Register it in `app/models/__init__.py`.
2. **Schemas** — follow `app/schemas/review.py` (Create/Update/Out). Validate
   all input here (SR-04).
3. **Router** — follow `app/api/reviews.py`. Inject the DB with
   `Depends(get_db)`. Protect write routes with the auth/RBAC dependencies
   in `app/dependencies/`.
4. **Register** — add `app.include_router(module.router)` in `app/main.py`.
5. **Tests** — follow `tests/test_reviews.py`. Use the `client`, `db`, and
   `auth_cookies` fixtures from `conftest.py`.

## Security expectations for every module

These map to the controls in Report 1 — reviewers (and the D3 QA team) will check them:

- Validate all input with Pydantic; never build SQL from strings — use the ORM (SR-04).
- Enforce ownership/RBAC on protected routes (SR-05, SR-06, SR-07).
- Never log or return secrets, password hashes, or tokens (SR-09).
- Keep secrets in `.env` only — never commit them (SR-10).
- Record privileged actions in `audit_log` (SR-11).

## Branching & PRs

The project uses a two-branch model: `dev` is the integration branch and `main`
is the release/production branch.

1. Branch from `dev`: `feature/<area>-<short-desc>` (e.g. `feature/reviews-crud`).
2. Open a PR **into `dev`**. CODEOWNERS auto-requests the right reviewer. The
   heavy gate (`dev.yml` — lint, format, bandit, tests, full security suite)
   must pass before merge.
3. To release, open a PR **`dev` → `main`**. The lean gate (`main.yml`) runs;
   on merge, the deploy job ships to the AWS VM automatically.

**Review policy:** a PR is reviewed and approved by someone *other than its
author* before merging. Do not self-merge unreviewed changes. This is the second
person who can catch a malicious or accidental change before it can deploy.

See [CICD.md](CICD.md) for what runs on each branch and why.

## Commit signing (required)

Every member signs their commits with SSH so authorship is cryptographically
verifiable (commits show a **"Verified"** badge on GitHub). One-time setup per
machine:

```bash
# 1. Tell git to sign commits using your SSH key
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub   # your PUBLIC key
git config --global commit.gpgsign true
```

2. Register that **same public key** on your GitHub account as a **Signing Key**
   (this is separate from an authentication key, even if it's the same key):
   GitHub → **Settings → SSH and GPG keys → New SSH key → Key type: Signing Key**
   → paste the contents of `~/.ssh/id_ed25519.pub`.

3. Your next commit should show **"Verified"** on GitHub. Check locally with:
   ```bash
   git log --show-signature -1
   ```

If you don't have an SSH key yet:
`ssh-keygen -t ed25519 -C "you@example.com"`.
