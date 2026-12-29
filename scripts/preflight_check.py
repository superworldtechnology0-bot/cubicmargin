"""Read-only readiness checks. Never print credentials, endpoints or signed URLs."""

import argparse
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


async def check(local):
    from apps.engine.config import validate

    mode = validate()
    if mode != ("demo" if local else "production"):
        raise RuntimeError("Environment mismatch")
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    from sqlalchemy import text

    from apps.engine import storage
    from apps.engine.database import engine
    from apps.engine.main import app, lifespan

    revision = ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()
    async with lifespan(app):
        async with engine.connect() as conn:
            if (
                await conn.scalar(text("SELECT version_num FROM alembic_version"))
                != revision
            ):
                raise RuntimeError("Migrate first")
            if (
                await conn.scalar(
                    text(
                        """SELECT count(*) FROM pg_class WHERE relnamespace='public'::regnamespace AND relname IN ('users','projects','project_files','risk_log_items','qa_signoffs') AND relrowsecurity AND relforcerowsecurity"""
                    )
                )
                != 5
            ):
                raise RuntimeError("Tenant policies missing")
        print(f"PASS {mode} schema {revision}, tenant policies, Redis, object store")
        if not local:
            import httpx

            from apps.engine.worker import queue

            origin = os.environ["WEB_ORIGIN"]
            # Check browser preflight against a nonexistent synthetic key on this bucket.
            endpoint = (
                os.environ["S3_ENDPOINT"].rstrip("/")
                + "/"
                + storage.bucket()
                + "/cm-readiness"
            )
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.options(
                    endpoint,
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": "PUT",
                        "Access-Control-Request-Headers": "content-type",
                    },
                )
                if (
                    not r.is_success
                    or r.headers.get("access-control-allow-origin") != origin
                ):
                    raise RuntimeError("R2 CORS check failed")
                if not (
                    await client.get("https://api.cubicmargin.com/health/ready")
                ).is_success:
                    raise RuntimeError("API domain unavailable")
            if not queue.control.ping(timeout=5):
                raise RuntimeError("No worker reply")
            print("PASS upload origin, public API readiness and worker ping")
    print(
        "Use a controlled trial to verify provider retention, model extraction, email delivery and backup restoration."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--local", action="store_true", help="Run against the normalized demo"
    )
    try:
        asyncio.run(check(parser.parse_args().local))
    except Exception as ex:
        print(
            "FAIL",
            type(ex).__name__,
            str(ex) if type(ex) is RuntimeError else "Check service configuration",
            file=sys.stderr,
        )
        sys.exit(1)
