"""Auth & RBAC dependencies (SR-05, SR-06, SR-07).

Routers attach these with Depends(...) to enforce authentication and
authorization server-side (never trust the client). The function bodies are to
be implemented. Example usage in a router:

    from app.dependencies.auth import get_current_user, admin_required, require_role

    @router.post("/api/reviews")
    def create_review(user=Depends(get_current_user)): ...

    @router.delete("/api/reviews/{id}",
                   dependencies=[Depends(admin_required)])
    def remove_review(id: int): ...

    @router.post("/api/restaurants",
                 dependencies=[Depends(require_role("merchant", "administrator"))])
    def create_restaurant(...): ...
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db


def get_current_user(db: Session = Depends(get_db)):
    """Resolve the authenticated user from the request's JWT cookie (SR-02, SR-07).

    Contract:
      * Read the JWT from the HttpOnly cookie.
      * Validate it via app.core.security.decode_access_token (signature + expiry).
      * Load the user from `db`; reject if missing or status != 'active'.
      * Raise HTTP 401 if the token is absent or invalid.
    Returns the authenticated User ORM object.
    """
    raise NotImplementedError("Implement current-user resolution (SR-02, SR-07).")


def require_role(*allowed_roles: str):
    """Dependency factory enforcing RBAC by role (SR-05, SR-06).

    Returns a dependency that resolves the current user and raises HTTP 403 if
    their role is not in `allowed_roles`.
    """

    def checker(user=Depends(get_current_user)):
        raise NotImplementedError(
            f"Implement role check for {allowed_roles} (SR-05, SR-06)."
        )

    return checker


def admin_required(user=Depends(get_current_user)):
    """Allow only administrators — convenience gate for privileged routes (SR-06)."""
    raise NotImplementedError("Implement admin check (SR-06).")
