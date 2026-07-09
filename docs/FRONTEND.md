# Frontend Guide — Eat Where?

The reference for building the Eat Where? frontend. Scoped to *Report 1*
(pages §1.2, FRs §2.1, security §3/§9) and the user journeys in
[USER_JOURNEYS.md](USER_JOURNEYS.md).

---

## 1. Tech stack

| Concern | Choice | Notes |
|---------|--------|-------|
| UI library | **React 18** | Function components + hooks |
| Build tool / dev server | **Vite 5** | Fast dev, outputs a static bundle |
| Routing | **react-router-dom 6** | Client-side SPA routing |
| State (shared) | **React Context + hooks** | Auth/user state; no extra state library |
| HTTP | **`fetch`** via one API client | Same-origin `/api`, cookie auth |
| Maps | **Leaflet + OpenStreetMap** | Free, no API key (avoids SR-10 key exposure) |
| Tests | **Vitest + Testing Library** | Runs in CI |
| Lint | **ESLint 9** (flat config) | Ignores `dist/`; bans unsafe patterns |
| Runtime (CI/build) | **Node 24** | Matches `nginx/Dockerfile` build stage |
| Served by | **Nginx** | Serves the static build + proxies `/api` |

Static build (`npm run build` → `dist/`) is baked into the nginx image and
served over TLS. There is **no separate frontend container** (§8.2).

---

## 2. Functional requirements (FE)

What the frontend must let each role do (full journeys in
[USER_JOURNEYS.md](USER_JOURNEYS.md)):

| Area | FR | FE responsibility |
|------|----|-------------------|
| Register | FR-AM01 | Registration form (name, email, password, role) |
| Login | FR-AM05 | Login form; establish session |
| View profile | FR-AM02 | Show own profile + authored reviews |
| Update profile | FR-AM03 | Edit display name, bio, email, password |
| Delete account | FR-AM04 | Request account deletion |
| Write/manage reviews | FR-RV01 | Create / edit / delete *own* review (1–5 + text) |
| Search & filter | FR-RV02 | Search restaurants; filter by cuisine/rating/location |
| Maps | FR-RV03 | Show restaurant location on a map |
| Responsive | NFR-03 | Usable on desktop + mobile |

---

## 3. Security requirements & controls (FE)

The frontend is responsible (fully or in part) for these. **Client-side checks
are UX only — the server is always the real enforcement point.**

| Control | SR | How |
|---------|----|-----|
| No token in JS | SR-02, SR-09 | Session is a JWT in an **HttpOnly cookie**; FE never reads/stores it. `fetch(..., {credentials: "include"})`. Never `localStorage`. |
| XSS-safe rendering | SR-09 | JSX auto-escapes; **ban `dangerouslySetInnerHTML`** (lint rule). |
| Client-side validation | SR-04 | Validate forms before submit (email, password rules, rating 1–5, lengths) — UX only; server re-validates. |
| No secrets in bundle | SR-10 | Config via Vite `import.meta.env`; nothing secret committed. Maps uses keyless OSM. |
| CSRF | §9.2 | Double-submit cookie pattern: frontend reads `csrftoken` cookie and echoes it as `X-CSRF-Token` header on state-changing requests; backend middleware validates the match. |
| Role-based UI | SR-05/06 | Hide/disable actions by role (from `/api/profile`) — **not** a security boundary. |
| Route guards | SR-07 | Redirect unauthenticated users off protected routes. |
| No sensitive data in URL | SR-09 | Identify the user via session, never an id in the URL. |
| CSP-clean code | SR-09 | No inline scripts/eval (Nginx sends a strict CSP). |
| Safe errors | SR-09 | Generic error messages; never render raw server errors. |

---

## 4. Pages

Routes and which exist (full mapping in USER_JOURNEYS.md §4):

| Page | Route | Who | FR | Status |
|------|-------|-----|----|--------|
| Home | `/` | Guest+ | — | ✅ |
| Login / Register | `/login` | Guest | FR-AM01, FR-AM05 | ✅ |
| Reviews (browse/search) | `/reviews` | Guest+ | FR-RV02 | ✅ |
| Restaurant detail | `/restaurants/:id` | Guest+ | FR-RV01, FR-RV03 | ✅ |
| Profile | `/profile` | Reviewer/Merchant | FR-AM02/03/04 | ✅ |
| Admin / Moderation | `/admin` | Administrator | FR-AM04, FR-RV01 | ✅ |
| Not Found | `*` | — | — | ✅ |

> Detail pages (`/restaurants/:id`) aren't in the nav — they're reached by
> clicking a restaurant in the Reviews list (`<Link to={`/restaurants/${id}`}>`).

### Page → FR → Security requirement matrix

