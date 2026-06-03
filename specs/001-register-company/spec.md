# Feature Specification: Register Company Account

**Feature Branch**: `001-register-company`

**Created**: 2026-06-03

**Status**: Draft

**Input**: UC-1.1 — Register Company Account (Corporate Admin) from project CLAUDE.md

## User Scenarios & Testing *(mandatory)*

### User Story 1 — New Business Registers on the Platform (Priority: P1)

A prospective corporate admin (company owner or HR manager) visits the platform and
creates a new company account. They provide their company name, their own contact
email, a password, and select a subscription tier. On success, the company is live
on the platform and the admin can immediately begin onboarding employees.

**Why this priority**: This is the entry point for all company tenants. Without
successful company registration, no other feature in the platform is usable.

**Independent Test**: Can be fully tested by submitting a valid registration form with
a unique company name and verifying that the company appears in the system and the
admin account is functional immediately after.

**Acceptance Scenarios**:

1. **Given** no company named "Acme Corp" exists, **When** a corporate admin submits
   a registration with name "Acme Corp", email, password, and "Basic" tier,
   **Then** a new company account is created, the admin user is associated with it,
   and the admin can log in immediately.

2. **Given** the registration form is open, **When** the admin selects "Premium"
   subscription tier, **Then** the account is created with Premium tier recorded
   and the admin can confirm their tier selection before submitting.

3. **Given** a valid registration is submitted, **When** the system processes it,
   **Then** the admin receives confirmation that the account is active.

---

### User Story 2 — Duplicate Company Name Is Rejected (Priority: P2)

A prospective admin attempts to register a company name that is already in use by
another tenant. The system must prevent the collision and inform the admin clearly
so they can choose a different name.

**Why this priority**: Company name uniqueness is a core platform invariant. Allowing
duplicates would break tenant isolation and cause confusion across the system.

**Independent Test**: Register "Acme Corp" successfully, then attempt to register
"Acme Corp" again and verify the second attempt is rejected with an informative
message — without affecting the first company's account.

**Acceptance Scenarios**:

1. **Given** "Acme Corp" is already a registered company, **When** a new admin
   submits registration with the same name, **Then** the system rejects the request
   and displays a message indicating the company name is already taken.

2. **Given** a duplicate name rejection occurs, **When** the admin enters a different
   unique name and resubmits, **Then** registration succeeds and the new company is
   created.

---

### User Story 3 — Admin Chooses Subscription Tier at Registration (Priority: P3)

During registration, the corporate admin selects Basic, Premium, or Enterprise
subscription tier. The choice determines the daily booking quota available to all
members of that company. The tier must be clearly presented and confirmed before
submission.

**Why this priority**: The tier selection directly governs how much workspace each
member can book per day. Getting the right tier at registration avoids post-signup
reconfiguration.

**Independent Test**: Complete registration with each tier option independently and
verify the selected tier is reflected in the resulting company record.

**Acceptance Scenarios**:

1. **Given** the registration form is displayed, **When** the admin views the tier
   options, **Then** Basic (2 h/day per member), Premium (3 h/day per member), and
   Enterprise (unlimited per member) options are all visible with their quota
   descriptions.

2. **Given** the admin selects Basic tier, **When** registration completes,
   **Then** the company is recorded with the Basic subscription and all members
   inherit the 2 h/day daily booking limit.

3. **Given** the admin selects Premium tier, **When** registration completes,
   **Then** the company is recorded with Premium subscription and all members
   inherit the 3 h/day daily booking limit.

4. **Given** the admin selects Enterprise tier, **When** registration completes,
   **Then** the company is recorded with Enterprise subscription and all members
   have no daily booking limit imposed.

---

### Edge Cases

- What happens when the admin submits a company name that differs only by
  letter case (e.g., "acme corp" vs "Acme Corp")? — Name comparison MUST be
  case-insensitive to prevent near-duplicate tenants.
- What happens when required fields (company name, email, password, tier) are
  missing or blank? — The system MUST reject the submission and indicate which
  fields are incomplete.
- What happens if the same admin email is used in a second registration attempt?
  — Admin email uniqueness is enforced; the second attempt MUST be rejected
  with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow a prospective corporate admin to register a new
  company account by providing: company name, admin email address, password, and
  subscription tier.
- **FR-002**: Company name MUST be unique across all registered companies;
  comparison MUST be case-insensitive.
- **FR-003**: System MUST offer exactly three subscription tiers at registration:
  Basic (2 h/day member quota), Premium (3 h/day member quota), and Enterprise
  (unlimited daily quota).
- **FR-004**: System MUST validate that the submitted company name is not already
  taken before creating any records.
- **FR-005**: System MUST reject registration if any required field (company name,
  email, password, tier) is absent or blank, returning a clear field-level message.
- **FR-006**: System MUST create a company record and a linked corporate admin user
  account in a single atomic operation — either both succeed or neither is persisted.
- **FR-007**: System MUST reject registration if the provided admin email address is
  already associated with an existing account.
- **FR-008**: Upon successful registration, the admin account MUST be immediately
  active and usable without any additional manual approval step.

### Key Entities *(include if feature involves data)*

- **Company**: The registered business tenant. Key attributes: name (unique,
  case-insensitive), subscription tier (Basic | Premium), registration timestamp.
- **Corporate Admin**: The user created during registration. Key attributes: email
  (unique), hashed password, role (corporate_admin), association to the company.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A corporate admin can complete the full company registration process
  in under 2 minutes from opening the registration form to having an active account.
- **SC-002**: 100% of registration attempts with a duplicate company name (exact
  or case-variant match) are rejected before any records are created.
- **SC-003**: The new company account and admin credentials are fully functional
  immediately after a successful registration, with zero manual activation steps.
- **SC-004**: 100% of registrations with missing required fields are rejected with
  a field-specific error message that allows the admin to identify and correct the issue.
- **SC-005**: The selected subscription tier is correctly recorded for 100% of
  successful registrations, verifiable immediately after account creation.

## Assumptions

- The registration form is publicly accessible without any prior authentication.
- Basic, Premium, and Enterprise are the only three subscription tiers available at
  launch; no custom or additional tiers exist at this stage.
- Email format validation follows standard RFC 5322 rules; no additional domain
  allowlist/blocklist is required at this phase.
- No email verification (confirmation link) is required after registration —
  the account is active immediately on submission.
- Password strength rules (minimum length, complexity) follow platform-wide
  security defaults and are not specific to this feature.
- A corporate admin can only be associated with one company; multi-company
  admin management is out of scope for this feature.
