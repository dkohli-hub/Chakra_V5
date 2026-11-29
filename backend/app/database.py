from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from .config import settings

# Render provides postgresql:// — rewrite to postgresql+asyncpg:// for async driver
_db_url = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
engine = create_async_engine(_db_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


# V38: six optional task columns. Add-only and IF NOT EXISTS, so this never
# changes or removes a row and does nothing once the columns exist.
_V38_COLUMNS = [
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS bucket_reason TEXT",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS bucket_by TEXT",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS bucket_at BIGINT",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS date_reason TEXT",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS source_url TEXT",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS task_code TEXT",
    # V41: the person a task is about (+ their looked-up Google contact card) and its location pin
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS contact_name TEXT",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS contact_card JSON",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS contact_card_for TEXT",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS contact_state TEXT",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS pin JSON",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS pin_ask TEXT",
    # V42: was the person picked from the title automatically, set/cleared by DK, already tried
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS contact_auto BOOLEAN",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS contact_manual BOOLEAN",
    "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS contact_tried BOOLEAN",
]


async def init_db():
    from sqlalchemy import text
    async with engine.begin() as conn:
        from . import models  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)
        for ddl in _V38_COLUMNS:
            await conn.execute(text(ddl))
