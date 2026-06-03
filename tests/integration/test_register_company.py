import pytest
from sqlalchemy import select
from uuid import UUID

BASE_PAYLOAD = {
    "company_name": "Acme Corp",
    "admin_email": "alice@acme.com",
    "admin_password": "s3cur3P@ss",
    "subscription_tier": "basic",
}


# ── T022: Happy path integration test ────────────────────────────────────────

async def test_register_company_success(client, db_session):
    from app.models.company import Company
    from app.models.user import User

    response = await client.post("/companies/register", json=BASE_PAYLOAD)
    assert response.status_code == 201

    body = response.json()
    assert UUID(body["company_id"])
    assert body["company_name"] == "Acme Corp"
    assert body["subscription_tier"] == "basic"
    assert UUID(body["admin_user_id"])
    assert body["admin_email"] == "alice@acme.com"
    assert "created_at" in body

    result = await db_session.execute(select(Company).where(Company.name == "Acme Corp"))
    company = result.scalars().first()
    assert company is not None
    assert str(company.id) == body["company_id"]

    result = await db_session.execute(select(User).where(User.email == "alice@acme.com"))
    user = result.scalars().first()
    assert user is not None
    assert str(user.id) == body["admin_user_id"]
    assert user.company_id == company.id


# ── T025: Duplicate-rejection integration tests ───────────────────────────────

async def test_duplicate_company_name_exact_returns_409(client):
    await client.post("/companies/register", json=BASE_PAYLOAD)
    response = await client.post("/companies/register", json=BASE_PAYLOAD)
    assert response.status_code == 409
    assert response.json()["detail"] == "A company with this name already exists."


async def test_duplicate_company_name_case_variant_returns_409(client):
    await client.post("/companies/register", json=BASE_PAYLOAD)
    payload = {**BASE_PAYLOAD, "company_name": "acme corp", "admin_email": "other@example.com"}
    response = await client.post("/companies/register", json=payload)
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


async def test_duplicate_admin_email_returns_409(client):
    await client.post("/companies/register", json=BASE_PAYLOAD)
    payload = {**BASE_PAYLOAD, "company_name": "Other Corp"}
    response = await client.post("/companies/register", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"] == "An account with this email address already exists."


async def test_no_new_rows_after_409(client, db_session):
    from app.models.company import Company
    from app.models.user import User

    await client.post("/companies/register", json=BASE_PAYLOAD)

    result = await db_session.execute(select(Company))
    initial_companies = len(result.scalars().all())
    result = await db_session.execute(select(User))
    initial_users = len(result.scalars().all())

    await client.post("/companies/register", json=BASE_PAYLOAD)

    result = await db_session.execute(select(Company))
    assert len(result.scalars().all()) == initial_companies
    result = await db_session.execute(select(User))
    assert len(result.scalars().all()) == initial_users


# ── T028: All three tiers integration tests ───────────────────────────────────

@pytest.mark.parametrize("tier", ["basic", "premium", "enterprise"])
async def test_all_tiers_accepted(client, db_session, tier):
    from app.models.company import Company

    payload = {
        "company_name": f"TierCo {tier}",
        "admin_email": f"admin-{tier}@example.com",
        "admin_password": "s3cur3P@ss",
        "subscription_tier": tier,
    }
    response = await client.post("/companies/register", json=payload)
    assert response.status_code == 201
    assert response.json()["subscription_tier"] == tier

    result = await db_session.execute(select(Company).where(Company.name == f"TierCo {tier}"))
    company = result.scalars().first()
    assert company is not None
    assert company.subscription_tier.value == tier


# ── Validation failure tests (422) ────────────────────────────────────────────

async def test_missing_company_name_returns_422(client):
    payload = {k: v for k, v in BASE_PAYLOAD.items() if k != "company_name"}
    response = await client.post("/companies/register", json=payload)
    assert response.status_code == 422


async def test_short_password_returns_422(client):
    response = await client.post("/companies/register", json={**BASE_PAYLOAD, "admin_password": "short"})
    assert response.status_code == 422


async def test_invalid_tier_returns_422(client):
    response = await client.post("/companies/register", json={**BASE_PAYLOAD, "subscription_tier": "gold"})
    assert response.status_code == 422
