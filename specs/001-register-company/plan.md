# Implementation Plan: Register Company Account

**Branch**: `001-register-company` | **Date**: 2026-06-03 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-register-company/spec.md`

## Summary

Enable a prospective corporate admin to register a new company tenant on the platform
by submitting company name, admin email, password, and subscription tier
(Basic / Premium / Enterprise). The system enforces case-insensitive company name
uniqueness, atomically creates both the company record and the admin user account,
hashes the password before storage, and immediately activates the account with no
manual approval step.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: FastAPI (routing, validation), SQLAlchemy (ORM), Alembic
(migrations), Pydantic v2 (request/response schemas), passlib[bcrypt] (password
hashing)

**Storage**: PostgreSQL — `companies` and `users` tables

**Testing**: pytest with real PostgreSQL instance via Docker Compose

**Target Platform**: Linux server (WSL2 development, Docker Compose)

**Project Type**: web-service

**Performance Goals**: Registration is low-frequency; sub-500 ms response is
acceptable. No concurrency SLA for this endpoint.

**Constraints**:
- Company + admin user creation MUST be atomic (both created or neither persisted)
- Company name uniqueness MUST be enforced case-insensitively at service AND DB level
- Admin password MUST be hashed with bcrypt before any persistence

**Scale/Scope**: One registration per company tenant; tens to low-hundreds of
companies at launch.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Status |
|-----------|------|--------|
| I. Layered Architecture | Router handles HTTP only; service owns all registration logic; repos handle DB | ✅ Pass |
| II. Repository Pattern | `CompanyRepo` and `UserRepo` used; no raw SQLAlchemy outside `app/repositories/` | ✅ Pass |
| III. Business Logic Isolation | Uniqueness check, atomicity, tier validation, password hashing all in `auth_service.py` | ✅ Pass |
| IV. Test Discipline | Unit tests for service (mocked repos); integration test with real PostgreSQL | ✅ Pass |
| V. Security & Multi-Tenancy | Password hashed before storage; endpoint is intentionally unauthenticated (new tenant entry point) | ✅ Pass |

All gates pass. No violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-register-company/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── POST_register_company.md   # Phase 1 output
└── tasks.md             # /speckit-tasks output (not created here)
```

### Source Code (repository root)

```text
app/
├── api/
│   ├── deps.py                        # get_db session dependency
│   └── routers/
│       └── companies.py               # POST /companies/register
├── services/
│   └── auth_service.py                # register_company() — all business logic
├── repositories/
│   ├── company_repo.py                # CompanyRepository: get_by_name, create
│   └── user_repo.py                   # UserRepository: get_by_email, create
├── models/
│   ├── company.py                     # Company ORM model + SubscriptionTier enum
│   └── user.py                        # User ORM model + Role enum
├── schemas/
│   └── company.py                     # CompanyRegisterRequest, CompanyRegisterResponse
├── core/
│   └── security.py                    # hash_password()
└── db/
    └── session.py                     # engine + SessionLocal + get_db

alembic/
└── versions/
    └── 001_create_companies_and_users.py   # Initial migration

tests/
├── unit/
│   └── test_auth_service_register.py  # Unit tests (mocked repos)
└── integration/
    └── test_register_company.py       # Full flow against real PostgreSQL
```

**Structure Decision**: Single FastAPI web service following the 3-layer architecture
defined in the constitution. Layout matches the `app/` structure documented in
CLAUDE.md exactly. No additional projects or packages needed.
