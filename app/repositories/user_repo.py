from abc import ABCMeta, abstractmethod
from typing import Optional
from uuid import UUID

from sqlalchemy import select

from app.db.session import session
from app.models.user import User, Role


class UserRepo:
    __metaclass__ = ABCMeta

    @abstractmethod
    async def get_by_email(self, email: str) -> Optional[User]:
        pass

    @abstractmethod
    async def create(
        self,
        company_id: UUID,
        email: str,
        password_hash: str,
        role: Role = Role.corporate_admin,
    ) -> User:
        pass


class UserPostgresRepo(UserRepo):
    async def get_by_email(self, email: str) -> Optional[User]:
        result = await session.execute(select(User).where(User.email == email))
        return result.scalars().first()

    async def create(
        self,
        company_id: UUID,
        email: str,
        password_hash: str,
        role: Role = Role.corporate_admin,
    ) -> User:
        user = User(
            company_id=company_id,
            email=email,
            password_hash=password_hash,
            role=role,
        )
        session.add(user)
        await session.flush()
        return user
