"""Isolated, disposable training workspaces. Never enabled for a production API."""

import asyncio
import hashlib
import json
import os
import re
import tempfile
import time
from base64 import b64decode, b64encode
from io import BytesIO
from pathlib import Path
from secrets import token_hex
from zipfile import ZIP_DEFLATED, ZipFile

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
    from vercel.cache import RuntimeCache, RuntimeCacheError

    from backend.main import app as service
    from backend.service import seed
    from backend.store import Base, engine, request_engine, request_root, session

    # Vercel can route successive requests to different workers. The browser
    # holds a random HttpOnly capability. Its digest is only a lookup key.
    cache = RuntimeCache(namespace="cm-demo-v2", strict=bool(os.getenv("VERCEL")))
    ttl = 12 * 3600
    # Leave room for the base64 expansion and JSON inside the 2 MB item limit.
    chunk = 1_450_000
    lock = asyncio.Lock()
    template: bytes | None = None

    def pack(folder):
        out = BytesIO()
        with ZipFile(out, "w", compression=ZIP_DEFLATED, compresslevel=2) as z:
            # The sample bid and newly imported bids often share large files.
            # Keep a single copy per workspace, with distinct object IDs on restore.
            seen = {}
            aliases = {}
            z.write(folder / "starter.db", "starter.db")
            for f in folder.iterdir():
                if not re.fullmatch(r"[a-f0-9]{32}", f.name):
                    continue
                with f.open("rb") as source:
                    digest = hashlib.file_digest(source, "sha256").digest()
                if digest in seen:
                    aliases[f.name] = seen[digest]
                else:
                    seen[digest] = f.name
                    z.write(f, f.name)
            if aliases:
                z.writestr("aliases.json", json.dumps(aliases))
        return out.getvalue()

    async def starter():
        global template
        async with lock:
            if template is None:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
                async with session() as db:
                    await seed(db)
                template = pack(root)
            return template

    def persist(owner, secret, raw, version):
        # A normal Apex session fits in one cache item. Publish data and
        # version atomically so a follow-up read never waits on a second key.
        if len(raw) <= chunk:
            cache.set(
                owner,
                {
                    "secret": secret,
                    "version": version,
                    "archive": b64encode(raw).decode(),
                },
                {"ttl": ttl},
            )
            return
        parts = []
        for pos in range(0, len(raw), chunk):
            part = raw[pos : pos + chunk]
            key = token_hex(24)
            cache.set(key, b64encode(part).decode(), {"ttl": ttl})
            parts.append(key)
        cache.set(
            owner, {"secret": secret, "parts": parts, "version": version}, {"ttl": ttl}
        )

    def restore(manifest, folder):
        buf = BytesIO()
        if "archive" in manifest:
            buf.write(b64decode(manifest["archive"]))
        for key in manifest.get("parts", []):
            part = cache.get(key)
            for delay in (0.08, 0.2, 0.45, 0.8):
                if isinstance(part, str):
                    break
                time.sleep(delay)
                part = cache.get(key)
            if not isinstance(part, str):
                return False
            buf.write(b64decode(part))
        with ZipFile(buf) as z:
            aliases = {}
            for name in z.namelist():
                if name == "aliases.json":
                    aliases = json.loads(z.read(name))
                    continue
                if not re.fullmatch(r"starter\.db|[a-f0-9]{32}", name):
                    return False
                (folder / name).write_bytes(z.read(name))
            for name, target in aliases.items():
                if not all(
                    re.fullmatch(r"[a-f0-9]{32}", key) for key in (name, target)
                ):
                    return False
                if target not in z.NameToInfo or name in z.NameToInfo:
                    return False
                (folder / name).write_bytes((folder / target).read_bytes())
        return True

    class Sandbox:
        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope["type"] != "http":
                return await self.app(scope, receive, send)
            try:
                await self.process(scope, receive, send)
            except RuntimeCacheError:
                await JSONResponse(
                    {
                        "detail": "Training workspace temporarily unavailable. Try again."
                    },
                    503,
                )(scope, receive, send)

        async def process(self, scope, receive, send):
            req = Request(scope, receive)
            path = req.query_params.get("route", "").lstrip("/")
            if path.split("/")[0] not in {
                "share",
                "shadow",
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
            if path in {"accounts", "logout", "tools/slab-change"}:
                return await service(scope, receive, send)
            browser = req.cookies.get("cm_preview", "")
            owner = hashlib.sha256(browser.encode()).hexdigest() if browser else ""
            if path == "share":
                try:
                    token = (await req.json())["token"]
                    owner = token.split("~", 1)[0] if isinstance(token, str) else ""
                except (ValueError, KeyError, TypeError):
                    owner = ""

                async def replay():
                    return {
                        "type": "http.request",
                        "body": await req.body(),
                        "more_body": False,
                    }

                receive = replay
            manifest = (
                await asyncio.to_thread(cache.get, owner)
                if re.fullmatch(r"[a-f0-9]{64}", owner)
                else None
            )
            if owner and re.fullmatch(r"[a-f0-9]{64}", owner) and not manifest:
                # One worker may see a cache miss just after a login or grant.
                for delay in (0.12, 0.3, 0.6):
                    await asyncio.sleep(delay)
                    manifest = await asyncio.to_thread(cache.get, owner)
                    if manifest:
                        break
            # A request following a successful save must never restore an
            # earlier copy while a regional cache write is propagating.
            cursor = req.cookies.get("cm_version", "")
            if path != "share" and re.fullmatch(r"[0-9]{1,12}", cursor) and manifest:
                for delay in (0.08, 0.2, 0.45, 0.8):
                    if manifest.get("version", 0) >= int(cursor):
                        break
                    await asyncio.sleep(delay)
                    manifest = await asyncio.to_thread(cache.get, owner) or manifest
                if manifest.get("version", 0) < int(cursor):
                    return await JSONResponse(
                        {
                            "detail": "Waiting for the latest saved review. Please retry."
                        },
                        503,
                    )(scope, receive, send)
            if not manifest and path in {"login", "shadow/submit"}:
                browser = token_hex(32)
                owner = hashlib.sha256(browser.encode()).hexdigest()
                secret = token_hex(32)
            elif not isinstance(manifest, dict):
                if path in {"share", "shadow/status"}:
                    return await JSONResponse(
                        {"detail": "Link expired or revoked"}, 404
                    )(scope, receive, send)
                return await JSONResponse(
                    {"detail": "Please sign in to the temporary demo"}, 401
                )(scope, receive, send)
            else:
                secret = manifest["secret"]
            scope.update(cm_workspace=owner, cm_signing_key=secret)
            messages = []

            async def publish(raw):
                version = manifest.get("version", 0) + 1 if manifest else 1
                await asyncio.to_thread(persist, owner, secret, raw, version)
                messages[0]["headers"].append(
                    (
                        b"set-cookie",
                        f"cm_version={version}; HttpOnly; Secure; Path=/; Max-Age={ttl}; SameSite=Lax".encode(),
                    )
                )

            async def collect(message):
                if message["type"] == "http.response.start":
                    message["headers"].append((b"cache-control", b"private, no-store"))
                    if path in {"login", "shadow/submit"} and message["status"] == 200:
                        message["headers"].append(
                            (
                                b"set-cookie",
                                f"cm_preview={browser}; HttpOnly; Secure; Path=/; Max-Age={ttl}; SameSite=Lax".encode(),
                            )
                        )
                messages.append(message)

            if path in {"login", "me", "measure", "tools"}:
                await service(scope, receive, collect)
                if not manifest and messages[0]["status"] == 200:
                    await publish(await starter())
            else:
                with tempfile.TemporaryDirectory() as scratch:
                    folder = Path(scratch)
                    if not manifest:
                        initial = await starter()
                        manifest = {
                            "archive": b64encode(initial).decode(),
                            "version": 0,
                        }
                    if not await asyncio.to_thread(restore, manifest, folder):
                        return await JSONResponse(
                            {
                                "detail": "Temporary workspace expired. Start a new demo."
                            },
                            410,
                        )(scope, receive, send)
                    db = create_async_engine(
                        f"sqlite+aiosqlite:///{folder}/starter.db", poolclass=NullPool
                    )
                    state = request_engine.set(db)
                    files = request_root.set(folder)
                    try:
                        # Finish background indexing before publishing a project ID.
                        await service(scope, receive, collect)
                    finally:
                        request_root.reset(files)
                        request_engine.reset(state)
                        await db.dispose()
                    if (
                        req.method == "POST"
                        and path not in {"share", "shadow/status"}
                        and path != "preview"
                        and not path.endswith("/dry-run")
                        and messages[0]["status"] < 300
                    ):
                        raw = await asyncio.to_thread(pack, folder)
                        if len(raw) > 16 * 1024 * 1024:
                            return await JSONResponse(
                                {
                                    "detail": "Training workspace full. Use the Apex sample in a new private window."
                                },
                                413,
                            )(scope, receive, send)
                        await publish(raw)
            for message in messages:
                await send(message)

    app.add_middleware(Sandbox)
