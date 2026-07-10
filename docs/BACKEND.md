# Backend Guide — Eat Where?

Reference for the Eat Where? backend. Covers architecture, API inventory,
security controls, data layer, and development workflow.

---

## 1. Tech stack

| Concern | Choice | Notes |
|---------|--------|-------|
| Framework | **FastAPI** (Python 3.12) | Async-capable, auto-generated OpenAPI docs at `/docs` |
| ORM | **SQLAlchemy 2.0** | Declarative models, parameterized queries (SR-04) |
| Validation | **Pydantic v2** | All input validated at the API boundary; response models prevent data leaks (SR-09) |
| Auth | **bcrypt + PyJWT** | Passwords hashed with bcrypt (SR-01); sessions via JWT in HttpOnly cookies (SR-02) |
| Database | **MySQL 8.0** | System of record; least-privilege app user (§9.3) |
| Cache / Session | **Redis 7** | Password-protected, internal-only |
| Runtime | **Docker** (python:3.12-slim) | Non-root user, no `.pyc` pollution |
| Tests | **pytest + httpx** | 84 tests; SQLite in-memory for CI speed; configurable for MySQL |

---

## 2. Architecture

```
Internet → Nginx (TLS) → FastAPI → { Redis, MySQL }   (internal bridge only)
```

FastAPI is the sole tier permitted to talk to the data stores. Redis and MySQL
have **no host port bindings** and are reachable only over the private
`eatwhere_default` Docker bridge network.

### Trust zones (outer → inner)

1. **AWS Security Group + UFW** — two independent firewalls
2. **Nginx** — TLS termination, rate limiting, CSP headers
3. **FastAPI** — CSRF middleware, CORS, auth/RBAC enforcement
4. **Data stores** — Redis + MySQL, never exposed externally

---

## 3. API Endpoint Inventory

### Auth (`api/auth.py`) — prefix `/api/auth`

| Method | Path | Auth | FR | Description |
|--------|------|------|----|-------------|
| `POST` | `/api/auth/register` | None | FR-AM01 | Create account, return user + set JWT cookie |
| `POST` | `/api/auth/login` | None | FR-AM05 | Authenticate, set JWT cookie |
| `POST` | `/api/auth/logout` | Session | — | Clear JWT cookie (204) |

### Profile (`api/users.py`)

| Method | Path | Auth | FR | Description |
|--------|------|------|----|-------------|
| `GET` | `/api/profile` | Session | FR-AM02 | Return own profile |
| `PUT` | `/api/profile` | Session | FR-AM03 | Update name, email, bio, password |
| `DELETE` | `/api/profile` | Session | FR-AM04 | Soft-delete account (status=deactivated) |

### Restaurants (`api/restaurants.py`) — prefix `/api/restaurants`

| Method | Path | Auth | FR | Description |
|--------|------|------|----|-------------|
| `GET` | `/api/restaurants` | None | FR-RV02 | List/search (`?q=`, `?cuisine_type=`, `?location=`) |
| `GET` | `/api/restaurants/{id}` | None | FR-RV02 | Get single restaurant with computed `avg_rating` |
| `POST` | `/api/restaurants` | Merchant/Admin | — | Create restaurant |
| `PUT` | `/api/restaurants/{id}` | Owner/Admin | — | Update restaurant (ownership enforced) |

### Reviews (`api/reviews.py`) — prefix `/api/reviews`

| Method | Path | Auth | FR | Description |
|--------|------|------|----|-------------|
| `GET` | `/api/reviews` | None | FR-RV02 | List published reviews (`?restaurant_id=`, `?user_id=`) |
| `POST` | `/api/reviews` | Session | FR-RV01 | Submit review (rating 1–5 + text) |
| `PUT` | `/api/reviews/{id}` | Author | FR-RV01 | Edit own review |
| `DELETE` | `/api/reviews/{id}` | Author/Admin | FR-RV01 | Delete own review; admin can delete any |

### Admin (`api/admin.py`) — prefix `/api/admin` (all require admin role)

| Method | Path | Auth | FR | Description |
|--------|------|------|----|-------------|
| `GET` | `/api/admin/users` | Admin | FR-AM04 | List all users |
| `PUT` | `/api/admin/users/{id}` | Admin | FR-AM04 | Patch user role/status (SR-06) |
| `GET` | `/api/admin/reviews` | Admin | FR-RV01 | List all reviews incl. hidden/flagged |
| `GET` | `/api/admin/audit-log` | Admin | SR-11 | List audit log entries (`?limit=`, default 10; omit for all) |

### Reports (`api/reports.py`) — prefix `/api/reports`

| Method | Path | Auth | FR | Description |
|--------|------|------|----|-------------|
| `POST` | `/api/reports` | Session | — | Report a review or restaurant |
| `GET` | `/api/reports` | Admin | — | List all reports (moderation queue) |
| `PUT` | `/api/reports/{id}` | Admin | SR-11 | Resolve a report (`status`: reviewed/dismissed) |

---

## 4. Security Controls

