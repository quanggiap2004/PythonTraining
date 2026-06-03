import uuid
import enum
from datetime import datetime

from sqlalchemy import Column, String, Enum, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Role(str, enum.Enum):
    corporate_admin = "corporate_admin"
    member = "member"
    platform_admin = "platform_admin"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False)
    email = Column(String(320), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(Role, name="role"), nullable=False, default=Role.corporate_admin)
    is_temp_password = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
