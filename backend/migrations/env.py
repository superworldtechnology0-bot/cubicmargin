import asyncio
import os

from alembic import context

from apps.engine.config import postgres
from apps.engine.models import Base

db_url = os.environ.get("DATABASE_URL_UNPOOLED")
if not db_url:
    if os.getenv("APP_ENV") == "production":
        raise RuntimeError("DATABASE_URL_UNPOOLED required for migrations")
    db_url = os.environ["DATABASE_URL"]
engine = postgres(db_url)


def run(connection=None):
    opts = dict(connection=connection, target_metadata=Base.metadata)
    if not connection:
        opts.update(url=engine.url, literal_binds=True)
    context.configure(**opts)
    with context.begin_transaction():
        context.run_migrations()


async def online():
    async with engine.connect() as conn:
        await conn.run_sync(run)
    await engine.dispose()


if context.is_offline_mode():
    run()
else:
    asyncio.run(online())
