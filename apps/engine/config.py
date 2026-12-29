"""Validate the same configuration before starting either process."""

import os
import re
import ssl
from decimal import Decimal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.ext.asyncio import create_async_engine


def validate(env=None):
    e = os.environ if env is None else env
    mode = e.get("APP_ENV", "demo")
    if mode not in {"demo", "production", "test"}:
        raise RuntimeError("APP_ENV must be production, demo or test")
    provider = e.get("AI_PROVIDER", "offline")
    if provider not in {"gemini", "anthropic", "openai", "offline"}:
        raise RuntimeError("Unsupported AI_PROVIDER")
    if mode == "production" and provider == "offline":
        raise RuntimeError("Production requires live AI_PROVIDER")
    required = [
        "DATABASE_URL",
        "REDIS_URL",
        "CM_SESSION_KEY",
        "S3_ENDPOINT",
        "S3_BUCKET",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
    ]
    if mode == "production":
        required += [
            "DATABASE_URL_UNPOOLED",
            "RESEND_API_KEY",
            "CM_FROM",
            "CM_NOTIFY",
            "WEB_ORIGIN",
            "ALLOWED_ORIGINS",
            "CM_SCRATCH",
        ]
    if provider != "offline":
        required += [
            "AI_MODEL",
            "AI_API_KEY",
            "AI_INPUT_USD_PER_MILLION",
            "AI_OUTPUT_USD_PER_MILLION",
        ]
    missing = [k for k in required if not e.get(k, "").strip()]
    if missing:
        raise RuntimeError("Missing configuration: " + ", ".join(missing))
    if len(e["CM_SESSION_KEY"]) < 32:
        raise RuntimeError("CM_SESSION_KEY requires at least 32 random bytes")
    for uri in ["DATABASE_URL", "DATABASE_URL_UNPOOLED"]:
        u = urlsplit(e.get(uri, e["DATABASE_URL"]))
        if (
            u.scheme not in {"postgresql", "postgresql+asyncpg"}
            or not u.hostname
            or not u.path.strip("/")
            or (mode == "production" and not u.password)
        ):
            raise RuntimeError("Invalid PostgreSQL " + uri)
    if not e["REDIS_URL"].startswith(("redis://", "rediss://")):
        raise RuntimeError("Invalid Redis URL")
    if mode == "production":
        origins = [item.strip() for item in e["ALLOWED_ORIGINS"].split(",")]
        if e["WEB_ORIGIN"] not in origins or any(
            not re.fullmatch(r"https://[a-z0-9.-]+(?::[0-9]+)?", domain)
            for domain in origins
        ):
            raise RuntimeError("Use exact HTTPS origins including WEB_ORIGIN")
        scratch = os.path.realpath(e["CM_SCRATCH"])
        if (
            not os.path.isdir(scratch)
            or not os.access(scratch, os.W_OK)
            or scratch.startswith("/tmp")
        ):
            raise RuntimeError("Use a dedicated writable scratch mount")
        if not e["WEB_ORIGIN"].startswith("https://") or not e[
            "S3_ENDPOINT"
        ].startswith("https://"):
            raise RuntimeError("HTTPS origins required")
        if not urlsplit(e["S3_ENDPOINT"]).hostname.endswith(
            ".r2.cloudflarestorage.com"
        ):
            raise RuntimeError("Production needs an R2 endpoint")
        if e.get("CM_DEMO") == "1":
            raise RuntimeError("Demo access forbidden in production")
    if provider != "offline":
        if e.get("CM_ZDR_CONFIRMED") != "yes":
            raise RuntimeError("Provider retention terms must be verified")
        for k in ("AI_INPUT_USD_PER_MILLION", "AI_OUTPUT_USD_PER_MILLION"):
            n = Decimal(e[k])
            if not n.is_finite() or n <= 0:
                raise RuntimeError("Supply the contracted model rates")
    return mode


def postgres(url):
    u = urlsplit(url)
    query = dict(parse_qsl(u.query))
    tls = query.pop("sslmode", query.pop("ssl", ""))
    query.pop("channel_binding", None)
    args = {}
    if os.getenv("APP_ENV") == "production" or tls in (
        "require",
        "verify-ca",
        "verify-full",
    ):
        args["ssl"] = ssl.create_default_context()
    return create_async_engine(
        urlunsplit(("postgresql+asyncpg", u.netloc, u.path, urlencode(query), "")),
        connect_args=args,
        pool_pre_ping=True,
        pool_recycle=300,
    )