| Control | SR | Implementation |
|---------|----|---------------|
| Password hashing | SR-01 | `bcrypt` with automatic salt (`core/security.py`) |
| Session management | SR-02 | JWT in `HttpOnly; Secure; SameSite=Strict` cookie; 30-min expiry |
| Rate limiting | SR-03 | Nginx: 5 req/min on `/api/auth/`, 30 req/s general |
| Input validation | SR-04 | Pydantic schemas on every endpoint; SQLAlchemy ORM for all queries |
| RBAC | SR-05 | `require_role()`, ownership checks in routers |
| Admin privilege | SR-06 | `admin_required()` dependency on `/api/admin/*` |
| Guest access | SR-07 | Read endpoints are public; write endpoints require `get_current_user` |
| DoS protection | SR-08 | Nginx rate limits + `client_max_body_size 1m`; Redis caching wired |
| Secure frontend design | SR-09 | `UserOut` excludes `password`; CSP headers in Nginx; CORS same-origin; generic error messages |
| Secrets management | SR-10 | `.env` file (gitignored); `pydantic-settings`; pre-commit Gitleaks |
| Audit logging | SR-11 | `audit_log` table; `log_action()` called on register, login, logout, CRUD, admin actions |
| CSRF | §9.2 | `CSRFTokenMiddleware` — double-submit cookie pattern; validates `X-CSRF-Token` on POST/PUT/DELETE |

---

## 5. Data Layer

### Schema

Defined in `db/init.sql`. Runs once on first container start. Tables:

| Table | Purpose |
|-------|---------|
| `users` | Authentication, profiles, RBAC roles |
| `restaurants` | Eatery listings with optional lat/lng |
| `reviews` | User-submitted ratings (1–5) and text |
| `reports` | Content moderation queue |
| `audit_log` | Immutable record of privileged actions |

### ORM Models

Located in `backend/app/models/`. Each mirrors a table exactly. Key design decisions:

- **`Restaurant.avg_rating`** — `hybrid_property` computing `AVG(reviews.rating)` for published reviews. Returns `None` if no reviews exist.
- **`latitude`/`longitude`** — `DECIMAL(10,7)` columns added to `restaurants` for the Leaflet map (FR-RV03). Nullable — no impact if unused.
- **`audit_log.timestamp`** — uses `timestamp` column name (not `created_at`) to match the schema exactly.

### Least-privilege DB user

The `eatwhere_app` MySQL user has `SELECT, INSERT, UPDATE, DELETE` only — no DDL (`CREATE/DROP/ALTER`) or admin operations. Revoked via `REVOKE ALL … GRANT …` at end of `init.sql`.

---

## 6. Test Infrastructure

### Fixtures (`conftest.py`)

| Fixture | Scope | Purpose |
|---------|-------|---------|
| `_setup_db` | Autouse (per-test) | Creates all tables before test, drops after — fresh DB every test |
| `client` | Per-test | `TestClient` pre-configured with CSRF cookie + header, DB dependency override |
| `db` | Per-test | Raw SQLAlchemy session for seeding data |
| `auth_cookies(user)` | Helper | Returns `{eatwhere_session: <JWT>, csrftoken: "test-csrf-token"}` |

### Test database

- **Default:** SQLite `:memory:` with `StaticPool` (all connections share one in-memory DB)
- **MySQL override:** Set `TEST_DATABASE_URL=mysql+pymysql://user:pass@localhost:3306/eatwhere_test`

### Running tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q                          # 84 passed, 1 skipped
pytest -v --tb=short               # verbose with short tracebacks
pytest tests/test_reviews.py -v    # single module
```

---

## 7. Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| JWT in HttpOnly cookie (not localStorage) | XSS cannot exfiltrate the token via JavaScript (§9.3) |
| Soft-delete accounts (`status=deactivated`) | Preserves reviews and audit trail; GDPR-compatible hard-delete can be added later |
| `avg_rating` as hybrid_property (not denormalized column) | Single source of truth; no drift between stored rating and actual review average |
| SameSite=Strict + CSRF middleware (not just one) | Defence in depth — cookie attribute + header validation |
| Two independent firewalls (SG + UFW) | A misconfiguration in one does not expose the host (§9.3) |
| `_role_str()` helper for enum/string portability | MySQL returns Python enums; SQLite stores strings. Helper normalizes both |
| Audit log flushes immediately | `db.flush()` after `log_action()` ensures the record lands even if the caller later rolls back |

---

## 8. Adding a Feature Module

Follow the pattern in existing modules. For a new entity (e.g., "photos"):

1. **Schema** — add table to `db/init.sql`, then `docker compose down -v && docker compose up -d`
2. **Model** — create `app/models/photo.py` (follow `review.py`), register in `__init__.py`
3. **Schemas** — create `app/schemas/photo.py` with `PhotoCreate`, `PhotoOut` (follow `review.py`)
4. **Router** — create `app/api/photos.py` (follow `reviews.py`); protect writes with `Depends(get_current_user)`
5. **Register** — `app.include_router(photos.router)` in `main.py`
6. **Tests** — create `tests/test_photos.py` (follow `test_reviews.py`); use `client`, `db`, `auth_cookies` fixtures

Every module must:
- Validate all input with Pydantic (SR-04)
- Use the ORM — never raw SQL strings (SR-04)
- Enforce ownership/RBAC on write routes (SR-05, SR-06)
- Never log or return secrets, password hashes, or tokens (SR-09)
- Record privileged actions via `log_action()` (SR-11)
