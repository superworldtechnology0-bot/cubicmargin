import os
import secrets
from datetime import timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from redis.asyncio import Redis
from sqlalchemy import select

from .database import MODE, one, session
from .models import Organization, User, now

routes = APIRouter()
key = os.environ["CM_SESSION_KEY"]
redis = Redis.from_url(os.environ["REDIS_URL"], socket_timeout=4)
ph = PasswordHasher()
dummy = ph.hash(secrets.token_hex(32))
issuer = "cubicmargin-engine"
aud = "cubicmargin-web"


class Credentials(BaseModel):
    account: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=512)
    organization: str = Field(min_length=1, max_length=90, pattern="^[a-z0-9-]+$")


async def throttle(name, count, window):
    async with redis.pipeline() as pipe:
        n, _ = await pipe.incr(name).expire(name, window, nx=True).execute()
    if n > count:
        raise HTTPException(429, "Try again later")


def person(u, org):
    return dict(
        name=u.full_name, org=org.name, role=u.role, organization_id=org.id, direct=True
    )


def decode(req):
    raw = req.cookies.get("cm") or req.headers.get("authorization", "").removeprefix(
        "Bearer "
    )
    try:
        data = jwt.decode(
            raw,
            key,
            algorithms=["HS256"],
            audience=aud,
            issuer=issuer,
            options={"require": ["sub", "exp", "iat", "org", "jti"]},
        )
        return str(UUID(data["org"])), str(UUID(data["sub"])), data["jti"]
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise HTTPException(401, "Please sign in")


async def auth(req: Request):
    org, uid, jti = decode(req)
    if await redis.get("cm:session:" + jti) != uid.encode():
        raise HTTPException(401, "Session ended")
    async with session(org) as db:
        u = await one(db, User, id=uid, is_active=True)
        if not u:
            raise HTTPException(401, "Please sign in")
        yield db, u, await one(db, Organization)


async def staff(ctx=Depends(auth)):
    if ctx[1].role == "CLIENT_USER":
        raise HTTPException(403, "QA access required")
    return ctx


@routes.get("/accounts")
def accounts():
    return dict(demo=False, organization=True, choices={})


@routes.post("/auth/login")
@routes.post("/login")
async def login(b: Credentials, r: Response, req: Request):
    await throttle(
        "cm:login:edge:" + (req.client.host if req.client else "edge"), 120, 60
    )
    await throttle(
        "cm:login:" + b.organization + ":" + b.account.strip().lower(), 10, 900
    )
    async with session() as db:
        org = await db.scalar(select(Organization).filter_by(slug=b.organization))
    u = None
    if org:
        async with session(org.id) as db:
            u = await one(db, User, email=b.account.strip().lower(), is_active=True)
    from asyncio import to_thread

    try:
        valid: bool = await to_thread(
            ph.verify, u.password_hash if u else dummy, b.password
        )
    except VerificationError:
        valid = False
    if not u or not valid:
        raise HTTPException(401, "Invalid sign-in details")
    jti = secrets.token_urlsafe(30)
    token = jwt.encode(
        dict(
            iss=issuer,
            aud=aud,
            sub=u.id,
            org=org.id,
            iat=now(),
            exp=now() + timedelta(hours=8),
            jti=jti,
        ),
        key,
        algorithm="HS256",
    )
    await redis.setex("cm:session:" + jti, 28800, u.id)
    r.set_cookie(
        "cm",
        token,
        max_age=28800,
        httponly=True,
        samesite="lax",
        secure=MODE == "production",
        path="/",
    )
    return person(u, org)


@routes.post("/logout")
async def logout(req: Request, r: Response):
    try:
        await redis.delete("cm:session:" + decode(req)[2])
    except HTTPException:
        pass
    r.delete_cookie("cm")
    return {}


@routes.get("/me")
def me(ctx=Depends(auth)):
    return person(ctx[1], ctx[2])
