"""Interactive organization and role provisioning. Passwords are read from a terminal."""

import argparse
import asyncio
import getpass
import re
from zoneinfo import ZoneInfo

from sqlalchemy import select

from .auth import ph
from .database import add, session
from .models import Organization, User


async def provision(slug, name, tz, role, email, full_name, password):
    ZoneInfo(tz)
    if (
        not re.fullmatch("[a-z0-9-]{1,90}", slug)
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        or not full_name.strip()
        or len(password) < 14
    ):
        raise ValueError("Check user identity and use at least 14 password characters")
    async with session() as db:
        org = await db.scalar(select(Organization).filter_by(slug=slug))
        if not org:
            org = Organization(name=name, slug=slug, us_timezone=tz)
            db.add(org)
            await db.commit()
        elif org.name != name:
            raise ValueError("Organization name does not match slug")
    async with session(org.id) as db:
        add(
            db,
            User,
            email=email.lower(),
            full_name=full_name,
            password_hash=ph.hash(password),
            role=role,
        )
        await db.commit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for k in ["slug", "name", "tz", "email", "full_name"]:
        p.add_argument("--" + k, required=True)
    p.add_argument(
        "--role", required=True, choices=["CLIENT_USER", "QA_ENGINEER", "ADMIN"]
    )
    args = p.parse_args()
    asyncio.run(provision(**vars(args), password=getpass.getpass("Account password: ")))
