# Quickstart: Register Company Account

**Feature**: 001-register-company
**Date**: 2026-06-03

## Prerequisites

- Docker Compose running: `docker compose up -d`
- Database migrations applied: `alembic upgrade head`
- API accessible at `http://localhost:8000`

---

## 1. Register a New Company (Basic Tier)

```bash
curl -s -X POST http://localhost:8000/companies/register \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "Acme Corp",
    "admin_email": "alice@acme.com",
    "admin_password": "s3cur3P@ss",
    "subscription_tier": "basic"
  }' | python3 -m json.tool
```

**Expected response (201)**:

```json
{
  "company_id": "<uuid>",
  "company_name": "Acme Corp",
  "subscription_tier": "basic",
  "admin_user_id": "<uuid>",
  "admin_email": "alice@acme.com",
  "created_at": "2026-06-03T09:15:00Z"
}
```

---

## 2. Verify Duplicate Name Is Rejected

```bash
curl -s -X POST http://localhost:8000/companies/register \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "acme corp",
    "admin_email": "bob@other.com",
    "admin_password": "anotherPass1",
    "subscription_tier": "premium"
  }' | python3 -m json.tool
```

**Expected response (409)**:

```json
{
  "detail": "A company with this name already exists."
}
```

---

## 3. Register an Enterprise Company

```bash
curl -s -X POST http://localhost:8000/companies/register \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "BigCo International",
    "admin_email": "ceo@bigco.com",
    "admin_password": "EnterprisePass99",
    "subscription_tier": "enterprise"
  }' | python3 -m json.tool
```

**Expected response (201)** with `"subscription_tier": "enterprise"`.

---

## 4. Run the Test Suite

```bash
# Unit tests (no DB required)
pytest tests/unit/test_auth_service_register.py -v

# Integration tests (requires Docker Compose DB running)
pytest tests/integration/test_register_company.py -v
```

---

## Validation Checklist

- [ ] POST with unique name + valid fields → 201, both company and admin user in DB
- [ ] POST with duplicate company name (exact) → 409, no records created
- [ ] POST with duplicate company name (different case) → 409, no records created
- [ ] POST with duplicate admin email → 409, no records created
- [ ] POST with missing `company_name` → 422 with field error
- [ ] POST with `admin_password` < 8 chars → 422 with field error
- [ ] POST with invalid `subscription_tier` → 422 with field error
- [ ] POST with `subscription_tier: enterprise` → 201, tier recorded correctly
