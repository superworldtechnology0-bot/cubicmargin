import asyncio
from alembic import context
from backend.store import Base, engine, URL


def run(connection=None):
    opts = dict(connection=connection, target_metadata=Base.metadata)
    if not connection:
        opts.update(url=URL, literal_binds=True)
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
