"""Full, disposable PostgreSQL/Redis/private MinIO acceptance test."""

import asyncio, os, secrets, time
from zipfile import ZipFile
from io import BytesIO
from pathlib import Path
import httpx
from apps.engine.provision import provision
from apps.engine.database import engine, session, many, one
from apps.engine.models import Signoff, Event, Job, Organization, Line, Mail, Project
from sqlalchemy import select
from backend.fixtures import sources, MAPPING
from backend.compiler import formulas, workbook

assert os.environ.get("APP_ENV") == "demo" and os.environ["S3_ENDPOINT"].startswith(
    "http://127.0.0.1:"
)
slug = "trial-" + secrets.token_hex(4)
pw = secrets.token_urlsafe(24)


async def setup():
    for role, s, n in [
        ("QA_ENGINEER", slug, "Civil Reviewer"),
        ("CLIENT_USER", slug, "Estimator"),
        ("CLIENT_USER", slug + "-other", "Second Client"),
        ("QA_ENGINEER", slug + "-other", "Second Reviewer"),
    ]:
        await provision(
            s, s, "America/Chicago", role, role.lower() + "@" + s + ".example", n, pw
        )
    await engine.dispose()


asyncio.run(setup())
if os.getenv("CM_BROWSER_AUTH"):
    f = Path(os.environ["CM_BROWSER_AUTH"])
    f.touch(mode=0o600, exist_ok=False)
    f.write_text(slug + "\n" + pw)


def login(role, other=False):
    c = httpx.Client(
        base_url=os.getenv("STACK_API", "http://127.0.0.1:8130"),
        timeout=90,
        trust_env=False,
    )
    s = slug + ("-other" if other else "")
    c.post(
        "/login",
        json=dict(
            account=role.lower() + "@" + s + ".example", organization=s, password=pw
        ),
    ).raise_for_status()
    return c


staff = login("QA_ENGINEER")
client = login("CLIENT_USER")
outsider = login("CLIENT_USER", True)
otherqa = login("QA_ENGINEER", True)
fx = sources()


def post(c, path, code=200, **kwargs):
    resp = c.post(path, json=kwargs)
    assert resp.status_code == code, (path, resp.status_code, resp.text[:250])
    return resp.json()


def upload(c, path, name, cat):
    raw = fx[name]
    grant = post(
        c, path + "/presign-upload", filename=name, size=len(raw), category=cat
    )
    assert "X-Amz-Signature=" in grant["url"] and "X-Amz-Expires=900" in grant["url"]
    httpx.put(
        grant["url"], content=raw, headers=grant["headers"], trust_env=False, timeout=30
    ).raise_for_status()
    return grant["file_id"]


tid = upload(staff, "/templates", "Bid Template.xlsx", "CLIENT_TEMPLATE")
assert post(staff, "/preview", file_id=tid)["sheets"]["Concrete"][11][4].startswith("=")
post(staff, "/templates", 422, file_id=tid, sheet="Concrete", mapping={"SOG_CY": "E12"})
template = post(staff, "/templates", file_id=tid, sheet="Concrete", mapping=MAPPING)[
    "id"
]
assert not outsider.get("/templates").json()
values = dict(
    title="Acceptance bid",
    gc="GC",
    location="Dallas",
    template=template,
    zone="CST",
    due="2099-01-01T12:00",
    expected_files=3,
)
post(outsider, "/projects", 404, **values)
pid = post(client, "/projects", **values)["id"]
path = "/projects/" + pid
assert outsider.get(path).status_code == 404 and otherqa.get(path).status_code == 404
post(
    client,
    path + "/files/presign-upload",
    422,
    filename="big.pdf",
    size=500 * 1024**2 + 1,
    category="DRAWINGS",
)
post(
    client,
    path + "/files/presign-upload",
    422,
    filename="bad.txt",
    size=23,
    category="DRAWINGS",
)
post(
    client,
    path + "/files/presign-upload",
    403,
    filename="plan.pdf",
    size=23,
    category="QA_MARKED_PDF",
)


