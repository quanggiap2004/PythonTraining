# Data Model: Register Company Account

**Feature**: 001-register-company
**Date**: 2026-06-03

## Entities

### Company

Represents a registered business tenant on the platform.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK, non-null | Auto-generated |
| `name` | VARCHAR(255) | Non-null | Display name; original casing preserved |
| `name_lower` | — | — | Not stored; enforced via functional index `lower(name)` |
| `subscription_tier` | ENUM | Non-null | `basic \| premium \| enterprise` |
| `created_at` | TIMESTAMPTZ | Non-null, default now() | UTC timestamp |

**Unique constraint**: Functional index on `lower(name)` — enforces case-insensitive
uniqueness at the database level.

**Derived runtime value** (not stored):

```
QUOTA_MINUTES = {
    basic:      120,   # 2 h/day
    premium:    180,   # 3 h/day
    enterprise: None   # unlimited
}
```

---

### User (Corporate Admin — created during registration)

Represents the admin user account linked to the newly registered company.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK, non-null | Auto-generated |
| `company_id` | UUID | FK → companies.id, non-null | Set to the newly created company |
| `email` | VARCHAR(320) | Unique, non-null | Admin login identifier |
| `password_hash` | VARCHAR(255) | Non-null | bcrypt hash; plain text never stored |
| `role` | ENUM | Non-null, default `corporate_admin` | `corporate_admin \| member \| platform_admin` |
| `is_temp_password` | BOOLEAN | Non-null, default `false` | `false` for self-registered admins |
| `created_at` | TIMESTAMPTZ | Non-null, default now() | UTC timestamp |

**Unique constraint**: `email` column.

---

## Relationships

```
companies (1) ──────< users (many)
    id  ←──────── company_id
```

A Company has one or more Users. During registration, exactly one User (corporate
admin) is created and associated with the new Company.

---

## State Transitions

No state machine applies to Company or User at registration time. Both entities are
created in an immediately active state.

---

## Validation Rules (enforced at service layer)

| Rule | Where enforced |
|------|---------------|
| Company name: non-empty, ≤ 255 characters | Pydantic schema + service |
| Company name: case-insensitively unique | Service pre-check + DB functional unique index |
| Subscription tier: one of `basic`, `premium`, `enterprise` | Pydantic enum validation |
| Admin email: valid RFC 5322 format | Pydantic `EmailStr` |
| Admin email: unique across all users | Service pre-check + DB unique constraint |
| Admin password: minimum 8 characters | Pydantic `min_length=8` |
| Creation: atomic (company + user together) | Single SQLAlchemy session commit |

---

## Migration

**File**: `alembic/versions/001_create_companies_and_users.py`

Creates:
- `companies` table with `subscription_tier` ENUM type and functional unique index
  on `lower(name)`
- `users` table with `role` ENUM type and FK to `companies`
