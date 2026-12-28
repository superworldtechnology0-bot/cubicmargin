import os, tempfile
from pathlib import Path
import pytest

_test = tempfile.TemporaryDirectory()
os.environ.update(
    APP_ENV="demo",
    CM_NORMALIZED="0",
    AI_PROVIDER="offline",
    CM_DEMO="1",
    CM_DATA=_test.name,
    DATABASE_URL="sqlite+aiosqlite:///" + str(Path(_test.name) / "test.db"),
    CM_PROVIDER="replay",
    S3_BUCKET="",
    REDIS_URL="",
    RESEND_API_KEY="",
)


@pytest.fixture(scope="session")
def client():
    from backend.main import app
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c
