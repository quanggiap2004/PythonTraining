from abc import ABCMeta, abstractmethod
from typing import Optional

from sqlalchemy import func, select

from app.db.session import session
from app.models.company import Company, SubscriptionTier


class CompanyRepo:
    __metaclass__ = ABCMeta

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Company]:
        pass

    @abstractmethod
    async def create(self, name: str, tier: SubscriptionTier) -> Company:
        pass


class CompanyPostgresRepo(CompanyRepo):
    async def get_by_name(self, name: str) -> Optional[Company]:
        result = await session.execute(
            select(Company).where(func.lower(Company.name) == name.lower())
        )
        return result.scalars().first()

    async def create(self, name: str, tier: SubscriptionTier) -> Company:
        company = Company(name=name, subscription_tier=tier)
        session.add(company)
        await session.flush()
        return company
