from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.db.transaction import _transaction_depth
from app.models.company import Company, SubscriptionTier
from app.models.user import User, Role
from app.schemas.company import CompanyRegisterRequest
from app.services.auth_service import AuthService, QUOTA_MINUTES


def _make_request(**kwargs):
    defaults = {
        "company_name": "Acme Corp",
        "admin_email": "alice@acme.com",
        "admin_password": "s3cur3P@ss",
        "subscription_tier": "basic",
    }
    defaults.update(kwargs)
    return CompanyRegisterRequest(**defaults)


def _make_company(name="Acme Corp", tier=SubscriptionTier.basic):
    return Company(id=uuid4(), name=name, subscription_tier=tier, created_at=datetime.utcnow())


def _make_user(company_id=None, email="alice@acme.com"):
    return User(
        id=uuid4(),
        company_id=company_id or uuid4(),
        email=email,
        password_hash="$2b$12$fakehash",
        role=Role.corporate_admin,
        is_temp_password=False,
        created_at=datetime.utcnow(),
    )


@pytest.fixture
def mock_transaction():
    """Pretend we're already inside a transaction so @Transactional joins it
    and skips commit/rollback/remove — no DB connection needed."""
    token = _transaction_depth.set(1)
    yield
    _transaction_depth.reset(token)


@pytest.fixture
def mock_repos():
    company_repo = MagicMock()
    company_repo.get_by_name = AsyncMock(return_value=None)
    company_repo.create = AsyncMock(return_value=_make_company())
    user_repo = MagicMock()
    user_repo.get_by_email = AsyncMock(return_value=None)
    user_repo.create = AsyncMock(return_value=_make_user())
    return company_repo, user_repo


# ── T021: Happy path ──────────────────────────────────────────────────────────

async def test_register_company_happy_path(mock_transaction, mock_repos):
    company_repo, user_repo = mock_repos
    company = _make_company()
    user = _make_user(company_id=company.id)
    company_repo.create = AsyncMock(return_value=company)
    user_repo.create = AsyncMock(return_value=user)

    service = AuthService(company_repo=company_repo, user_repo=user_repo)
    result = await service.register_company(_make_request())

    assert result.company_name == "Acme Corp"
    assert result.subscription_tier == SubscriptionTier.basic
    assert result.admin_email == "alice@acme.com"
    assert result.admin_user_id == user.id

    stored_hash = (
        user_repo.create.call_args[1].get("password_hash")
        or user_repo.create.call_args[0][2]
    )
    assert stored_hash != "s3cur3P@ss"
    assert stored_hash.startswith("$2b$")


# ── T023: Duplicate company name ──────────────────────────────────────────────

async def test_duplicate_company_name_raises_409(mock_transaction, mock_repos):
    company_repo, user_repo = mock_repos
    company_repo.get_by_name = AsyncMock(return_value=_make_company())

    service = AuthService(company_repo=company_repo, user_repo=user_repo)
    with pytest.raises(HTTPException) as exc_info:
        await service.register_company(_make_request())

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "A company with this name already exists."
    user_repo.get_by_email.assert_not_called()


async def test_duplicate_company_name_case_variant_raises_409(mock_transaction, mock_repos):
    company_repo, user_repo = mock_repos
    company_repo.get_by_name = AsyncMock(return_value=_make_company(name="Acme Corp"))

    service = AuthService(company_repo=company_repo, user_repo=user_repo)
    with pytest.raises(HTTPException) as exc_info:
        await service.register_company(_make_request(company_name="acme corp"))

    assert exc_info.value.status_code == 409
    assert "already exists" in exc_info.value.detail


# ── T024: Duplicate admin email ───────────────────────────────────────────────

async def test_duplicate_admin_email_raises_409(mock_transaction, mock_repos):
    company_repo, user_repo = mock_repos
    company_repo.get_by_name = AsyncMock(return_value=None)
    user_repo.get_by_email = AsyncMock(return_value=_make_user())

    service = AuthService(company_repo=company_repo, user_repo=user_repo)
    with pytest.raises(HTTPException) as exc_info:
        await service.register_company(_make_request())

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "An account with this email address already exists."


# ── T027: Quota minutes ───────────────────────────────────────────────────────

def test_quota_minutes_basic():
    assert QUOTA_MINUTES[SubscriptionTier.basic] == 120


def test_quota_minutes_premium():
    assert QUOTA_MINUTES[SubscriptionTier.premium] == 180


def test_quota_minutes_enterprise():
    assert QUOTA_MINUTES[SubscriptionTier.enterprise] is None


def test_invalid_tier_raises_validation_error():
    with pytest.raises(ValidationError):
        CompanyRegisterRequest(
            company_name="Test Co",
            admin_email="test@example.com",
            admin_password="s3cr3tPass",
            subscription_tier="gold",
        )
