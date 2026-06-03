# Tasks: Register Company Account

**Input**: Design documents from `specs/001-register-company/`

**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/POST_register_company.md ✅, quickstart.md ✅

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- All tasks include exact file paths

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the project skeleton and declare all runtime dependencies before any feature work begins.

- [X] T001 Create project directory structure per plan.md (`app/api/routers/`, `app/services/`, `app/repositories/`, `app/models/`, `app/schemas/`, `app/core/`, `app/db/`, `alembic/versions/`, `tests/unit/`, `tests/integration/`); add empty `__init__.py` to every Python package directory (`app/`, `app/api/`, `app/api/routers/`, `app/services/`, `app/repositories/`, `app/models/`, `app/schemas/`, `app/core/`, `app/db/`, `tests/`, `tests/unit/`, `tests/integration/`); and create `pytest.ini` at repo root with `testpaths = tests` and `pythonpath = .`
- [X] T002 [P] Create `requirements.txt` with runtime dependencies (fastapi, uvicorn[standard], sqlalchemy, alembic, pydantic[email], pydantic-settings, passlib[bcrypt], python-jose[cryptography], psycopg2-binary) and dev dependencies (pytest, pytest-asyncio, httpx)
- [X] T003 [P] Create `docker-compose.yml` with PostgreSQL 15 service (`db`) on port 5432 and FastAPI service (`api`) on port 8000 mounting the app directory
- [X] T004 [P] Create `.env.example` documenting `DATABASE_URL`, `SECRET_KEY`, and `TEST_DATABASE_URL` environment variables with example values (e.g., `TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/workspace_test`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure all three user stories depend on — database connectivity, app configuration, and FastAPI wiring.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Create `app/core/config.py` with a Pydantic `BaseSettings` subclass loading `DATABASE_URL` from the environment
- [X] T006 [P] Create `app/db/session.py` with SQLAlchemy engine (from `config.DATABASE_URL`), `SessionLocal` factory, and `get_db` generator
- [X] T007 [P] Create `app/models/base.py` declaring the SQLAlchemy `declarative_base()` instance used by all ORM models
- [X] T008 [P] Create `app/api/deps.py` exposing `get_db` as a FastAPI `Depends`-compatible generator (re-exports from `app.db.session`)
- [X] T009 Initialize Alembic (`alembic init alembic`) and configure `alembic/env.py` to: (1) import `app.models.base.Base` as `target_metadata`, (2) explicitly import `app.models.company` and `app.models.user` so all ORM models register with `Base.metadata` before autogenerate runs (without these imports Alembic sees an empty metadata and generates a no-op migration), and (3) read `DATABASE_URL` from `app.core.config`
- [X] T010 [P] Create `app/main.py` with FastAPI app instance and `GET /health` endpoint returning `{"status": "ok"}`; do NOT import or register any routers yet — the companies router is wired in T020 once `app/api/routers/companies.py` exists
- [X] T011 [P] Create `tests/conftest.py` with pytest fixtures: `test_engine` (TEST_DATABASE_URL from env), `db_session` (fresh transaction rolled back after each test), and `client` (TestClient wrapping app with `get_db` overridden to use `db_session`)

**Checkpoint**: Foundation ready — all three user stories can now be implemented.

---

## Phase 3: User Story 1 — New Business Registers on the Platform (Priority: P1) 🎯 MVP

**Goal**: `POST /companies/register` with a valid unique company name, admin email, password ≥ 8 chars, and subscription_tier returns 201 with `company_id` and `admin_user_id`; both records are persisted atomically.

**Independent Test**: `curl -X POST http://localhost:8000/companies/register -d '{"company_name":"Acme Corp","admin_email":"alice@acme.com","admin_password":"s3cur3P@ss","subscription_tier":"basic"}'` → 201 response matching contract; verify company and user rows exist in DB.

- [X] T012 [P] [US1] Create `Company` ORM model with UUID primary key, `name` (VARCHAR 255 non-null), `subscription_tier` (`SubscriptionTier` enum: basic/premium/enterprise, non-null), and `created_at` (TIMESTAMPTZ default now()) in `app/models/company.py`
- [X] T013 [P] [US1] Create `User` ORM model with UUID primary key, `company_id` FK to companies, `email` (VARCHAR 320 unique non-null), `password_hash` (VARCHAR 255 non-null), `role` (`Role` enum: corporate_admin/member/platform_admin, default corporate_admin), `is_temp_password` (BOOLEAN default false), and `created_at` in `app/models/user.py`
- [X] T014 [P] [US1] Implement `hash_password(plain: str) -> str` in `app/core/security.py` using `passlib.context.CryptContext(schemes=["bcrypt"])`
- [X] T015 [P] [US1] Create `CompanyRegisterRequest` (company_name: str max_length=255, admin_email: EmailStr, admin_password: str min_length=8, subscription_tier: SubscriptionTier) and `CompanyRegisterResponse` (company_id: UUID, company_name: str, subscription_tier: SubscriptionTier, admin_user_id: UUID, admin_email: str, created_at: datetime) Pydantic schemas in `app/schemas/company.py`
- [X] T016 [P] [US1] Implement `CompanyRepository` with `get_by_name(db, name: str) -> Company | None` (query using `func.lower(Company.name) == name.lower()`) and `create(db, name: str, tier: SubscriptionTier) -> Company` in `app/repositories/company_repo.py`
- [X] T017 [P] [US1] Implement `UserRepository` with `get_by_email(db, email: str) -> User | None` and `create(db, company_id: UUID, email: str, password_hash: str, role: Role) -> User` in `app/repositories/user_repo.py`
- [X] T018 [US1] Write Alembic migration `alembic/versions/001_create_companies_and_users.py`: create `subscription_tier` ENUM type, `companies` table, functional unique index `CREATE UNIQUE INDEX uq_companies_name_lower ON companies (lower(name))`, `role` ENUM type, and `users` table with FK to companies; implement `downgrade()` to drop tables then ENUM types in reverse order
- [X] T019 [US1] Implement `register_company(db: Session, request: CompanyRegisterRequest) -> CompanyRegisterResponse` in `app/services/auth_service.py`: call `CompanyRepository.get_by_name` (raise `HTTPException(409)` with `"A company with this name already exists."` if found), call `UserRepository.get_by_email` (raise `HTTPException(409)` with `"An account with this email address already exists."` if found), call `security.hash_password`, call `CompanyRepository.create`, call `UserRepository.create`, `db.commit()`, return `CompanyRegisterResponse`
- [X] T020 [US1] Implement `POST /companies/register` route handler in `app/api/routers/companies.py`: accept `CompanyRegisterRequest` body and `db: Session = Depends(get_db)`, delegate to `auth_service.register_company(db, request)`, return `status_code=201` with `CompanyRegisterResponse`; then update `app/main.py` to include this router with `app.include_router(companies_router, prefix="/companies")`
- [X] T021 [P] [US1] Write unit tests for `register_company()` happy path in `tests/unit/test_auth_service_register.py`: mock `CompanyRepository.get_by_name` returning `None` and `UserRepository.get_by_email` returning `None`, assert returned response has correct `company_name`, `subscription_tier`, `admin_email`, and that `password_hash` is a bcrypt hash (not the plaintext password)
- [X] T022 [P] [US1] Write integration test for successful end-to-end registration in `tests/integration/test_register_company.py`: POST valid payload → assert 201, response body matches `CompanyRegisterResponse` schema, DB query confirms company row and user row both exist with correct field values

**Checkpoint**: User Story 1 is independently functional — basic tier registration succeeds end-to-end.

---

## Phase 4: User Story 2 — Duplicate Company Name Is Rejected (Priority: P2)

**Goal**: `POST /companies/register` with a company name matching an existing company (exact match OR case-insensitive variant) returns 409 with `"A company with this name already exists."` and creates zero records.

**Independent Test**: Register `"Acme Corp"`, then POST `{"company_name": "acme corp", "admin_email": "other@example.com", ...}` → 409; verify no new company or user rows in DB.

- [X] T023 [P] [US2] Write unit tests for duplicate company name rejection in `tests/unit/test_auth_service_register.py`: mock `CompanyRepository.get_by_name` returning an existing `Company`, assert `register_company` raises `HTTPException` with `status_code=409` and detail `"A company with this name already exists."`; add a second test with a case-variant name to confirm the same rejection path
- [X] T024 [P] [US2] Write unit tests for duplicate admin email rejection in `tests/unit/test_auth_service_register.py`: mock `CompanyRepository.get_by_name` returning `None` and `UserRepository.get_by_email` returning an existing `User`, assert `HTTPException(409)` with `"An account with this email address already exists."`
- [X] T025 [P] [US2] Write integration tests for all duplicate-rejection scenarios in `tests/integration/test_register_company.py`: register `"Acme Corp"` successfully → POST `"Acme Corp"` (exact) → assert 409; POST `"acme corp"` (lowercase variant) → assert 409; POST new name but same admin email → assert 409; verify DB row counts are unchanged after each rejected request

**Checkpoint**: Duplicate company name and email rejection confirmed at unit and integration level.

---

## Phase 5: User Story 3 — Admin Chooses Subscription Tier at Registration (Priority: P3)

**Goal**: All three tiers (basic, premium, enterprise) are accepted by `POST /companies/register`, persisted correctly in the DB, and the `QUOTA_MINUTES` mapping is defined for downstream reservation logic.

**Independent Test**: Register one company per tier; assert `subscription_tier` in each 201 response and DB row matches the submitted tier; assert `QUOTA_MINUTES[SubscriptionTier.basic] == 120`, `QUOTA_MINUTES[SubscriptionTier.premium] == 180`, `QUOTA_MINUTES[SubscriptionTier.enterprise] is None`.

- [X] T026 [US3] Define `QUOTA_MINUTES: dict[SubscriptionTier, int | None] = {SubscriptionTier.basic: 120, SubscriptionTier.premium: 180, SubscriptionTier.enterprise: None}` as a module-level constant in `app/services/auth_service.py` (adjacent to `register_company` so `reservation_service.py` can import it later)
- [X] T027 [P] [US3] Write unit tests for tier handling in `tests/unit/test_auth_service_register.py`: assert `QUOTA_MINUTES` values for all three tiers; assert `CompanyRegisterRequest` with an invalid tier string (e.g. `"gold"`) raises `ValidationError` at schema level (no DB access needed)
- [X] T028 [P] [US3] Write integration tests for all three tiers in `tests/integration/test_register_company.py`: POST with `"basic"` → response and DB both show `"basic"`; POST with `"premium"` → `"premium"`; POST with `"enterprise"` → `"enterprise"`

**Checkpoint**: All three subscription tiers verified end-to-end; QUOTA_MINUTES ready for reservation_service.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Contract compliance, quickstart validation, and migration reversibility — confirms the feature is production-ready.

- [X] T029 [P] Verify `POST /companies/register` 201 response body matches every field in `specs/001-register-company/contracts/POST_register_company.md`: `company_id` (UUID), `company_name` (string), `subscription_tier` (enum string), `admin_user_id` (UUID), `admin_email` (string), `created_at` (ISO 8601 UTC timestamp)
- [ ] T030 [P] Run the quickstart.md validation checklist against the running Docker Compose stack: all 8 scenarios (201 happy path, 409 duplicate name exact, 409 duplicate name case-variant, 409 duplicate email, 422 missing company_name, 422 password < 8 chars, 422 invalid tier, 201 enterprise tier) produce the documented HTTP status codes and response shapes
- [ ] T031 Confirm `alembic upgrade head` applies migration `001_create_companies_and_users` cleanly against the Docker Compose PostgreSQL service, and `alembic downgrade base` reverses all changes (drops users table, companies table, and both ENUM types) without error

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (Foundational)**: Depends on Phase 1 — blocks all user stories
- **Phase 3 (US1)**: Depends on Phase 2 — no dependency on US2 or US3
- **Phase 4 (US2)**: Depends on Phase 3 (reuses same service, repos, and endpoint)
- **Phase 5 (US3)**: Depends on Phase 3 (reuses same models and schemas)
- **Phase 6 (Polish)**: Depends on Phases 3, 4, and 5

### Within Phase 3 (US1)

```
T012 ──┐
T013 ──┤
T014 ──┼──► (all parallel) ──► T018 ──► T019 ──► T020 ──► T021 [P]
T015 ──┤                                                  └──► T022 [P]
T016 ──┤
T017 ──┘
```

- ORM models (T012, T013) before repositories (T016, T017) which import them
- Security utility (T014) before service (T019) which calls `hash_password`
- Schemas (T015) before service (T019) which returns `CompanyRegisterResponse`
- Migration (T018) before integration tests (T022) which require DB tables
- Service (T019) before router (T020)
- Router (T020) before integration tests (T022)

### Parallel Opportunities

**Phase 2**: T006, T007, T008, T010, T011 can all start in parallel once T005 is drafted.

**Phase 3**: T012–T017 are all parallel (different files, no cross-dependency). After all six complete, T018 → T019 → T020 are sequential. T021 and T022 are parallel with each other after T019 and T020 complete respectively.

**Phase 4**: T023, T024, T025 are fully parallel (all different test scenarios, same file sections).

**Phase 5**: T027 and T028 are parallel after T026 completes.

**Phase 6**: T029 and T030 are parallel; T031 can run independently.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational — **CRITICAL, blocks everything**
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `pytest tests/` passes; quickstart scenario 1 returns 201
5. Deploy / demo if ready

### Incremental Delivery

1. Phase 1 + 2 → project skeleton and DB wiring ready
2. Phase 3 (US1) → `POST /companies/register` happy path works (MVP)
3. Phase 4 (US2) → duplicate rejection verified
4. Phase 5 (US3) → all three tiers verified
5. Phase 6 → contract compliance and quickstart checklist complete

### Single-Developer Sequence

```
Phase 1:  T001 → T002, T003, T004 (parallel)
Phase 2:  T005 → T006, T007, T008, T009 → T010, T011 (parallel pairs)
Phase 3:  T012–T017 (all parallel) → T018 → T019 → T020 → T021, T022 (parallel)
Phase 4:  T023, T024, T025 (all parallel)
Phase 5:  T026 → T027, T028 (parallel)
Phase 6:  T029, T030 (parallel) + T031
```

---

## Notes

- `[P]` tasks target different files with no unresolved dependencies — safe to assign to parallel workers or run concurrently with an LLM agent
- `[Story]` label maps every task back to a user story in `specs/001-register-company/spec.md` for traceability
- The functional unique index (`lower(name)`) in T018 is the database-level guard; `CompanyRepository.get_by_name` in T016 is the service-level guard that returns a user-friendly 409 before the constraint fires
- Run `alembic upgrade head` (T031) before executing any integration test in Phase 3–5
- Commit after each phase checkpoint to preserve stable, independently runnable increments
