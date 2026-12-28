"""Stable ASGI entrypoint for local development and hosted services."""

import os

if os.getenv("APP_ENV", "demo") == "demo" and os.getenv("CM_NORMALIZED") != "1":
    from .demo import app, tokens
else:
    from apps.engine.main import app
