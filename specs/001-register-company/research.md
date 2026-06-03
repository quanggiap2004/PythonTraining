# Research: Register Company Account

**Feature**: 001-register-company
**Date**: 2026-06-03

## Decision 1: Case-Insensitive Company Name Uniqueness

**Decision**: Enforce uniqueness via a functional unique index on `lower(name)` in
PostgreSQL, and mirror the same lowercasing in the repository `get_by_name` query
using `func.lower()`.

**Rationale**: A functional index is enforced at the DB level and prevents race
conditions that service-layer checks alone cannot catch (two concurrent registrations
for the same name). No extra PostgreSQL extension (e.g., `citext`) is required.
The service layer pre-checks using the same lowercased query to return a user-friendly
error before hitting the DB constraint.

**Alternatives considered**:
- `citext` extension — works but adds an extension dependency; functional index is
  simpler and dependency-free.
- Lowercasing the stored value — changes the display name; rejected because company
  names should preserve original casing for display.

---

## Decision 2: Atomic Company + Admin User Creation

**Decision**: Create both records within a single SQLAlchemy session and commit once
at the end of `register_company()`. If any step raises an exception, the session is
rolled back before the exception propagates.

**Rationale**: SQLAlchemy's unit-of-work pattern guarantees that all `session.add()`
calls are flushed and committed atomically. A single `db.commit()` at the service
boundary is the standard pattern for FastAPI + SQLAlchemy; the router's
`get_db` dependency handles rollback on exception via `finally: db.close()`.

**Alternatives considered**:
- Two separate commits — rejected; leaves the DB in a partial state if the second
  commit fails.
- Database-level stored procedure — overkill for this use case; Python service layer
  achieves the same atomicity.

---

## Decision 3: Password Hashing

**Decision**: Use `passlib[bcrypt]` with the `CryptContext(schemes=["bcrypt"])` API.
`hash_password(plain: str) -> str` lives in `app/core/security.py`.

**Rationale**: bcrypt is the standard recommendation for FastAPI password storage.
passlib abstracts the salt generation and work-factor configuration. The security
module is the single place for all crypto operations, keeping it out of service and
repository layers.

**Alternatives considered**:
- `argon2-cffi` (Argon2) — stronger but heavier dependency; bcrypt is sufficient and
  is the default in the FastAPI ecosystem for this class of application.
- Plain `hashlib` — not a password KDF; rejected outright.

---

## Decision 4: Enterprise Tier Quota Representation

**Decision**: `subscription_tier` is stored as a Python `Enum` (`basic | premium |
enterprise`) in the `companies` table. Quota limits are NOT stored in the database;
they are derived at runtime in the service layer via a mapping:

```
QUOTA_MINUTES = {
    SubscriptionTier.basic: 120,      # 2 h/day
    SubscriptionTier.premium: 180,    # 3 h/day
    SubscriptionTier.enterprise: None # None = unlimited
}
```

`None` signals "no limit" to the quota-check logic in `reservation_service.py`.

**Rationale**: Storing the quota as a derived constant keeps the data model simple.
Adding a new tier never requires a DB migration for the quota value — only a code
change in the mapping and a new enum value. `None` is unambiguous Python for
"no constraint" and avoids magic sentinel integers.

**Alternatives considered**:
- Store `daily_quota_minutes` column on `companies` — couples data storage to a
  business rule that belongs in the service layer; rejected.
- Sentinel value `99999` — ambiguous and fragile; rejected.

---

## Decision 5: Registration Endpoint Authorization

**Decision**: `POST /companies/register` is a public, unauthenticated endpoint.
No JWT is required or checked. The endpoint is the entry point for new tenants.

**Rationale**: By definition, a registering company has no existing credentials.
Requiring auth would make registration impossible. The constitution's security
principle applies to authenticated operations on existing resources; this endpoint
pre-dates any credentials.

**Alternatives considered**:
- Platform-admin-gated registration — would require a platform admin to manually
  create companies; rejected per spec (admin freely self-registers).
- Invite-code system — out of scope for this feature.
