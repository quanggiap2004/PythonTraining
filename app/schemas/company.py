from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, field_validator

from app.models.company import SubscriptionTier


class CompanyRegisterRequest(BaseModel):
    company_name: str
    admin_email: EmailStr
    admin_password: str
    subscription_tier: SubscriptionTier

    @field_validator("company_name")
    @classmethod
    def company_name_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("company_name must not be empty")
        if len(v) > 255:
            raise ValueError("company_name must be at most 255 characters")
        return v

    @field_validator("admin_password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("admin_password must be at least 8 characters")
        return v


class CompanyRegisterResponse(BaseModel):
    company_id: UUID
    company_name: str
    subscription_tier: SubscriptionTier
    admin_user_id: UUID
    admin_email: str
    created_at: datetime

    model_config = {"from_attributes": True}
