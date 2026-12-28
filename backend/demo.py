import os, json, secrets, hmac

if os.getenv("APP_ENV", "demo") != "demo":
    raise RuntimeError("The fixture API is restricted to demo mode")
from copy import deepcopy
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from contextlib import asynccontextmanager
import fitz, httpx
from fastapi import (
    FastAPI,
    Request,
    Response,
    HTTPException,
    Depends,
    UploadFile,
    File,
    Form,
    BackgroundTasks,
)
from fastapi.responses import JSONResponse
from itsdangerous import URLSafeTimedSerializer, BadSignature
from sqlalchemy.orm.exc import StaleDataError
from pydantic import BaseModel, Field
from .store import Base, engine, session, items, Record, record, put, get
from .service import (
    CHECKS,
    FILES,
    seed,
    index_project,
    run_index,
    compile_bid,
    deliver,
    invalidate,
    parse_risk,
    make_template,
)
from .compiler import preview
from apps.engine.imperial import measure, UNITS
from apps.engine.bluebeam import rollup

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


def user(req: Request):
    try:
        return account(tokens.loads(req.cookies.get("cm", ""), max_age=43200))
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
def login(body: dict, response: Response):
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
        tokens.dumps(key),
        httponly=True,
        secure=not DEMO,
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
    d = {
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
            docs.append(dict(kind=k, name=entry.filename[:110], id=put(raw)))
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
        *[body.get(k, "") for k in ["shape", "length", "width", "depth"]],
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
    b = await req.form() if form else await req.json()
    if str(b.get("revision")) != str(rec.revision):
        raise HTTPException(409, "Project changed. Reload to review.")
    if action == "deliver":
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
