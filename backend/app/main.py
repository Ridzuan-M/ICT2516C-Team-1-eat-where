"""Eat Where? API — application entry point.

Configures the FastAPI app and a health endpoint. Each feature module registers
its router below, following the `example` router pattern.

  Adding a feature module (see docs/DEVELOPMENT.md for the full walkthrough):
    1. Add an ORM model in    app/models/     (template: models/example.py)
    2. Add Pydantic schemas in app/schemas/    (template: schemas/example.py)
    3. Add a router in        app/api/         (template: api/example.py)
    4. Register the router here with app.include_router(...)
    5. Add tests in           tests/           (template: tests/test_example.py)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import example
from app.core.config import settings

app = FastAPI(title="Eat Where? API", version="0.1.0")

# Same-origin CORS policy (SR-09). In production the SPA and API share one
# origin via Nginx, so this is effectively a no-op; it is wired explicitly so
# the policy is enforced in code and ready if origins are ever split.
# allow_credentials=True is required for the JWT HttpOnly cookie (SR-02).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["system"])
def health() -> dict[str, str]:
    """Liveness probe used by the Docker healthcheck and Nginx upstream."""
    return {"status": "ok"}


# ---- Feature routers ----
# `example` is a template router; remove it once real modules are registered.
app.include_router(example.router)

# Register additional routers here, e.g.
# from app.api import auth, reviews, profile, restaurants, admin
# app.include_router(auth.router)
# app.include_router(reviews.router)
# ...