def send(c, n, cat):
    fid = upload(c, path + "/files", n, cat)
    post(outsider, path + "/files/" + fid + "/confirm", 404)
    return post(c, path + "/files/" + fid + "/confirm")


for n, cat in [
    ("Drawings.pdf", "DRAWINGS"),
    ("Project Manual.pdf", "SPEC_BOOK"),
    ("Addendum 01.pdf", "ADDENDUM"),
]:
    send(client, n, cat)
print("Two-tenant login, formula guard, upload, size and ownership checks passed.")
for _ in range(75):
    d = staff.get(path).raise_for_status().json()
    if d["status"] == "AI_READY_FOR_QA" or d["error"]:
        break
    time.sleep(1)
assert d["status"] == "AI_READY_FOR_QA", d.get("error")
assert len(d["sheets"]) == 6 and len(d["risks"]) == 4 and len(d["schedules"]) == 3
assert "risks" not in client.get(path).json()
assert client.get(path + "/file/marked").status_code == 404


def act(verb, status=200, **kwargs):
    global d
    a = post(staff, path + "/action/" + verb, status, revision=d["revision"], **kwargs)
    if status == 200:
        d = a


grid = "S1.01 Grid A-B = 28'-0\""
post(
    staff,
    path + "/deliver",
    422,
    revision=d["revision"],
    checks=[True] * 8,
    calibration_reference_grid=grid,
)
for r in d["risks"]:
    act("risk", id=r["id"], decision="approved")
for i, s in enumerate(d["sheets"]):
    if s["type"] == "RASTER":
        s.update(scale='1/32" = 1\'-0"', number="S3.01", title="Pier details")
    act("sheet", index=i, **{**s, "calibrated": True})
for i, s in enumerate(d["schedules"]):
    act("schedule", index=i, **s)
send(staff, "Marked Plans.pdf", "QA_MARKED_PDF")
send(staff, "Bluebeam.csv", "BLUEBEAM_CSV")
d = staff.get(path).json()
act("upload", waste="0", lap="12")
assert d["roll"]["kpi"] == ["785.50", "1420.00", "24.85"], d["roll"]
act("compile", template=template)
for i in range(8):
    post(
        staff,
        path + "/deliver",
        422,
        revision=d["revision"],
        checks=[j != i for j in range(8)],
        calibration_reference_grid=grid,
    )
post(
    staff,
    path + "/deliver",
    422,
    revision=d["revision"],
    checks=[True] * 8,
    calibration_reference_grid="A-B = 2m",
)
post(
    client,
    path + "/deliver",
    403,
    revision=d["revision"],
    checks=[True] * 8,
    calibration_reference_grid=grid,
)
post(
    staff,
    path + "/deliver",
    revision=d["revision"],
    checks=[True] * 8,
    calibration_reference_grid=grid,
)
assert outsider.get(path + "/file/bundle").status_code == 404
resp = client.get(path + "/file/bundle")
assert resp.status_code == 307 and "X-Amz-Expires=600" in resp.headers["location"]
archive = ZipFile(
    BytesIO(
        httpx.get(resp.headers["location"], trust_env=False).raise_for_status().content
    )
)
assert len(archive.namelist()) == 3 and archive.testzip() is None
assert formulas(workbook(archive.read("02 Client Bid.xlsx"))) == formulas(
    workbook(fx["Bid Template.xlsx"])
)


async def persisted():
    async with session() as db:
        org = await db.scalar(select(Organization).filter_by(slug=slug))
    async with session(org.id) as db:
        assert (
            await one(db, Signoff, project_id=pid)
        ).qa_engineer_name_snapshot == "Civil Reviewer"
        assert len(await many(db, Job, project_id=pid)) == 5
        assert len(await many(db, Line, project_id=pid)) == 4
        assert len(await many(db, Mail)) >= 2
        assert await one(db, Event, project_id=pid, action="DELIVERED")
    await engine.dispose()


asyncio.run(persisted())
post(client, "/logout")
assert client.get("/projects").status_code == 401
print(
    "Celery, tenant-scoped signed downloads, named sign-off, Excel, audit trail and notification records passed."
)
