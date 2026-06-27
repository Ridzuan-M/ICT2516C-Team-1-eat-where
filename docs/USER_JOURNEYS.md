# User Journey Mapping — Eat Where?

Maps who uses the platform, what they're trying to achieve, and the path they
take through it. Scoped strictly to the requirements in *Report 1*:
- **Pages** (§1.2): Homepage, Login/Register, Reviews, Profile
- **Functional requirements** (§2.1): FR-AM01–05 (account), FR-RV01–03 (reviews/search/maps)
- **Actors** (§1.3, §1.4): Guest, Reviewer, Merchant, Administrator

## Frameworks used

1. **Actors & Goals** — who the users are and what outcome each wants.
2. **Personas** — a short, human snapshot of each actor.
3. **Journey Maps** — stage-by-stage path (goal → actions → page → FR → success).
4. **User Flows** — diagrams of the click-path (see `diagrams/`).

---

## 1. Actors & Goals

| Actor | Authenticated? | Primary goal | Key capabilities (FRs) |
|-------|----------------|--------------|------------------------|
| **Guest** | No | Find a place to eat using community reviews | Browse, search/filter, read reviews, view maps (FR-RV02, FR-RV03) |
| **Reviewer** | Yes | Share dining experiences & manage own content | Register/login, write/edit/delete own reviews, manage profile (FR-AM01–05, FR-RV01) |
| **Merchant** | Yes (verified) | Manage their restaurant's presence | Claim/manage restaurant, respond to reviews, manage profile (FR-AM02/03; restaurant mgmt) |
| **Administrator** | Yes (privileged) | Keep the platform safe, accurate, and trusted | Moderate reviews, manage users/roles, handle reports (FR-AM04, FR-RV01) |

---

## 2. Personas (snapshots)

- **Guest — "Browsing Bryan"**: hungry, wants a trustworthy recommendation fast, no account, won't sign up unless he has a reason to contribute.
- **Reviewer — "Reviewer Rachel"**: eats out often, enjoys sharing opinions, wants her reviews and profile easy to manage.
- **Merchant — "Merchant Ming"**: owns an eatery, wants accurate listing info and to respond to customer feedback.
- **Administrator — "Admin Aisha"**: platform caretaker, wants to remove abuse quickly and keep records of who did what.

---

## 3. Journey Maps

### 3.1 Guest — "find a place to eat"
| Stage | Goal | Actions | Page | FR | Success |
|-------|------|---------|------|----|---------|
| Arrive | Get oriented | Land on site, see featured + top-rated | Homepage | — | Sees relevant eateries |
| Search | Narrow choices | Search + filter (cuisine, rating, location) | Reviews/Search | FR-RV02 | Relevant results shown |
| Evaluate | Judge quality | Read reviews & ratings | Reviews | FR-RV02 | Enough info to decide |
| Locate | Find it physically | View restaurant on map | Reviews | FR-RV03 | Sees location |
| Convert (optional) | Contribute | Prompted to register when trying to write | Login/Register | FR-AM01 | Becomes a Reviewer |

### 3.2 Reviewer — "share & manage my reviews"
| Stage | Goal | Actions | Page | FR | Success |
|-------|------|---------|------|----|---------|
| Join | Get an account | Register (name, email, password, role) | Login/Register | FR-AM01 | Account created |
| Enter | Access account | Log in (email + password) | Login/Register | FR-AM05 | Authenticated session |
| Find | Pick a restaurant | Browse/search/filter | Reviews | FR-RV02/03 | Found the place |
| Contribute | Share experience | Write review (1–5 + text, tag location) | Reviews | FR-RV01 | Review published |
| Maintain | Fix/remove content | Edit or delete own review | Reviews | FR-RV01 | Own review updated/removed |
| Manage self | Keep profile current | View + update profile (name/bio/email/password) | Profile | FR-AM02/03 | Profile updated |
| Leave | Control data | Request account deletion | Profile | FR-AM04 | Account deactivated/removed |

### 3.3 Merchant — "manage my restaurant's presence"
| Stage | Goal | Actions | Page | FR | Success |
|-------|------|---------|------|----|---------|
| Enter | Access account | Register/login as merchant | Login/Register | FR-AM01/05 | Authenticated |
| Claim | Own the listing | Claim/manage restaurant (name, cuisine, location, description) | Profile/Restaurant | Restaurant mgmt | Listing controlled |
| Engage | Address feedback | Respond to reviews on their restaurant | Reviews | (merchant role) | Replies posted |
| Maintain | Keep info accurate | Update business info | Profile/Restaurant | — | Info current |

> Note: Merchant capabilities are described by the actor definition (§1.3/§1.4)
> but have thinner explicit FRs than Reviewer flows — flag for the team to
> confirm exact scope before building this journey.

### 3.4 Administrator — "keep the platform safe & accurate"
| Stage | Goal | Actions | Page | FR | Success |
|-------|------|---------|------|----|---------|
| Enter | Access admin | Log in (admin) | Login/Register | FR-AM05 | Privileged session |
| Triage | Find problems | Review flagged content / reports queue | Admin/Moderation | FR-RV01 | Sees what needs action |
| Moderate | Remove abuse | Hide/remove reviews violating policy | Admin/Moderation | FR-RV01 | Bad content gone |
| Govern users | Enforce rules | Deactivate/remove accounts, manage roles | Admin/Moderation | FR-AM04 | Accounts actioned |
| Account | Stay accountable | Actions recorded in audit log | (system) | SR-11 | Audit trail exists |

---

## 4. User Flows (diagrams)

- **Core flow (Guest → Reviewer):** [`diagrams/user-flow-core.puml`](diagrams/user-flow-core.puml) → `user-flow-core.svg`
- **Admin moderation flow:** [`diagrams/user-flow-admin.puml`](diagrams/user-flow-admin.puml) → `user-flow-admin.svg`

Render with the PlantUML CLI (same as the other diagrams):
```bash
# from docs/diagrams/
docker run --rm -v "$PWD":/data plantuml/plantuml -tsvg user-flow-core.puml
```

---

## 5. Scope boundaries (what we deliberately exclude)

Kept out to stay within Report 1's defined requirements:
- **No third-party OAuth / social login** — per constraint §1.6 (base auth first).
- **No payments / ordering / reservations** — not in §1.2 or §2.1.
- **No messaging/DMs between users** — not specified.
- **Merchant flows are partial** — pending the team confirming exact merchant FRs.

Anything beyond the four pages and FR-AM01–05 / FR-RV01–03 is out of scope for now.
