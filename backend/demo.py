import hmac
import json
import os
import secrets

if os.getenv("APP_ENV", "demo") != "demo":
    raise RuntimeError("The fixture API is restricted to demo mode")
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

import fitz
import httpx
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import JSONResponse
from itsdangerous import BadSignature, URLSafeTimedSerializer
from pydantic import BaseModel, Field
from sqlalchemy.orm.exc import StaleDataError

from apps.engine.bluebeam import rollup
from apps.engine.imperial import UNITS, measure
from apps.engine.slab_change import compare as compare_slab

from . import release as rel
from . import shadow
from .compiler import preview, workbook
from .service import (
    CHECKS,
    FILES,
    compile_bid,
    deliver,
    index_project,
    invalidate,
    make_template,
    parse_risk,
    run_index,
    seed,
)
from .store import Base, Record, engine, get, items, put, record, session

DEMO = os.getenv("CM_DEMO", "1") == "1"
PEOPLE = {
    "client": ("CLIENT_USER", "Avery Reed", "Lone Star Concrete"),
    "north": ("CLIENT_USER", "Reese Lee", "Northline Concrete"),
    "engineer": ("QA_ENGINEER", "Morgan Ellis", "CubicMargin"),
    "admin": ("ADMIN", "Jordan Kim", "CubicMargin"),
}
TZ = {
    "EST": "America/New_York",
    "CST": "America/Chicago",
    "MST": "America/Denver",
    "PST": "America/Los_Angeles",
}
SECRET = os.environ.get("CM_SESSION_KEY") or (secrets.token_hex(32) if DEMO else "")
if len(SECRET) < 32:
    raise RuntimeError(
        "Set CM_SESSION_KEY to a random secret of at least 32 characters"
    )
tokens = URLSafeTimedSerializer(SECRET, salt="cm-session")


@asynccontextmanager
async def lifespan(app):
    if DEMO:
        async with engine.begin() as con:
            await con.run_sync(Base.metadata.create_all)
        async with session() as db:
            await seed(db)
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.post("/tools/slab-change")(compare_slab)


@app.exception_handler(ValueError)
async def invalid(req, e):
    return JSONResponse({"detail": str(e)[:320]}, 422)


@app.exception_handler(StaleDataError)
async def stale(req, e):
    return JSONResponse({"detail": "Project changed. Reload to review."}, 409)


async def database():
    async with session() as db:
        yield db


def account(name):
    role, person, org = PEOPLE[name]
    return dict(role=role, name=person, org=org)


def signer(req):
    key = req.scope.get("cm_signing_key")
    return URLSafeTimedSerializer(key, salt="cm-session") if key else tokens


def user(req: Request):
    try:
        return account(signer(req).loads(req.cookies.get("cm", ""), max_age=43200))
    except (KeyError, TypeError, BadSignature):
        raise HTTPException(401, "Please sign in")


def staff(u=Depends(user)):
    if u["role"] == "CLIENT_USER":
        raise HTTPException(403, "Engineering access required")
    return u


async def find(db, id, u, kind="project"):
    r = await db.get(Record, id)
    if not r or r.kind != kind or (u["role"] == "CLIENT_USER" and u["org"] != r.org):
        raise HTTPException(404, "Not found")
    return r


def visible(rec, u):
    d = deepcopy(rec.data)
    d.pop("pages", None)
    d["readiness"] = rel.readiness(
        d.get("sheets", []),
        d.get("risks", []),
        d.get("roll"),
        d["status"] == "DELIVERED",
    )
    d["share_until"] = d.pop("access", {}).get("expires")
    if u["role"] != "CLIENT_USER" or d["status"] == "DELIVERED":
        d["impacts"] = rel.impacts(d)
    d.pop("history", None)
    if u["role"] == "CLIENT_USER":
        for k in ["sheets", "schedules", "export", "no_findings"]:
            d.pop(k, None)
        if d["status"] != "DELIVERED":
            for k in ["risks", "roll", "marked", "excel", "report", "bundle"]:
                d.pop(k, None)
        else:
            d["risks"] = [r for r in d["risks"] if r["state"] == "approved"]
    return dict(d, id=rec.id, org=rec.org, revision=rec.revision)


