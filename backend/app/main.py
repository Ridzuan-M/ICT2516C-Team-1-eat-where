"""Eat Where? API — application entry point.

Configures the FastAPI app, CORS middleware, and a health endpoint. Feature
routers are registered below following the pattern in docs/DEVELOPMENT.md.

Adding a feature module:
  1. Add an ORM model in    app/models/     (template: models/user.py)
  2. Add Pydantic schemas in app/schemas/    (template: schemas/user.py)
  3. Add a router in         app/api/        (template: api/reviews.py)
  4. Register the router here with app.include_router(...)
  5. Add tests in            tests/          (template: tests/test_reviews.py)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, auth, reports, restaurants, reviews, users
from app.core.config import settings
from app.core.csrf import CSRFTokenMiddleware

app = FastAPI(title="Eat Where? API", version="0.1.0")

# CSRF protection — validates X-CSRF-Token header on state-changing requests
# before they reach route handlers (§9.2 double-submit cookie pattern).
app.add_middleware(CSRFTokenMiddleware)

# Same-origin CORS policy (SR-09). In production the SPA and API share one
# origin via Nginx, so this is effectively a no-op; it is wired explicitly so
# the policy is enforced in code and ready if origins are ever split.
# allow_credentials=True is required for the JWT HttpOnly cookie (SR-02).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()],
    allow_credentials=True,
    # Least privilege (SR-09): only the methods/headers the SPA actually uses.
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    """Liveness probe used by the Docker healthcheck and Nginx upstream."""
    return {"status": "ok"}


# ---- Feature routers ----
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(restaurants.router)
app.include_router(reviews.router)
app.include_router(admin.router)
app.include_router(reports.router)