> The FRs are **system-level** requirements delivered jointly with the backend —
> this table shows the **UI each page contributes** toward them (the frontend's
> slice), not that the page owns the whole requirement. The backend provides the
> logic/data; the FE provides the interface. Likewise the **server always
> enforces** the security requirements; the FE implements the client-side part.

| Page | FR | Security requirements |
|------|----|-----------------------|
| Home | — (browse) | SR-09 |
| Login / Register | FR-AM01, FR-AM05 | SR-02, SR-03, SR-04, SR-09, SR-10 |
| Reviews (browse/search) | FR-RV02 | SR-04, SR-07, SR-08, SR-09 |
| Restaurant detail | FR-RV01, FR-RV03 | SR-02, SR-04, SR-05, SR-09, SR-10 |
| Profile | FR-AM02, FR-AM03, FR-AM04 | SR-02, SR-04, SR-05, SR-07, SR-09 |
| Admin / Moderation | FR-AM04, FR-RV01 | SR-05, SR-06, SR-07, SR-11 |
| Not Found | — | — |

SR quick reference: SR-02 session · SR-03 rate-limit (auth) · SR-04 input
validation/sanitisation · SR-05 authorization/ownership · SR-06 admin privilege ·
SR-07 unauth access restriction · SR-08 DoS/caching · SR-09 secure frontend
design (XSS, no secrets in DOM/URL) · SR-10 secrets/Maps key · SR-11 audit logging.
(Full control → implementation detail in §3.)

---

## 5. Components (reusable, to build)

| Component | Used by | Purpose |
|-----------|---------|---------|
| `Layout` / `NavBar` | all pages | Header + nav; shows/hides links by auth + role |
| `SearchBar` | Reviews | Search input |
| `FilterControls` | Reviews | Cuisine / rating / location filters |
| `RestaurantCard` | Reviews | One result in the list; links to detail |
| `ReviewCard` | Restaurant detail, Profile | Render a single review (XSS-safe) |
| `ReviewForm` | Restaurant detail | Create/edit a review (rating + text) |
| `RatingStars` | cards + form | Display / input 1–5 rating |
| `MapView` | Restaurant detail | Leaflet map of the location |
| `FormField` | all forms | Labelled input + inline validation error |
| `ProtectedRoute` | router | Guards auth/role routes |
| `ErrorMessage` | all | Generic, safe error display |

(The existing `ExampleCard` is a template — delete once real components exist.)

---

## 6. Architecture / folder structure

```
frontend/src/
├── pages/         one component per route
├── components/    reusable UI (above)
├── api/           client.js — the ONLY place that talks to the backend
├── auth/          AuthContext (current user, login/logout)
├── routes/        ProtectedRoute + router setup
├── lib/           validation + formatting helpers
└── test/          test setup
```

Principle: **pages are thin**, UI lives in components, and **all backend calls
go through `api/client.js`** (one place for auth, CSRF, and error handling).

---

## 7. Talking to the backend

Same-origin: Nginx serves the app **and** proxies `/api/*` to FastAPI, so the
browser calls **relative `/api/...`** — no CORS, no hardcoded URL.

```
Browser ──fetch("/api/reviews")──► Nginx ──/api/*──► FastAPI
```

All requests go through one client (`api/client.js`) that sets
`credentials: "include"` (sends the HttpOnly cookie), attaches the CSRF header
on writes, and centralises error handling.

**No backend yet → mock-first:** the client points at a **mock layer**
(fixtures or MSW) returning fake data while the backend is built. Components call
`api.get("/reviews")` the same way; when the real API lands, the mock is removed
with **zero component changes**. Both teams build to a shared **API contract**
(endpoint list + request/response shapes) agreed up front.

---

## 8. Cross-cutting

- **State:** `AuthContext` holds the current user (from `/api/profile`); local
  component state for forms/filters.
- **Validation:** shared validators in `lib/validation.js` (UX); server is
  authoritative.
- **Env config:** `VITE_*` vars via `import.meta.env` — no secrets.
- **Styling:** plain CSS / simple inline to start; responsive for NFR-03.
- **Testing:** one Vitest file per component/page; runs in CI (dev workflow).
- **Dev:** `cd frontend && npm install && npm run dev` (Vite proxies `/api`).

---

## 9. What we still need (build order)

1. **API contract** — agree endpoints + shapes with the backend team.
2. **Foundation** — `api/client.js`, mock layer, `AuthContext`, `ProtectedRoute`, `lib/validation.js`.
3. **Auth pages** — Login/Register (FR-AM01/05).
4. **Reviews** — list + search/filter, then Restaurant detail (write/edit review, map).
5. **Profile** — view/edit/delete (FR-AM02/03/04).
6. **Admin** — moderation + user management.

See [USER_JOURNEYS.md](USER_JOURNEYS.md) for the journeys these implement, and
[CICD.md](CICD.md) for how the frontend is linted, tested, built, and deployed.