@app.get("/accounts")
def accounts():
    return {"demo": DEMO, "choices": {k: account(k) for k in PEOPLE} if DEMO else {}}


@app.post("/login")
def login(body: dict, response: Response, req: Request):
    key = str(body.get("account", ""))
    pw = os.getenv("CM_PASSWORD_" + key.upper(), "") if key in PEOPLE else ""
    if key not in PEOPLE or (
        not DEMO
        and (
            len(pw) < 14
            or not hmac.compare_digest(
                pw.encode(), str(body.get("password", "")).encode()
            )
        )
    ):
        raise HTTPException(401, "Invalid login")
    response.set_cookie(
        "cm",
        signer(req).dumps(key),
        httponly=True,
        secure=not DEMO or bool(req.scope.get("cm_workspace")),
        samesite="lax",
        max_age=43200,
    )
    return account(key)


@app.post("/logout")
def logout(response: Response):
    response.delete_cookie("cm")
    return {}


@app.get("/me")
def me(u=Depends(user)):
    return u


@app.get("/projects")
async def projects(db=Depends(database), u=Depends(user)):
    result = []
    for rec in await items(
        db, "project", u["org"] if u["role"] == "CLIENT_USER" else None
    ):
        result.append(
            dict(
                id=rec.id,
                org=rec.org,
                **{
                    k: rec.data.get(k)
                    for k in [
                        "title",
                        "location",
                        "status",
                        "due",
                        "zone",
                        "engineer",
                        "progress",
                    ]
                },
            )
        )
    return sorted(result, key=lambda p: p["due"])


@app.get("/projects/{id}")
async def project(id: str, db=Depends(database), u=Depends(user)):
    return visible(await find(db, id, u), u)


async def upload(file):
    raw = await file.read(100000001)
    if not raw or len(raw) > 100000000:
        raise ValueError("Files must be between 1 byte and 100 MB")
    return raw


def pdf(data):
    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            if not doc.page_count or doc.needs_pass:
                raise ValueError()
    except Exception:
        raise ValueError("Upload a readable, unlocked PDF")


@app.post("/projects")
async def create(
    req: Request, tasks: BackgroundTasks, db=Depends(database), u=Depends(user)
):
    if u["role"] != "CLIENT_USER":
        raise HTTPException(403)
    f = await req.form()
    d: dict[str, Any] = {
        k: str(f.get(k, "")).strip()[:350]
        for k in ["title", "location", "gc", "due", "zone", "template", "notes"]
    }
    if (
        not all(d[k] for k in ["title", "gc", "location", "due", "template"])
        or d["zone"] not in TZ
    ):
        raise ValueError("Complete all required fields")
    await find(db, d["template"], u, "template")
    due = (
        datetime.fromisoformat(d["due"])
        .replace(tzinfo=ZoneInfo(TZ[d["zone"]]))
        .astimezone(timezone.utc)
    )
    if due <= datetime.now(timezone.utc):
        raise ValueError("Choose a future bid deadline")
    docs = []
    for k in ["drawings", "specs", "addenda"]:
        for entry in f.getlist(k):
            if not getattr(entry, "filename", ""):
                continue
            raw = await upload(entry)
            pdf(raw)
            docs.append(
                dict(
                    kind=k, name=str(getattr(entry, "filename", ""))[:110], id=put(raw)
                )
            )
        if k != "addenda" and not any(x["kind"] == k for x in docs):
            raise ValueError("Drawings and manual required")
    d.update(
        due=due.isoformat(),
        status="INTAKE",
        progress=0,
        docs=docs,
        engineer="Unassigned",
    )
    rec = record("project", u["org"], d)
    db.add(rec)
    await db.commit()
    if os.getenv("REDIS_URL"):
        run_index.delay(rec.id)
    else:
        tasks.add_task(index_project, rec.id)
    return {"id": rec.id}


@app.get("/templates")
async def templates(db=Depends(database), u=Depends(user)):
    rows = await items(db, "template", u["org"] if u["role"] == "CLIENT_USER" else None)
    return [
        {
            "id": t.id,
            "name": t.data["name"],
            "org": t.org,
            "mapping": t.data["mapping"] if u["role"] != "CLIENT_USER" else {},
        }
        for t in rows
    ]


