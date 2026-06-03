import uuid
import enum
from datetime import datetime

from sqlalchemy import Column, String, Enum, DateTime
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class SubscriptionTier(str, enum.Enum):
    basic = "basic"
    premium = "premium"
    enterprise = "enterprise"


class Company(Base):
    __tablename__ = "companies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    subscription_tier = Column(Enum(SubscriptionTier, name="subscriptiontier"), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
