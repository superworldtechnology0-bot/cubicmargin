"""Create a disposable normalized local customer and mapped Excel template."""

import asyncio
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


async def seed():
    if (
        os.environ.get("APP_ENV") != "demo"
        or os.environ.get("AI_PROVIDER") != "offline"
        or os.environ.get("CM_NORMALIZED") != "1"
    ):
        raise SystemExit("Use the offline Compose stack only")
    from sqlalchemy import select

    from apps.engine import storage
    from apps.engine.database import add, engine, session
    from apps.engine.models import Organization, Template
    from apps.engine.provision import provision
    from backend.fixtures import MAPPING, template

    slug = "apex-" + secrets.token_hex(4)
    password = secrets.token_urlsafe(20)
    async with session() as db:
        op = await db.scalar(select(Organization).filter_by(slug="cubicmargin"))
    if not op:
        await provision(
            "cubicmargin",
            "CubicMargin",
            "America/Chicago",
            "ADMIN",
            "ops@example.test",
            "Local Operations",
            secrets.token_urlsafe(24),
        )
    for role, label in [
        ("CLIENT_USER", "Estimator"),
        ("QA_ENGINEER", "Civil Reviewer"),
    ]:
        await provision(
            slug,
            "Apex Concrete",
            "America/Chicago",
            role,
            role.lower() + "@" + slug + ".example",
            label,
            password,
        )
    async with session() as db:
        org = await db.scalar(select(Organization).filter_by(slug=slug))
    async with session(org.id) as db:
        key = storage.put(org.id, "templates", template(), "xlsx")
        add(
            db,
            Template,
            name="Concrete Bid",
            r2_file_key=key,
            mapping_config_json=dict(sheet="Concrete", mapping=MAPPING),
        )
        await db.commit()
    await engine.dispose()
    print(
        f"Disposable local training organization {slug}\nclient_user@{slug}.example\nqa_engineer@{slug}.example\nLocal training password {password}"
    )


if __name__ == "__main__":
    asyncio.run(seed())
