# Workspace Reservation Platform

## Project Overview
A multi-tenant workspace/room reservation platform built with FastAPI. The system manages physical room bookings for companies, handles IoT door access, enforces subscription-based quotas, and automates overtime violation auditing.

---

## Tech Stack
| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| Framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Auth | JWT (python-jose) |
| Container | Docker + Docker Compose |
| Dev Environment | WSL2 (Ubuntu 22.04) |
| Testing | pytest |
| IDE | Antigravity (VS Code fork) |

---

## Architecture

This project follows a **3-Layer Architecture** combined with the **Repository Pattern**. The goal is a clean separation of concerns so that business logic, data access, and the web interface are decoupled and independently testable.

### The Three Layers

```
┌─────────────────────────────────────────────────────────┐
│  1. PRESENTATION LAYER (API / Routers)                   │
│     - FastAPI routers & endpoints                        │
│     - Request/response validation (Pydantic schemas)     │
│     - Auth dependencies, HTTP status codes               │
│     - NO business logic, NO direct DB access             │
└─────────────────────────────────────────────────────────┘
                          │ calls
                          ▼
┌─────────────────────────────────────────────────────────┐
│  2. BUSINESS / SERVICE LAYER (Services)                  │
│     - All business rules (quota checks, overlap checks,  │
│       penalty calculations, status transitions)          │
│     - Orchestrates repositories                          │
│     - Framework-agnostic (knows nothing about HTTP)      │
└─────────────────────────────────────────────────────────┘
                          │ calls
                          ▼
┌─────────────────────────────────────────────────────────┐
│  3. DATA ACCESS LAYER (Repositories)                     │
│     - Repository Pattern: one repo per aggregate         │
│     - All SQLAlchemy queries live here                   │
│     - Returns ORM models / domain objects                │
│     - The ONLY layer that talks to the database          │
└─────────────────────────────────────────────────────────┘
                          │ uses
                          ▼
                  PostgreSQL (via SQLAlchemy)
```

### Layer Responsibilities

| Layer | Folder | Responsibility | May Depend On |
|-------|--------|----------------|---------------|
| Presentation | `app/api/` (routers) | HTTP concerns, validation, serialization | Service layer |
| Business | `app/services/` | Business rules & orchestration | Repository layer |
| Data Access | `app/repositories/` | Database queries via SQLAlchemy | ORM models |

### Repository Pattern

- Each major entity (Company, User, Room, Reservation, QuotaPenalty) gets its **own repository class**.
- Repositories expose intention-revealing methods like `get_by_id`, `find_overlapping_reservations`, `get_active_penalties_for_date` — **not** raw queries scattered across the codebase.
- Services depend on repositories through their interface, so the database can be swapped or mocked in tests without touching business logic.

### Key Rules
1. **Dependencies point downward only**: Presentation → Service → Repository. Never the reverse.
2. **No layer-skipping**: Routers must not query the database directly; they go through services.
3. **Business logic lives in services**, never in routers or repositories.
4. **All DB access is isolated in repositories** — if you see a SQLAlchemy query outside `app/repositories/`, it's in the wrong place.

### Proposed Project Structure
```
app/
├── api/                  # Presentation Layer
│   ├── deps.py           # Shared dependencies (auth, db session)
│   └── routers/
│       ├── auth.py
│       ├── companies.py
│       ├── reservations.py
│       ├── rooms.py
│       └── iot.py
├── services/             # Business Layer
│   ├── auth_service.py
│   ├── reservation_service.py
│   ├── quota_service.py
│   └── audit_service.py
├── repositories/         # Data Access Layer
│   ├── base.py           # Generic base repository
│   ├── company_repo.py
│   ├── user_repo.py
│   ├── room_repo.py
│   ├── reservation_repo.py
│   └── penalty_repo.py
├── models/               # SQLAlchemy ORM models
├── schemas/              # Pydantic request/response models
├── core/                 # Config, security, settings
│   ├── config.py
│   └── security.py
├── db/                   # DB session & engine setup
│   └── session.py
└── main.py               # FastAPI app entrypoint
```

---

## Actors

| Actor | Type | Description |
|-------|------|-------------|
| Corporate Admin (Employer) | Human | Company owner or HR manager. Registers the organization, chooses subscription tier, onboards employees. |
| Member (Employee) | Human | Staff member who searches workspaces, manages reservations, and checks into rooms. |
| Platform Admin | Human | Super-administrator who manages global room inventory and views macro-level analytics. |
| IoT Door Reader | System | Hardware emulator/webhook client that sends signals when an access card is swiped at a room entrance. |
| Automated System | System | Background cron job that audits expired reservations and applies penalties. |

