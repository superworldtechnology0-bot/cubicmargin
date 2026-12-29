"""Provision one real account. Duplicate emails never reset or change an identity."""

import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


async def seed(args):
    from sqlalchemy import select

    from apps.engine.database import engine, one, session
    from apps.engine.models import Organization, User
    from apps.engine.provision import provision

    if os.environ.get("APP_ENV") != "production":
        raise SystemExit(
            "Production only. For local accounts use python -m apps.engine.provision"
        )
    slug = args.slug or os.getenv("CM_OPERATIONS_ORG", "cubicmargin")
    name = args.name or "CubicMargin"
    email = (args.email or input("Account email: ")).strip().lower()
    try:
        async with session() as db:
            org = await db.scalar(select(Organization).filter_by(slug=slug))
        if org:
            async with session(org.id) as db:
                previous = await one(db, User, email=email)
                if previous:
                    if (
                        previous.role != args.role
                        or org.name != name
                        or not previous.is_active
                    ):
                        raise SystemExit("Account or organization mismatch")
                    print("Account already provisioned")
                    return
        full_name = args.full_name or input("Full name: ")
        password = getpass.getpass("Account password (14+ characters): ")
        if password != getpass.getpass("Repeat password: "):
            raise SystemExit("Passwords differ")
        await provision(slug, name, args.tz, args.role, email, full_name, password)
        print("Account created")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--role", choices=["ADMIN", "CLIENT_USER", "QA_ENGINEER"], default="ADMIN"
    )
    parser.add_argument("--slug")
    parser.add_argument("--name")
    parser.add_argument("--email")
    parser.add_argument("--full-name")
    parser.add_argument("--tz", default="America/Chicago")
    args = parser.parse_args()
    if args.role != "ADMIN" and (not args.slug or not args.name):
        parser.error("Customer accounts need --slug and --name")
    asyncio.run(seed(args))
