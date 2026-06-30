import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://ir_user:change_me@postgres:5432/image_restoration")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def init_db():
    """Создаёт все таблицы при первом запуске (для MVP, потом заменить на Alembic)."""
    from app.models.db import User, ImageTask  # noqa: F401 — нужны для Base.metadata
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db():
    """Dependency для FastAPI — даёт сессию БД в роутер."""
    async with AsyncSessionLocal() as session:
        yield session