@app.post("/preview")
async def inspect(file: UploadFile = File(), u=Depends(staff)):
    try:
        return {"sheets": preview(await upload(file)), "keys": list(UNITS)}
    except Exception:
        raise ValueError("Choose a valid .xlsx template")


@app.post("/templates")
async def add_template(
    file: UploadFile = File(),
    sheet: str = Form(),
    org: str = Form(),
    mapping: str = Form(),
    db=Depends(database),
    u=Depends(staff),
):
    if org not in [p[2] for p in PEOPLE.values() if p[0] == "CLIENT_USER"]:
        raise ValueError("Select a client")
    data = make_template(await upload(file), sheet, json.loads(mapping), file.filename)
    db.add(record("template", org, data))
    await db.commit()
    return {"ok": True}


@app.get("/tools")
def tools(u=Depends(staff)):
    return {
        "checks": CHECKS,
        "clients": sorted(set(p[2] for p in PEOPLE.values() if p[0] == "CLIENT_USER")),
    }


@app.post("/measure")
def calculate(body: dict, u=Depends(staff)):
    return measure(
        body.get("shape"),
        body.get("length"),
        body.get("width"),
        body.get("depth"),
        body.get("waste", "0"),
    )


@app.get("/projects/{id}/file/{key}")
async def file(id: str, key: str, db=Depends(database), u=Depends(user)):
    rec = await find(db, id, u)
    d = rec.data
    allowed = {doc["id"]: "application/pdf" for doc in d["docs"]}
    if u["role"] != "CLIENT_USER":
        for s in d.get("sheets", []):
            allowed.update({s["block"]: "image/png", s["split"]: "application/pdf"})
        for s in d.get("schedules", []):
            allowed[s["crop"]] = "image/png"
        if key == "template":
            t = await find(db, d["template"], u, "template")
            return Response(
                get(t.data["file"]),
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        if key == "export" and d.get(key):
            return Response(get(d[key]), media_type="application/octet-stream")
    if key in allowed:
        return Response(
            get(key),
            media_type=allowed[key],
            headers={"Cache-Control": "private, no-store"},
        )
    if (
        (d["status"] == "DELIVERED" or u["role"] != "CLIENT_USER")
        and key in [*FILES, "bundle"]
        and d.get(key)
    ):
        return download(d, key)
    raise HTTPException(404)


def download(d, key):
    name = FILES.get(key, "CubicMargin.zip")
    return Response(
        get(d[key]),
        headers={
            "Content-Disposition": f'attachment; filename="{name}"',
            "Cache-Control": "private, no-store",
        },
        media_type={
            "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "bundle": "application/zip",
        }.get(key, "application/pdf"),
    )


@app.get("/sample/{key}")
async def sample(key: str, db=Depends(database)):
    if not DEMO or key not in [*FILES, "bundle", "export"]:
        raise HTTPException(404)
    rec = await db.get(Record, "apex")
    if key == "export":
        return Response(get(rec.data[key]), media_type="text/csv")
    return download(rec.data, key)


async def notify(kind, text):
    if not os.getenv("RESEND_API_KEY") or not os.getenv("CM_NOTIFY"):
        return
    async with httpx.AsyncClient() as client:
        await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": "Bearer " + os.environ["RESEND_API_KEY"]},
            json={
                "to": [os.environ["CM_NOTIFY"]],
                "from": os.getenv("CM_FROM", "CubicMargin <bids@cubicmargin.com>"),
                "subject": "CubicMargin · " + kind,
                "text": text,
            },
        )


