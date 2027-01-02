"""Exercise anonymous isolated intake against a disposable local engine and MinIO."""

import asyncio
import os
import secrets

import httpx
from sqlalchemy import select

from apps.engine.database import engine, many, session
from apps.engine.models import Mail, Organization, Project, ProjectFile
from apps.engine.provision import provision
from backend.fixtures import sources

assert os.environ["APP_ENV"] == "demo" and os.environ["S3_ENDPOINT"].startswith(
    "http://127.0.0.1:"
)
c = httpx.Client(
    base_url=os.getenv("STACK_API", "http://127.0.0.1:8130"),
    trust_env=False,
    timeout=90,
)
fx = sources()
docs = {
    "DRAWINGS": "Drawings.pdf",
    "SPEC_BOOK": "Project Manual.pdf",
    "ADDENDUM": "Addendum 01.pdf",
    "CLIENT_TEMPLATE": "Bid Template.xlsx",
}
user = secrets.token_hex(8)
email = user + "@example.test"
contact = dict(
    name="Example",
    role="Chief estimator",
    company="Test",
    email=email,
    bids="5–10",
    project="Warehouse",
    zone="CST",
    due="2099-01-01T09:00",
    sitework=True,
    nda=True,
)
manifest = [
    dict(filename=name, size=len(fx[name]), category=cat) for cat, name in docs.items()
]


def submit(path, **data):
    return c.post(path, json=data).raise_for_status().json()


assert (
    c.post(
        "/shadow/prepare", json=dict(contact=contact | dict(nda=False), files=manifest)
    ).status_code
    == 422
)
g = submit("/shadow/prepare", contact=contact, files=manifest)
for grant, name in zip(g["grants"], docs.values(), strict=True):
    httpx.put(
        grant["url"], content=fx[name], headers=grant["headers"], trust_env=False
    ).raise_for_status()
receipt = submit("/shadow/confirm", token=g["token"])
pid = receipt["id"]
assert c.post("/shadow/confirm", json=dict(token=g["token"])).status_code == 404
assert receipt["awaiting_nda"] and receipt["status"] == "INTAKE"
assert (
    c.post("/shadow/status", json=dict(token="x" + receipt["token"])).status_code == 404
)
assert submit("/shadow/status", token=receipt["token"])["id"] == pid
assert c.get("/projects/" + pid).status_code == 401

password = secrets.token_urlsafe(24)


async def verify():
    async with session() as db:
        slugs = (
            await db.scalars(
                select(Organization.slug).where(Organization.slug.like("audit-%"))
            )
        ).all()
    for slug in slugs:
        async with session(slug[6:]) as db:
            if not await many(db, Project, id=pid):
                continue
            files = await many(db, ProjectFile, project_id=pid)
            assert len(files) == 3 and all(
                f.sha256_hash and f.upload_status == "UPLOADED" for f in files
            )
            messages = await many(db, Mail)
            assert any(
                m.recipient == email and receipt["token"] in m.link for m in messages
            )
            assert any(m.recipient != email for m in messages)
        await provision(
            slug,
            "Test",
            "America/Chicago",
            "QA_ENGINEER",
            "qa-" + email,
            "Example Reviewer",
            password,
        )
        await provision(
            "test-" + user,
            "Other",
            "America/Chicago",
            "QA_ENGINEER",
            "other-" + email,
            "Other Reviewer",
            password,
        )
        await engine.dispose()
        return slug, files[0].id
    raise AssertionError("Isolated project missing")


slug, file_id = asyncio.run(verify())
path = "/projects/" + pid
submit(
    "/login",
    account="other-" + email,
    organization="test-" + user,
    password=password,
)
assert c.get(path).status_code == 404
submit("/login", account="qa-" + email, organization=slug, password=password)
detail = c.get(path).raise_for_status().json()
assert (
    c.post(path + "/dry-run", json={"template": detail["template"]}).status_code == 403
)
assert detail["awaiting_nda"] and c.get(path + "/file/" + file_id).status_code == 403
assert (
    c.post(
        path + "/action/confirm-nda", json={"revision": detail["revision"]}
    ).status_code
    == 409
)
submit(path + "/action/confirm-nda", revision=detail["revision"], signed=True)
assert not submit("/shadow/status", token=receipt["token"])["awaiting_nda"]
print(
    "Shadow intake passed with direct uploads, mail outbox, tenant isolation, tracking and NDA lock."
)
