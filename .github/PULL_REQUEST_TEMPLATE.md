## Summary

<!-- What does this PR do? Link the FR/SR/NFR IDs it implements, e.g. SR-03, FR-AM01 -->

Implements:

## Type of change

- [ ] Infrastructure / Docker
- [ ] Backend (FastAPI)
- [ ] Frontend (React)
- [ ] Database / schema
- [ ] CI/CD or security pipeline
- [ ] Docs / diagrams

## Security checklist

- [ ] No secrets, keys, or credentials committed (`.env` stays untracked)
- [ ] User input validated (Pydantic) and queries parameterized (SQLAlchemy) — SR-04
- [ ] Authorization / ownership checks on protected routes — SR-05, SR-06, SR-07
- [ ] No sensitive data exposed in logs, errors, URLs, or the DOM — SR-09
- [ ] Dependencies pinned; `pip-audit` / `npm audit` pass — SR-10, §9.2

## Testing

<!-- How was this verified? Tests added? `docker compose up` confirmed healthy? -->

## CI

- [ ] CI pipeline passes
- [ ] Security scan pipeline passes
