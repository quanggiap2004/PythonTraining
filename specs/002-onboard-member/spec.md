# Feature Specification: Onboard Member

**Feature Branch**: `002-onboard-member`

**Created**: 2026-06-03

**Status**: Draft

**Input**: User description: "UC-1.2 — Onboard Member (Corporate Admin) — Adds an employee profile under the company's organizational umbrella. System maps the member to the admin's company_id. System auto-generates a temporary password and emails login credentials to the new employee."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Successful Member Onboarding (Priority: P1)

A Corporate Admin wants to add a new employee to the platform. They provide the employee's email address and full name. The system creates the member account, links it to the admin's company, generates a temporary password, and emails the login credentials directly to the new employee.

**Why this priority**: This is the core use case — without it, employees cannot be granted access to the platform at all. Everything else depends on members existing in the system.

**Independent Test**: Can be fully tested by having a Corporate Admin submit a new member's details and verifying that (a) the member account appears in the system with the correct company association, and (b) the new employee receives a credential email with a working temporary password.

**Acceptance Scenarios**:

1. **Given** an authenticated Corporate Admin, **When** they submit a valid email address and full name for a new employee, **Then** the system creates a member account linked to the admin's company, marks it as requiring a password change, and sends a welcome email containing the login credentials to the employee's email address.
2. **Given** a new member account has been created, **When** the new employee attempts to log in with the temporary credentials from the email, **Then** login succeeds and the system indicates a password change is required.

---

### User Story 2 - Rejected Duplicate Email (Priority: P2)

A Corporate Admin attempts to onboard an employee whose email address is already registered on the platform.

**Why this priority**: Email uniqueness is a core data integrity constraint. Without this check, the system would allow conflicting accounts and break authentication.

**Independent Test**: Can be fully tested by attempting to create a member with an email that already belongs to any existing user and verifying the operation is rejected with a clear error.

**Acceptance Scenarios**:

1. **Given** an email address already registered in the system, **When** a Corporate Admin submits that email for onboarding, **Then** the system rejects the request with a clear message indicating the email is already in use — no new account is created and no email is sent.

---

### User Story 3 - Unauthorized Onboarding Attempt (Priority: P3)

A Member (non-admin) or unauthenticated user attempts to call the onboarding endpoint.

**Why this priority**: Access control correctness is a security requirement. Any authenticated non-admin user must be blocked from creating accounts.

**Independent Test**: Can be fully tested by calling the onboarding endpoint as a Member-role user or without authentication and confirming rejection.

**Acceptance Scenarios**:

1. **Given** a user authenticated with the Member role, **When** they attempt to onboard a new employee, **Then** the system denies the request with an authorization error and creates no account.
2. **Given** an unauthenticated request, **When** the onboarding endpoint is called, **Then** the system rejects the request with an authentication error.

---

### User Story 4 - Cross-Company Isolation (Priority: P3)

A Corporate Admin cannot onboard members into a company other than their own.

**Why this priority**: Multi-tenancy isolation is a hard security requirement. An admin must never be able to inject users into a different company's roster.

**Independent Test**: Can be fully tested by verifying that the system always derives the target company from the admin's authenticated identity, ignoring any company identifier supplied in the request body.

**Acceptance Scenarios**:

1. **Given** an authenticated Corporate Admin for Company A, **When** they attempt to onboard a member specifying Company B as the target, **Then** the system ignores the supplied company and assigns the new member to Company A — or rejects the request if an explicit company override is supplied.

---

### Edge Cases

- What happens when the email delivery service is unavailable? The member account is created successfully but the admin is notified that the credential email could not be sent (email delivery failure does not roll back account creation).
- What happens when the provided email address is malformed? The system rejects the request before creating any account.
- What happens when the full name is blank or contains only whitespace? The system rejects the request with a validation error.
- What happens when two admins simultaneously onboard the same email address? The system ensures only one account is created; the second request receives an error indicating the email is already in use.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Only users with the Corporate Admin role MUST be permitted to access the member onboarding function; all other roles and unauthenticated requests MUST be rejected.
- **FR-002**: The Corporate Admin MUST provide the new employee's email address and full name to initiate onboarding.
- **FR-003**: The system MUST automatically assign the new member to the same company as the authenticated Corporate Admin, derived from the admin's identity — the target company MUST NOT be user-supplied.
- **FR-004**: The system MUST reject onboarding requests where the provided email address is already registered on the platform.
- **FR-005**: The system MUST auto-generate a temporary password for the new member account; the password MUST meet the platform's minimum security requirements (complexity and length).
- **FR-006**: The temporary password MUST be stored in a hashed, non-reversible form; plaintext passwords MUST NOT be persisted anywhere in the system.
- **FR-007**: The system MUST flag the new member account as requiring a password change on first login.
- **FR-008**: The new member's role MUST be set to "member" automatically; Corporate Admins MUST NOT be able to assign elevated roles during onboarding.
- **FR-009**: The system MUST send an email to the new employee's address containing their login credentials (email address and temporary password) immediately after account creation.
- **FR-010**: The system MUST return a confirmation response to the Corporate Admin indicating successful onboarding, without disclosing the generated temporary password.

### Key Entities

- **User (Member)**: Represents an employee account on the platform. Key attributes: unique email address, full name, hashed password, role (member), company association, temporary-password flag, creation timestamp.
- **Company**: The organizational tenant. A member belongs to exactly one company, inherited from the onboarding admin's company.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A Corporate Admin can complete the full onboarding of a new member in under 30 seconds from submitting the request to receiving a success confirmation.
- **SC-002**: 100% of successfully created member accounts result in a credential email delivered to the employee's inbox (excluding unavoidable email infrastructure failures outside the platform's control).
- **SC-003**: Zero instances of plaintext passwords stored, logged, or returned in any system response at any point in the onboarding flow.
- **SC-004**: Duplicate email registration attempts are rejected 100% of the time, regardless of concurrency (two simultaneous requests for the same email must result in at most one account).
- **SC-005**: Unauthorized onboarding attempts (non-admin roles or unauthenticated) are rejected 100% of the time with no side effects.
- **SC-006**: The newly created member can successfully authenticate using their temporary credentials immediately after the onboarding completes.

## Assumptions

- Email addresses are unique across the entire platform, not scoped per company. Two companies cannot share a member email address.
- The platform already has an email delivery mechanism in place; this feature consumes it without defining it.
- The Corporate Admin performing onboarding is already authenticated; this feature does not cover admin authentication.
- The temporary password complexity standard (minimum length and character requirements) is defined at the platform level and applied uniformly.
- Full name is a single free-text field (not split into first/last name) for simplicity in the initial version.
- The system does not support bulk onboarding in this feature; each invocation onboards exactly one member.
- Member onboarding does not include assigning workspace access permissions or subscription quotas directly — those are inherited from the company's subscription tier.
- If email delivery fails, the account remains created; the admin must manually retry or resend credentials through a separate mechanism (out of scope for this feature).
