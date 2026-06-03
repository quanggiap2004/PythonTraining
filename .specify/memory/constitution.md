<!--
Sync Impact Report
==================
Version change: 0.0.0 (uninitialized) → 1.0.0
Modified principles: None (initial creation — all placeholders replaced)
Added sections: Core Principles (5), Technology Constraints, Development Workflow, Governance
Removed sections: None
Templates requiring updates:
  ✅ .specify/templates/plan-template.md — Constitution Check gates are derived at plan time; template is correct as-is
  ✅ .specify/templates/spec-template.md — No constitution-specific changes required; template is generic
  ✅ .specify/templates/tasks-template.md — No constitution-specific changes required; template is generic
Follow-up TODOs: None — all placeholders resolved
-->

# Workspace Reservation Platform Constitution

## Core Principles

### I. Strict Layered Architecture (NON-NEGOTIABLE)

The system MUST be organized into exactly three layers with a strict downward dependency
flow: Presentation (API/Routers) → Business (Services) → Data Access (Repositories).

- Routers MUST NOT query the database directly; all DB access MUST go through services.
- Services MUST NOT import FastAPI or any HTTP-specific constructs.
- Repositories MUST NOT contain business rules or decision logic.
- Cross-layer shortcuts are forbidden regardless of perceived convenience.

**Rationale**: Clean separation ensures business logic and data access can each be tested,
replaced, or scaled independently without ripple effects across the codebase.

### II. Repository Pattern (NON-NEGOTIABLE)

Every major aggregate (Company, User, Room, Reservation, QuotaPenalty) MUST have its own
dedicated repository class under `app/repositories/`.

- All SQLAlchemy queries MUST reside inside `app/repositories/`. A query found outside
  this folder is a violation requiring immediate correction.
- Each repository MUST be defined as an abstract base class (ABCMeta) declaring the
  interface, plus a concrete PostgreSQL implementation class (e.g. `CompanyRepo` +
  `CompanyPostgresRepo`). This mirrors the C# `IRepository` + implementation pattern and
  makes the data store swappable without touching any other layer.
- Repositories MUST expose intention-revealing methods (e.g.,
  `find_overlapping_reservations`, `get_active_penalties_for_date`) rather than raw query
  surfaces.
- Repository methods MUST be `async def`. Session access is via the module-level
  `session` imported from `app.db.session` — no `db: Session` parameter may appear in
  any repository method signature.
- Services MUST depend on the abstract repository type (e.g. `CompanyRepo`) so the
  concrete implementation can be swapped or mocked without touching business logic.

**Rationale**: Centralizing data access enables consistent query patterns, simplifies
mocking in tests, and prevents query logic from leaking into unrelated layers.

### III. Business Logic Isolation (NON-NEGOTIABLE)

All domain rules MUST be implemented exclusively in `app/services/`. This includes quota
checks, overlap validation, penalty calculations, status transitions, and
subscription-tier enforcement.

- Routers MUST NOT contain conditional business logic — they handle HTTP concerns only
  (validation, serialization, auth dependency injection, HTTP status codes).
- Repositories MUST NOT make business decisions — they persist and retrieve data only.
- Adding business logic to a router or repository is always wrong, even as a temporary
  measure.

**Rationale**: The service layer is the single authoritative source of business truth,
making rules easy to locate, test in isolation, and reason about independently of HTTP
or database concerns.

### IV. Test Discipline

All business logic MUST be covered by pytest tests. Services MUST be designed to be
framework-agnostic so they can be tested without starting an HTTP server.

- Unit tests MUST cover service-layer rules: quota calculation, overlap detection,
  penalty application, and reservation status transition guards.
- Integration tests MUST verify the full reservation flow end-to-end including DB state.
- Repositories MUST be tested against a real PostgreSQL instance (no SQLite substitutes)
  to ensure query correctness under production-equivalent constraints.