---

## Use Cases

### UC-1: Authentication & User Management

**UC-1.1 — Register Company Account** (Corporate Admin)
- Registers a new business tenant on the platform
- Company name must be unique
- Admin freely selects subscription tier (Basic, Premium or Enterprise) during registration

**UC-1.2 — Onboard Member** (Corporate Admin)
- Adds an employee profile under the company's organizational umbrella
- System maps the member to the admin's `company_id`
- System auto-generates a temporary password and emails login credentials to the new employee

**UC-1.3 — Authenticate User** (Member / Corporate Admin)
- Validates user login credentials
- Verifies passwords against security hashes
- Generates a secure JWT containing: User ID, Role, Company ID, and inherited Tier limits

**UC-1.4 — Fetch User Profile** (Member / Corporate Admin)
- Retrieves active profile details and company associations
- Calculates remaining daily reservation hours

---

### UC-2: Reservation Management

**UC-2.1 — Search Available Spaces** (Member)
- Queries open physical rooms or hot-desks
- Filter parameters: time slots, capacities, asset tags

**UC-2.2 — Book Resource Room** (Member)
- Secures a room for a specific time window
- Rules:
  1. **No Overlaps**: Room must have zero active bookings during that window
  2. **Quota Verification**: Compares requested time against remaining daily allowance, factoring in active penalty deductions
     - Basic tier: 2 hours/day
     - Premium tier: 3 hours/day
     - Enterprise tier: unlimited/day

**UC-2.3 — Cancel Reservation** (Member)
- Drops a scheduled reservation from the user's booking ledger

**UC-2.4 — List Member Bookings** (Member)
- Returns chronological history of the user's reservations
- Statuses: pending, active, in_progress, completed, cancelled, overtime_violation

---

### UC-3: IoT & Automation

**UC-3.1 — Check-In to Space** (IoT Door Reader)
- Captures physical door swipes
- Validates current timestamp against an active booking for that specific user and room
- If valid: changes reservation status to `in_progress` and opens the door

**UC-3.2 — Audit Overtime Violation** (Automated System)
- Background process that sweeps for active check-ins exceeding their reservation end time without check-out
- Updates booking status to `overtime_violation`
- **Dynamic Quota Docking**: For every 15 minutes of overstay (rounded up), deduct 30 minutes from the member's daily quota for the next business day

**UC-3.3 — Space Analytics Dashboard** (Platform Admin)
- Generates macro-level metrics:
  - Peak operational hours
  - Room vacancy percentages
  - Corporate no-show frequencies

---

## Data Model

```
companies
├── id
├── name (unique)
├── subscription_tier (basic | premium | enterprise)
└── created_at

users
├── id
├── company_id (FK → companies)
├── email (unique)
├── password_hash
├── role (corporate_admin | member | platform_admin)
├── is_temp_password
└── created_at

rooms
├── id
├── name
├── capacity
├── asset_tags (array)
├── is_active
└── created_at

reservations
├── id
├── user_id (FK → users)
├── room_id (FK → rooms)
├── start_time
├── end_time
├── status (pending | in_progress | completed | cancelled | overtime_violation)
└── created_at

quota_penalties
├── id
├── user_id (FK → users)
├── penalty_minutes
├── applied_date (next business day)
├── reason
└── created_at
```

---

## Business Rules Summary

| Rule | Detail |
|------|--------|
| Subscription tiers | Basic: 2h/day quota, Premium: 3h/day quota |
| No overlap booking | A room cannot have two active reservations at the same time |
| Quota check on booking | Remaining quota = daily limit - used today - active penalties |
| Overtime penalty | ceil(overstay_minutes / 15) × 30 min deducted from next business day quota |
| IoT check-in validation | Timestamp must fall within an active reservation window |
| Temp password | Auto-generated on member onboarding, emailed to member |

---

## Reservation Status Flow
```
pending → in_progress (on IoT check-in)
        → cancelled (on manual cancel)

in_progress → completed (on check-out)
            → overtime_violation (on audit cron job)
```

---

## Development Environment
- OS: Windows 11 with WSL2 (Ubuntu 22.04)
- All development happens inside WSL
- Docker Compose manages PostgreSQL and the FastAPI app
- Antigravity IDE connected to WSL via Remote-WSL extension

<!-- SPECKIT START -->
## Active Feature

**Feature**: Register Company Account (`001-register-company`)
**Plan**: [specs/001-register-company/plan.md](specs/001-register-company/plan.md)
**Spec**: [specs/001-register-company/spec.md](specs/001-register-company/spec.md)
**Status**: Planning complete — ready for `/speckit-tasks`
<!-- SPECKIT END -->
