import asyncio
import os

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.models.base import Base
import app.models.company  # noqa: F401
import app.models.user     # noqa: F401

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/workspace_test",
)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine, monkeypatch):
    from app.db.transaction import _transaction_depth

    TestingSessionLocal = sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with TestingSessionLocal() as test_session:
        import app.repositories.company_repo as co_mod
        import app.repositories.user_repo as us_mod

        monkeypatch.setattr(co_mod, "session", test_session)
        monkeypatch.setattr(us_mod, "session", test_session)

        # Make @Transactional join this "existing" transaction instead of
        # creating a new one — prevents commit/remove during tests
        token = _transaction_depth.set(1)

        yield test_session

        _transaction_depth.reset(token)
        await test_session.rollback()


@pytest.fixture
async def client(db_session):
    async with AsyncClient(app=app, base_url="http://test") as c:
        yield c