**Rationale**: Framework-agnostic services lower the cost of unit tests; real-DB
integration tests prevent mock/production divergence that could mask broken migrations
or incorrect query behavior under PostgreSQL semantics.

### V. Security & Multi-Tenancy Enforcement

Every authenticated operation MUST enforce company-scoped data isolation via the JWT
payload.

- JWTs MUST carry: User ID, Role, Company ID, and inherited subscription tier limits.
- Services MUST validate that the requesting user's `company_id` matches the resource
  being accessed; cross-company data access is forbidden.
- Subscription tier quotas (Basic: 2 h/day, Premium: 3 h/day, Enterprise: unlimited)
  MUST be enforced in the service layer on every booking attempt, including active
  penalty deductions for Basic and Premium tiers.
- Temporary passwords auto-generated during member onboarding MUST be hashed before
  storage; plaintext credentials MUST NOT persist in the database at any point.

**Rationale**: Multi-tenancy correctness is a hard security requirement; quota
enforcement protects platform integrity and subscription-tier fairness.

## Technology Constraints

| Concern | Mandate |
|---------|---------|
| Language | Python 3.11+ |
| Framework | FastAPI — presentation layer only |
| ORM | SQLAlchemy (async) — repository layer only |
| DB Driver | asyncpg for async app; psycopg2-binary for Alembic migrations (sync) |
| Session Mgmt | `async_scoped_session` scoped to `asyncio.current_task` — one session per HTTP request, auto-managed |
| Transaction Mgmt | `@Transactional` decorator in `app/db/transaction.py`; `Propagation.REQUIRED` default; services MUST NOT call `session.commit()` directly |
| DI Pattern | Class-based FastAPI `Depends()` — abstract repo type as hint, concrete class as default; no external DI library |
| Migrations | Alembic — all schema changes via versioned migration files; sync URL derived by stripping `+asyncpg` from `DATABASE_URL` |
| Auth | JWT via python-jose; tokens carry user_id, role, company_id, tier |
| Testing | pytest + pytest-asyncio (`asyncio_mode = auto`); real PostgreSQL required for integration tests |
| Containerization | Docker + Docker Compose; all services declared in compose file |
| Dev Environment | WSL2 (Ubuntu 22.04); all development and shell commands run inside WSL |

No new runtime dependency may be introduced without team review confirming it does not
violate layering rules or introduce unacceptable security surface area.

## Development Workflow

- **Layer verification**: Every PR MUST be reviewed for layer violations before merge.
  A SQLAlchemy import outside `app/repositories/`, or HTTP-specific logic inside
  `app/services/`, blocks the PR unconditionally.
- **Migration discipline**: Database schema changes MUST be accompanied by an Alembic
  migration file. Direct `ALTER TABLE` on any shared environment without a migration
  is forbidden.
- **Status transitions**: Reservation status MUST follow the defined FSM
  (`pending → in_progress → completed / overtime_violation`). Arbitrary status
  assignments that bypass the FSM are forbidden.
- **Audit cron idempotency**: The overtime violation auditor MUST be idempotent —
  re-running it on already-processed reservations MUST produce no side effects.
- **IoT endpoint safety**: The check-in endpoint MUST validate the current timestamp
  against the active reservation window before transitioning any state.

## Governance

This constitution supersedes all other project practices. Any practice conflicting with
the principles above MUST be corrected, not accommodated.

**Amendment procedure**:
1. Open a PR that updates this file, bumps the version using semantic versioning
   (MAJOR: principle removal/redefinition; MINOR: new principle or section added;
   PATCH: wording or clarification), and updates the Last Amended date.
2. The PR description MUST explain the motivation and list all affected artifacts.
3. All dependent templates in `.specify/templates/` MUST be reviewed for consistency
   as part of the same amendment PR.

**Compliance review**: All code reviews MUST include a constitution check verifying
that changes do not violate the layering rules, repository pattern, or security
mandates defined above.

**Version**: 1.1.0 | **Ratified**: 2026-06-03 | **Last Amended**: 2026-06-03
