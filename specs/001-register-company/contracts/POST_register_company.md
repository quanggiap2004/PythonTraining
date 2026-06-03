# Contract: POST /companies/register

**Feature**: 001-register-company
**Date**: 2026-06-03

## Overview

Registers a new company tenant and creates an associated corporate admin user account
in a single atomic operation. This endpoint is **public** (no authentication required).

---

## Request

**Method**: `POST`
**Path**: `/companies/register`
**Content-Type**: `application/json`

### Body

```json
{
  "company_name": "Acme Corp",
  "admin_email": "alice@acme.com",
  "admin_password": "s3cur3P@ssword",
  "subscription_tier": "basic"
}
```

### Fields

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| `company_name` | string | Yes | Non-empty, ≤ 255 chars; case-insensitively unique |
| `admin_email` | string (email) | Yes | Valid email format; unique across all users |
| `admin_password` | string | Yes | Minimum 8 characters |
| `subscription_tier` | string (enum) | Yes | One of: `basic`, `premium`, `enterprise` |

---

## Responses

### 201 Created — Registration successful

```json
{
  "company_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "company_name": "Acme Corp",
  "subscription_tier": "basic",
  "admin_user_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "admin_email": "alice@acme.com",
  "created_at": "2026-06-03T09:15:00Z"
}
```

### 409 Conflict — Company name already taken

```json
{
  "detail": "A company with this name already exists."
}
```

### 409 Conflict — Admin email already registered

```json
{
  "detail": "An account with this email address already exists."
}
```

### 422 Unprocessable Entity — Validation failure

```json
{
  "detail": [
    {
      "loc": ["body", "admin_password"],
      "msg": "String should have at least 8 characters",
      "type": "string_too_short"
    }
  ]
}
```

---

## Business Rules Applied

1. Company name uniqueness is checked case-insensitively before any record is created.
2. Admin email uniqueness is checked before any record is created.
3. The admin password is hashed with bcrypt; the plaintext is never stored or logged.
4. Company and admin user records are created in a single atomic transaction.
5. The resulting admin account is immediately active; no email verification step is
   required.
6. Quota limits are derived from `subscription_tier` at runtime:
   - `basic` → 120 min/day per member
   - `premium` → 180 min/day per member
   - `enterprise` → unlimited

---

## Error Handling

| Scenario | HTTP Status | Behaviour |
|----------|-------------|-----------|
| Duplicate company name | 409 | No records created; descriptive message returned |
| Duplicate admin email | 409 | No records created; descriptive message returned |
| Missing/invalid field | 422 | FastAPI/Pydantic validation error; no DB access |
| Unexpected server error | 500 | Transaction rolled back; generic error returned |