class Lead(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    company: str = Field(min_length=2, max_length=150)
    email: str = Field(pattern=r"^\S+@\S+\.\S+$", max_length=180)
    bids: str
    due: str
    software: str


@app.post("/lead")
async def lead(data: Lead, tasks: BackgroundTasks, db=Depends(database)):
    db.add(record("lead", "CubicMargin", data.model_dump()))
    await db.commit()
    tasks.add_task(notify, "New bid request", data.model_dump_json())
    return {"ok": True}


@app.post("/projects/{id}/action/{action}")
async def action(
    id: str,
    action: str,
    req: Request,
    tasks: BackgroundTasks,
    db=Depends(database),
    u=Depends(staff),
):
    rec = await find(db, id, u)
    d = deepcopy(rec.data)
    if d["status"] in ["DELIVERED", "INTAKE", "PROCESSING_AI"]:
        raise HTTPException(409, "Project is locked")
    form = action == "upload"
    b: Any = await req.form() if form else await req.json()
    if str(b.get("revision")) != str(rec.revision):
        raise HTTPException(409, "Project changed. Reload to review.")
    if action == "deliver":
        if u["role"] != "QA_ENGINEER":
            raise HTTPException(403, "A named QA engineer must sign")
        deliver(d, b.get("checks", []), str(b.get("grid", "")), u["name"])
        tasks.add_task(notify, "Bid delivery", d["title"] + " · " + d["signer"])
    elif action == "compile":
        t = await find(db, b.get("template", d["template"]), u, "template")
        if t.org != rec.org:
            raise HTTPException(403)
        d["template"] = t.id
        d["no_findings"] = str(b.get("no_findings", "")).strip()
        compile_bid(d, t.data)
    else:
        invalidate(d)
        if action == "upload":
            if b.get("marked"):
                raw = await upload(b["marked"])
                pdf(raw)
                d["marked"] = put(raw)
            if b.get("export"):
                raw = await upload(b["export"])
                d["export"] = put(raw)
            if d.get("export"):
                d["waste"] = str(b.get("waste", 0))
                d["lap"] = str(b.get("lap", 0))
                d["roll"] = rollup(
                    get(d["export"]), d["waste"], d["lap"], d.get("schedules", [])
                )
                source = str(b.get("revision_label") or "")
                if source and not any(
                    doc["kind"] == "addenda" and doc["id"] == source
                    for doc in d["docs"]
                ):
                    raise ValueError("Unknown addendum")
                d["history"] = rel.revisions(d.get("history", {}), source, d["roll"])
                d["roll"]["source"] = source
        elif action == "sheet":
            s = d["sheets"][int(b["index"])]
            for k in ["number", "title", "scale"]:
                s[k] = str(b[k])[:150]
            for k in ["calibrated", "relevant"]:
                s[k] = b[k] is True
        elif action == "schedule":
            measure(b["shape"], b["length"], b["width"], b["depth"])
            idx = int(b["index"])
            row = {
                k: str(b[k])[:100]
                for k in ["mark", "shape", "length", "width", "depth", "rebar"]
            }
            if idx == -1:
                d["schedules"].append(
                    {
                        **row,
                        "file": d["sheets"][0]["file"],
                        "page": 1,
                        "crop": d["sheets"][0]["block"],
                    }
                )
            else:
                d["schedules"][idx].update(row)
        elif action == "risk":
            old = next((r for r in d["risks"] if r["id"] == b.get("id")), None)
            if b.get("decision") in ["approved", "dismissed"] and old:
                if b["decision"] == "approved" and not old["verified"]:
                    raise ValueError("Verify the quote before approval")
                old["state"] = b["decision"]
            else:
                risk = parse_risk(b, d["pages"])
                if old:
                    old.update(risk)
                else:
                    d["risks"].append(risk)
        else:
            raise HTTPException(404)
    d["engineer"] = u["name"]
    rec.data = d
    await db.commit()
    return visible(rec, u)


@app.post("/templates/dry-run")
async def inspect_map(
    file: UploadFile = File(),
    sheet: str = Form(),
    mapping: str = Form(),
    u=Depends(staff),
):
    return rel.dry_run(await upload(file), sheet, json.loads(mapping))


@app.post("/projects/{id}/dry-run")
async def inspect_totals(id: str, b: dict, u=Depends(staff), db=Depends(database)):
    r = await find(db, id, u)
    t = await find(db, b["template"], u, "template")
    if t.org != r.org:
        raise HTTPException(404)
    return rel.dry_run(
        get(t.data["file"]),
        t.data["sheet"],
        t.data["mapping"],
        r.data.get("roll", {}).get("totals"),
    )


@app.get("/projects/{id}/rfi")
@app.get("/projects/{id}/rfi.pdf")
async def rfis(id: str, req: Request, u=Depends(user), db=Depends(database)):
    d = (await find(db, id, u)).data
    if u["role"] == "CLIENT_USER" and d["status"] != "DELIVERED":
        raise HTTPException(403)
    if req.url.path.endswith(".pdf"):
        return Response(
            rel.rfi_pdf(d),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{rel.RFI_FILE}"'},
        )
    return rel.pack(d)


@app.post("/projects/{id}/share")
@app.post("/projects/{id}/share/revoke")
async def share(id: str, req: Request, u=Depends(user), db=Depends(database)):
    r = await find(db, id, u)
    if u["role"] != "CLIENT_USER" or r.data["status"] != "DELIVERED":
        raise HTTPException(403, "Delivered client projects only")
    if req.url.path.endswith("/revoke"):
        r.data = dict(r.data, access={})
        await db.commit()
        return {"revoked": True}
    owner = req.scope.get("cm_workspace", "")
    token, state = rel.issue(req.scope.get("cm_signing_key", SECRET), r.org, id, owner)
    r.data = dict(r.data, access=state)
    await db.commit()
    return {
        "token": (owner + "~" if owner else "") + token,
        "expires": state["expires"],
    }


@app.post("/share")
async def read_share(b: dict, req: Request, db=Depends(database)):
    try:
        token = b.get("token", "")
        if req.scope.get("cm_workspace"):
            token = token.partition("~")[2]
        org, pid, _, owner = rel.decode_link(
            req.scope.get("cm_signing_key", SECRET), token
        )
        if owner != req.scope.get("cm_workspace", ""):
            raise ValueError()
    except ValueError:
        raise HTTPException(404, "Link expired or revoked") from None
    r = await db.get(Record, pid)
    if (
        not r
        or r.kind != "project"
        or r.org != org
        or not rel.authorized(r.data.get("access"), token)
    ):
        raise HTTPException(404, "Link expired or revoked")
    return rel.executive(r.data)


@app.post("/shadow/submit")
async def shadow_submit(req: Request, db=Depends(database)):
    form = await req.form()
    try:
        info = shadow.Contact.model_validate_json(str(form.get("contact", "")))
    except ValueError as exc:
        raise ValueError(
            "Check your contact details and confidentiality acknowledgment"
        ) from exc
    due = info.deadline()
    files = [(category, f) for category in shadow.KINDS for f in form.getlist(category)]
    shadow.validate_files([category for category, _ in files])
    docs = []
    template = None
    total = 0
    for category, f in files:
        is_book = category == "CLIENT_TEMPLATE"
        filename = str(getattr(f, "filename", ""))
        if not filename.lower().endswith(".xlsx" if is_book else ".pdf"):
            raise ValueError("Select the correct file type")
        raw = await upload(f)
        total += len(raw)
        if total > 4 * 1024**2:
            raise ValueError("Use synthetic files totaling up to 4 MB in the demo")
        if is_book:
            workbook(raw)
            template = put(raw)
        else:
            pdf(raw)
            docs.append(dict(kind=shadow.KINDS[category], name=filename, id=put(raw)))
    org = "shadow-" + secrets.token_hex(16)
    meta = dict(target=shadow.target(), zone=info.zone)
    d = dict(
        title=info.project,
        docs=docs,
        template=template,
        zone=info.zone,
        due=due.isoformat(),
        status="INTAKE",
        progress=0,
        shadow=meta,
    )
    rec = record("shadow", org, d)
    db.add(rec)
    await db.commit()
    token = signer(req).dumps(["status", org, rec.id], salt="cm-shadow")
    return dict(token=token, **shadow.tracker(rec.id, "INTAKE", meta))


@app.post("/shadow/status")
async def shadow_status(req: Request, b: shadow.Token, db=Depends(database)):
    try:
        kind, org, pid = signer(req).loads(b.token, max_age=43200, salt="cm-shadow")
    except (BadSignature, ValueError, TypeError):
        raise HTTPException(404, "Tracking link expired") from None
    rec = await db.get(Record, pid)
    if kind != "status" or not rec or rec.kind != "shadow" or org != rec.org:
        raise HTTPException(404, "Tracking link expired")
    return shadow.tracker(rec.id, rec.data["status"], rec.data["shadow"])
