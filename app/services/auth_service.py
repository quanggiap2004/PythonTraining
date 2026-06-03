from fastapi import Depends, HTTPException

from app.core import security
from app.db.transaction import Transactional
from app.models.company import SubscriptionTier
from app.repositories.company_repo import CompanyRepo, CompanyPostgresRepo
from app.repositories.user_repo import UserRepo, UserPostgresRepo
from app.schemas.company import CompanyRegisterRequest, CompanyRegisterResponse

QUOTA_MINUTES: dict[SubscriptionTier, int | None] = {
    SubscriptionTier.basic: 120,
    SubscriptionTier.premium: 180,
    SubscriptionTier.enterprise: None,
}


class AuthService:
    def __init__(
        self,
        company_repo: CompanyRepo = Depends(CompanyPostgresRepo),
        user_repo: UserRepo = Depends(UserPostgresRepo),
    ):
        self.company_repo = company_repo
        self.user_repo = user_repo

    @Transactional()
    async def register_company(
        self, request: CompanyRegisterRequest
    ) -> CompanyRegisterResponse:
        if await self.company_repo.get_by_name(request.company_name):
            raise HTTPException(status_code=409, detail="A company with this name already exists.")

        if await self.user_repo.get_by_email(request.admin_email):
            raise HTTPException(status_code=409, detail="An account with this email address already exists.")

        password_hash = security.hash_password(request.admin_password)
        company = await self.company_repo.create(request.company_name, request.subscription_tier)
        user = await self.user_repo.create(company.id, request.admin_email, password_hash)

        return CompanyRegisterResponse(
            company_id=company.id,
            company_name=company.name,
            subscription_tier=company.subscription_tier,
            admin_user_id=user.id,
            admin_email=user.email,
            created_at=company.created_at,
        )
