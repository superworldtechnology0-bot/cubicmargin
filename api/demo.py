"""Disposable Vercel demo. Never connect the public demo to hosted customer data."""

import asyncio
import os
import shutil
import tempfile
from pathlib import Path
from secrets import token_hex

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
enabled = (
    os.getenv("APP_ENV", "demo") == "demo"
    and not os.getenv("CM_API_URL")
    and os.getenv("CM_DEMO", "1") == "1"
)
if enabled:
    # A fresh directory per worker. Use an independent SQLite copy per browser.
    root = Path(tempfile.mkdtemp(prefix="cm-demo-"))
    os.environ.update(
        CM_DATA=str(root),
        DATABASE_URL=f"sqlite+aiosqlite:///{root}/starter.db",
        CM_DEMO="1",
        S3_BUCKET="",
        REDIS_URL="",
        RESEND_API_KEY="",
        CM_SESSION_KEY=token_hex(32),
    )
    from itsdangerous import BadSignature

    from backend.main import app as service
    from backend.main import tokens
    from backend.service import seed
    from backend.store import Base, engine, request_engine, session

    lock = asyncio.Lock()
    initialized = False

    async def starter():
        global initialized
        async with lock:
            if not initialized:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
                async with session() as db:
                    await seed(db)
                initialized = True

    class Sandbox:
        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope["type"] != "http":
                return await self.app(scope, receive, send)
            req = Request(scope, receive)
            path = req.query_params.get("route", "").lstrip("/")
            if path.split("/")[0] not in {
                "share",
                "accounts",
                "login",
                "logout",
                "me",
                "projects",
                "tools",
                "measure",
                "templates",
                "preview",
            }:
                return await JSONResponse({"detail": "Unknown route"}, 404)(
                    scope, receive, send
                )
            scope = dict(
                scope,
                path="/" + path,
                raw_path=("/" + path).encode(),
                root_path="",
                query_string=b"",
            )
            browser = req.cookies.get("cm_preview", "")
            if path == "share":
                from backend.release import decode_link

                try:
                    grant = (await req.json())["token"]
                    _, _, _, owner = decode_link(os.environ["CM_SESSION_KEY"], grant)
                    if not owner or not owner.isalnum():
                        raise ValueError()
                    browser = tokens.dumps({"workspace": owner})
                except (ValueError, KeyError, TypeError):
                    return await JSONResponse(
                        {"detail": "Link expired or revoked"}, 404
                    )(scope, receive, send)

                async def replay():
                    return {
                        "type": "http.request",
                        "body": await req.body(),
                        "more_body": False,
                    }

                receive = replay

            try:
                identity = tokens.loads(browser, max_age=43200)
                if not isinstance(identity, dict) or "workspace" not in identity:
                    raise BadSignature("Unknown workspace")
                key = identity["workspace"]
            except BadSignature:
                if path not in {"login", "accounts"}:
                    return await JSONResponse(
                        {"detail": "Please sign in to the temporary demo"}, 401
                    )(scope, receive, send)
                key = token_hex(20)
                browser = tokens.dumps({"workspace": key})

            async def private(message):
                if message["type"] == "http.response.start":
                    headers = message["headers"]
                    headers.append((b"cache-control", b"private, no-store"))
                    if path == "login":
                        headers.append(
                            (
                                b"set-cookie",
                                f"cm_preview={browser}; HttpOnly; Secure; Path=/; Max-Age=43200; SameSite=Lax".encode(),
                            )
                        )
                await send(message)

            if path in {"accounts", "login", "logout", "me"}:
                return await service(scope, receive, private)
            scope["cm_workspace"] = key
            await starter()
            dest = root / (key + ".db")
            if not dest.exists():
                shutil.copyfile(root / "starter.db", dest)
            db = create_async_engine(f"sqlite+aiosqlite:///{dest}", poolclass=NullPool)
            state = request_engine.set(db)
            try:
                await service(scope, receive, private)
            finally:
                request_engine.reset(state)
                await db.dispose()

    app.add_middleware(Sandbox)
