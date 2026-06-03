import asyncio

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_scoped_session
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL)
async_session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# One session per asyncio task — automatically scoped per HTTP request
session: AsyncSession = async_scoped_session(async_session_factory, scopefunc=asyncio.current_task)
