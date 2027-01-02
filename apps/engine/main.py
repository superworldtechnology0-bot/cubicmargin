"""Production ASGI service. Every authenticated action is scoped to the JWT organization."""

import asyncio
import json
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID
from zoneinfo import ZoneInfo

import sqlalchemy as sa
from botocore.exceptions import ClientError
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from backend import release as rel
from backend.compiler import preview, validate, workbook

from . import storage as store
from . import workflow as wf
from .auth import auth, redis, routes, staff, throttle
from .database import MODE, add, audit, engine, many, one, query, session
from .imperial import UNITS, measure
from .models import (
    Job,
    Organization,
    Parameter,
    Project,
    ProjectFile,
    RiskItem,
    Schedule,
    Template,
    ident,
)
from .shadow import router as intake_routes
from .slab_change import Change, compare
from .worker import enqueue, start

ORIGIN = os.getenv("WEB_ORIGIN", "http://localhost:3000").rstrip("/")
ORIGINS = [item.strip() for item in os.getenv("ALLOWED_ORIGINS", ORIGIN).split(",")]
ZONES = dict(
    EST="America/New_York",
    CST="America/Chicago",
    MST="America/Denver",
    PST="America/Los_Angeles",
)


@asynccontextmanager
async def lifespan(app):
    await redis.ping()
    async with engine.connect() as con:
        await con.execute(sa.text("select id from organizations limit 1"))
        if MODE == "production":
            if await con.scalar(
                sa.text(
                    "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            ):
                raise RuntimeError("Use a database role subject to tenant policies")
            if (
                await con.scalar(sa.text("select version_num from alembic_version"))
                != "0005"
            ):
                raise RuntimeError("Run migrations before accepting bids")
            if not await con.scalar(
                sa.select(Organization.id).filter_by(
                    slug=os.getenv("CM_OPERATIONS_ORG", "cubicmargin")
                )
            ):
                raise RuntimeError("Provision the operations organization for leads")
    await asyncio.to_thread(store.client().head_bucket, Bucket=store.bucket())
    yield
    await engine.dispose()
    await redis.aclose()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(routes)
app.include_router(intake_routes)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type", "Authorization"],
    allow_credentials=True,
)


@app.middleware("http")
async def secure(req: Request, next):
    if req.method == "POST" and req.headers.get("origin") not in (None, *ORIGINS):
        return JSONResponse({"detail": "Unexpected origin"}, 403)
    started = time.monotonic()
    status = 500
    try:
        response = await next(req)
        status = response.status_code
    finally:
        print(
            json.dumps(
                dict(
                    event="http",
                    route=getattr(req.scope.get("route"), "path", "unknown"),
                    method=req.method,
                    status=status,
                    duration_ms=round((time.monotonic() - started) * 1000),
                )
            ),
            flush=True,
        )
    if MODE == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.exception_handler(ValueError)
async def invalid(req, e):
    return JSONResponse({"detail": str(e)[:260], "code": type(e).__name__}, 422)


@app.exception_handler(ClientError)
async def unavailable(req, e):
    return JSONResponse(
        {"detail": "Storage unavailable or file changed. Please retry."}, 503
    )


@app.get("/health/live")
def alive():
    return {"ok": True}


@app.get("/health/ready")
@app.get("/health")
async def health():
    try:
        await redis.ping()
        await asyncio.to_thread(store.client().head_bucket, Bucket=store.bucket())
        async with engine.connect() as c:
            await c.execute(sa.text("SELECT 1"))
    except Exception:
        raise HTTPException(503, "Dependency unavailable") from None
    return {"ok": True}


class Lead(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    company: str = Field(min_length=2, max_length=150)
    email: str = Field(pattern=r"^\S+@\S+\.\S+$", max_length=180)
    due: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    bids: str = Field(max_length=30)
    software: str = Field(max_length=100)


@app.post("/lead")
async def lead(body: Lead, req: Request):
    await throttle("cm:lead:global", 120, 600)
    await throttle("cm:lead:" + body.email.lower(), 4, 3600)
    async with session() as db:
        org = await db.scalar(
            sa.select(Organization).filter_by(
                slug=os.getenv("CM_OPERATIONS_ORG", "cubicmargin")
            )
        )
    if not org or not os.getenv("CM_NOTIFY"):
        raise HTTPException(503, "Lead recipient unavailable")
    async with session(org.id) as db:
        wf.notify(
            db,
            os.environ["CM_NOTIFY"],
            "New pre-construction consultation",
            " · ".join(body.model_dump().values()),
            "/workbench",
        )
        wf.notify(
            db,
            body.email,
            "Consultation requested",
            "We received your Division 03 consultation request. Our team will confirm scope and arrange secure intake.",
            "/login",
        )
        await db.commit()
    return {"ok": True}


@app.post("/tools/slab-change")
async def compare_slab(b: Change, req: Request):
    await throttle("cm:slab:" + (req.client.host if req.client else "edge"), 300, 60)
    return compare(b)


@app.get("/tools")
def tools(ctx=Depends(staff)):
    return dict(checks=wf.CHECKS, clients=[ctx[2].name], direct=True)


@app.post("/measure")
def compute(body: dict, ctx=Depends(staff)):
    return measure(
        body.get("shape"),
        body.get("length"),
        body.get("width"),
        body.get("depth"),
        body.get("waste"),
    )


@app.get("/templates")
async def templates(ctx=Depends(auth)):
    db, u, org = ctx
    return [
        dict(
            id=t.id,
            org=org.name,
            name=t.name,
            mapping=t.mapping_config_json["mapping"] if u.role != "CLIENT_USER" else {},
        )
        for t in await many(db, Template)
    ]


class Upload(BaseModel):
    filename: str = Field(min_length=1, max_length=190, pattern=r"^[^/\\\r\n]+$")
    size: int = Field(gt=0, le=store.MAX_BYTES, strict=True)
    category: str
    revision_label: str = Field(default="", max_length=80)

    def mime(self):
        ext = store.CATEGORIES.get(self.category)
        if not ext or not self.filename.lower().endswith("." + ext):
            raise ValueError("Unsupported extension for this document category")
        return store.MIME[ext]


def grant(org, key, b, uid):
    return dict(
        file_id=uid,
        url=store.presign(org, key, b.mime(), b.size),
        headers={"Content-Type": b.mime()},
        expires_in=900,
    )


@app.post("/templates/presign-upload")
async def template_upload(b: Upload, ctx=Depends(staff)):
    db, u, org = ctx
    await throttle(f"cm:put:{org.id}:{u.id}", 160, 900)
    if b.category != "CLIENT_TEMPLATE":
        raise ValueError("Choose an Excel workbook")
    key = store.newkey(org.id, "templates", "staging")
    uid = ident()
    result = grant(org.id, key, b, uid)
    await redis.setex(
        f"template:{org.id}:{u.id}:{uid}",
        1800,
        json.dumps(
            dict(
                r2_key=key,
                file_size_bytes=b.size,
                file_category=b.category,
                content_type=b.mime(),
                project_id="templates",
                name=b.filename,
            )
        ),
    )
    return result


class Handle(BaseModel):
    file_id: UUID


class MapTemplate(Handle):
    mapping: dict[str, str]
    sheet: str


async def template_file(ctx, b):
    db, u, org = ctx
    k = f"template:{org.id}:{u.id}:{b.file_id}"
    raw = await redis.get(k)
    if not raw:
        raise HTTPException(404, "Upload expired")
    meta = json.loads(raw)
    if "confirmed" not in meta:
        key, _, _ = await asyncio.to_thread(
            store.confirm, org.id, SimpleNamespace(**meta)
        )
        meta["confirmed"] = key
        await redis.setex(k, 1800, json.dumps(meta))
    return k, meta, await asyncio.to_thread(store.get, org.id, meta["confirmed"])


@app.post("/preview")
async def inspect(b: Handle, ctx=Depends(staff)):
    _, _, raw = await template_file(ctx, b)
    return dict(sheets=await asyncio.to_thread(preview, raw), keys=list(UNITS))


@app.post("/templates")
async def save_template(b: MapTemplate, ctx=Depends(staff)):
    db, u, org = ctx
    key, meta, raw = await template_file(ctx, b)
    validate(workbook(raw), b.mapping, b.sheet)
    t = add(
        db,
        Template,
        name=meta["name"],
        mapping_config_json=dict(mapping=b.mapping, sheet=b.sheet),
        r2_file_key=meta["confirmed"],
    )
    await db.commit()
    await redis.delete(key)
    return {"id": t.id}


class Intake(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    gc: str = Field(min_length=1, max_length=180)
    location: str = Field(min_length=1, max_length=200)
    template: UUID
    notes: str = Field(default="", max_length=3000)
    zone: str
    due: datetime
    expected_files: int = Field(ge=2, le=100)


@app.post("/projects")
async def create(b: Intake, ctx=Depends(auth)):
    db, u, org = ctx
    if u.role != "CLIENT_USER":
        raise HTTPException(403, "Client access required")
    await wf.accessible_template(db, str(b.template))
    if b.zone not in ZONES:
        raise ValueError("Choose a US timezone")
    local = b.due.replace(tzinfo=ZoneInfo(ZONES[b.zone]))
    due = local.astimezone(timezone.utc)
    if due <= datetime.now(timezone.utc) or due.astimezone(local.tzinfo) != local:
        raise ValueError("Choose a valid future deadline")
    p = add(
        db,
        Project,
        owner_id=u.id,
        title=b.title,
        gc_name=b.gc,
        project_location=b.location,
        client_template_id=str(b.template),
        client_notes=b.notes,
        bid_due_at=due,
        zone=b.zone,
        status="INTAKE",
        expected_files=b.expected_files,
    )
    await db.flush()
    audit(db, p, u.id, "CREATED")
    await db.commit()
    return {"id": p.id}


@app.get("/projects")
async def listing(ctx=Depends(auth)):
    db, u, org = ctx
    return [
        await wf.summary(db, p, org)
        for p in (
            await db.scalars(query(db, Project).order_by(Project.bid_due_at))
        ).all()
    ]


@app.get("/projects/{id}")
async def detail(id: UUID, ctx=Depends(auth)):
    db, u, org = ctx
    return await wf.view(db, await wf.project(db, id), u, org)


def access(p, u, category):
    if category in wf.INPUTS:
        if u.role != "CLIENT_USER" or p.owner_id != u.id:
            raise HTTPException(403, "Only the original client can upload source files")
        if p.status != "INTAKE":
            raise HTTPException(409, "Intake closed")
    else:
        if u.role == "CLIENT_USER":
            raise HTTPException(403, "Internal QA only")
        if p.status not in ["AI_READY_FOR_QA", "IN_QA_MEASUREMENT", "QA_VERIFICATION"]:
            raise HTTPException(409, "Project locked")


@app.post("/projects/{id}/files/presign-upload")
async def presign(id: UUID, b: Upload, ctx=Depends(auth)):
    db, u, org = ctx
    p = await wf.project(db, id, True)
    await throttle(f"cm:put:{org.id}:{u.id}", 160, 900)
    access(p, u, b.category)
    if b.revision_label and (
        b.category not in wf.REVIEW
        or not p.quantity_history.get("base")
        or not any(
            x.file_category == "ADDENDUM" and x.id == b.revision_label
            for x in await wf.files(db, p)
        )
    ):
        raise ValueError("Import Rev 0 first and select a project addendum")
    key = store.newkey(org.id, p.id, "staging")
    f = add(
        db,
        ProjectFile,
        project_id=p.id,
        file_category=b.category,
        content_type=b.mime(),
        file_size_bytes=b.size,
        original_filename=b.filename,
        r2_key=key,
        upload_status="PENDING_UPLOAD",
        revision_label=b.revision_label,
        uploaded_by_user_id=u.id,
    )
    await db.flush()
    resp = grant(org.id, key, b, f.id)
    audit(db, p, u.id, "UPLOAD_CREATED", file_id=f.id)
    await db.commit()
    return resp


@app.post("/projects/{id}/files/{file_id}/confirm")
async def confirm(id: UUID, file_id: UUID, tasks: BackgroundTasks, ctx=Depends(auth)):
    db, u, org = ctx
    p = await wf.project(db, id, True)
    f = await one(
        db, ProjectFile, project_id=p.id, id=str(file_id), uploaded_by_user_id=u.id
    )
    if not f:
        raise HTTPException(404, "File not found")
    if f.upload_status == "UPLOADED":
        return {"status": p.status, "revision": p.revision}
    access(p, u, f.file_category)
    if f.upload_status != "PENDING_UPLOAD":
        raise ValueError("Request a fresh upload")
    prior = await wf.files(db, p)
    try:
        key, digest, count = await asyncio.to_thread(store.confirm, org.id, f)
        if f.file_category in wf.INPUTS:
            source = [x for x in prior if x.file_category in wf.INPUTS]
            if len(source) >= p.expected_files:
                raise ValueError("Source set is full")
            if len(source) + 1 == p.expected_files and not {
                "DRAWINGS",
                "SPEC_BOOK",
            }.issubset({x.file_category for x in source} | {f.file_category}):
                raise ValueError("Upload both plans and specifications")
        else:
            await wf.invalidate(db, p)
            for prev in prior:
                if (
                    prev.file_category == f.file_category
                    or prev.file_category in wf.REVIEW
                    and f.file_category in wf.REVIEW
                ):
                    prev.current = False
            if f.file_category in wf.REVIEW:
                p.rollup_json = {}
    except ValueError:
        f.upload_status = "FAILED"
        audit(db, p, u.id, "UPLOAD_FAILED", file_id=f.id)
        await db.commit()
        raise
    await db.flush()
    f.r2_key = key
    f.sha256_hash = digest
    f.page_count = count
    f.current = True
    f.upload_status = "UPLOADED"
    p.revision += 1
    audit(db, p, u.id, "UPLOAD_CONFIRMED", file_id=f.id, sha256=digest)
    if f.file_category in wf.INPUTS and len(source) + 1 == p.expected_files:
        enqueue(db, p)
        wf.notify(
            db,
            u.email,
            "Bid package received",
            p.title + " · Your files are queued for indexing.",
            f"/portal/projects/{p.id}",
        )
        tasks.add_task(start, org.id, p.id)
    await db.commit()
    return dict(revision=p.revision, status=p.status, sha256=digest)


@app.get("/projects/{id}/file/{key}")
async def download(id: UUID, key: str, ctx=Depends(auth)):
    db, u, org = ctx
    p = await wf.project(db, id)
    rows = await wf.files(db, p)
    if p.shadow_intake.get("awaiting_nda"):
        raise HTTPException(403, "Signed mutual NDA required")
    links: dict[str, tuple[str, str | None]] = {
        f.id: (f.r2_key, None) for f in rows if f.file_category in wf.INPUTS
    }
    if u.role != "CLIENT_USER":
        t = await wf.accessible_template(db, p.client_template_id)
        links["template"] = (t.r2_file_key, "Template.xlsx")
        for f in rows:
            if f.file_category in wf.REVIEW:
                links["export"] = (
                    f.r2_key,
                    "Measurements." + store.CATEGORIES[f.file_category],
                )
        for s in await wf.sheets(db, p):
            for label, loc in [
                ("sheet", s.r2_single_page_key),
                ("thumb", s.r2_thumbnail_key),
                ("block", s.r2_titleblock_crop_key),
                ("vertical", s.vertical_crop_key),
            ]:
                if loc:
                    links[label + "-" + s.id] = (loc, None)
        for s in await wf.schedules(db, p):
            links["schedule-" + s.id] = (s.r2_crop_key, None)
    if u.role != "CLIENT_USER" or p.status == "DELIVERED":
        for k, (cat, name) in wf.OUTPUTS.items():
            if f := wf.original(rows, cat):
                links[k] = (f.r2_key, name)
    if key not in links:
        raise HTTPException(404, "Document not available")
    wfurl = store.signed(org.id, *links[key])
    audit(db, p, u.id, "DOWNLOAD_GRANTED", reference=key)
    await db.commit()
    return RedirectResponse(wfurl, status_code=307)


@app.get("/projects/{id}/jobs")
async def jobs(id: UUID, ctx=Depends(staff)):
    db = ctx[0]
    p = await wf.project(db, id)
    return [
        dict(
            type=j.job_type,
            status=j.status,
            progress=j.progress_pct,
            metrics=j.metrics_json,
            error=j.error_message,
        )
        for j in await many(db, Job, project_id=p.id)
    ]


@app.post("/projects/{id}/deliver")
async def release(id: UUID, b: dict, ctx=Depends(staff)):
    return await action(id, "deliver", b, BackgroundTasks(), ctx)


@app.post("/projects/{id}/action/{verb}")
async def action(
    id: UUID, verb: str, b: dict, tasks: BackgroundTasks, ctx=Depends(staff)
):
    db, u, org = ctx
    p = await wf.project(db, id, True)
    if p.status == "DELIVERED":
        raise HTTPException(409, "Project is sealed")
    if verb == "deliver" and p.status != "QA_VERIFICATION":
        raise ValueError("Compile and complete all eight QA checks")
    if b.get("revision") != p.revision:
        raise HTTPException(409, "Project changed. Reload before reviewing.")
    if p.shadow_intake.get("awaiting_nda"):
        if verb != "confirm-nda" or b.get("signed") is not True or p.status != "INTAKE":
            raise HTTPException(
                409, "Confirm the signed mutual NDA and scope before review"
            )
        p.shadow_intake = {**p.shadow_intake, "awaiting_nda": False}
        audit(db, p, u.id, "MUTUAL_NDA_CONFIRMED")
        enqueue(db, p)
        tasks.add_task(start, org.id, p.id)
    elif verb == "retry" and p.error_message and p.status == "INTAKE":
        enqueue(db, p)
        tasks.add_task(start, org.id, p.id)
    elif p.status in ("PROCESSING_AI", "INTAKE"):
        raise HTTPException(409, "Project not ready")
    elif verb == "deliver":
        await wf.deliver(
            db,
            p,
            u,
            b.get("checks"),
            str(b.get("calibration_reference_grid", b.get("grid", "")))[:110],
            str(b.get("final_notes", ""))[:1500],
        )
    elif verb == "compile":
        await wf.compile_bid(
            db,
            p,
            u,
            str(UUID(str(b.get("template", p.client_template_id)))),
            str(b.get("no_findings", ""))[:1000],
        )
    else:
        await wf.invalidate(db, p)
        idx = b.get("index")
        if verb == "sheet":
            ss = await wf.sheets(db, p)
            if type(idx) is not int or not 0 <= idx < len(ss):
                raise ValueError("Select a sheet")
            s = ss[idx]
            s.sheet_number = str(b.get("number", "")).strip()[:100]
            s.sheet_title = str(b.get("title", ""))[:200]
            s.printed_scale = str(b.get("scale", ""))[:100]
            s.scale_verified_by_qa = b.get("calibrated") is True
            s.is_relevant_to_trade = b.get("relevant") is True
            s.qa_calibration_note = str(b.get("note", ""))[:200]
            if re.search(r"(?i)\d\s*(?:mm|cm|m)\b", s.printed_scale):
                raise ValueError("Metric scale rejected")
        elif verb == "schedule":
            rr = await wf.schedules(db, p)
            if type(idx) is not int or not -1 <= idx < len(rr):
                raise ValueError("Select an existing schedule")
            row = {
                k: str(b.get(k, ""))[:120]
                for k in ("mark", "shape", "length", "width", "depth", "rebar")
            }
            if not row["mark"].strip() or not row["rebar"].strip():
                raise ValueError("Record mark and reinforcement")
            row["unit"] = measure(
                row["shape"], row["length"], row["width"], row["depth"]
            )
            if idx == -1:
                ss = await wf.sheets(db, p)
                sheet = next((s for s in ss if s.id == b.get("sheet_id")), None)
                if not sheet:
                    raise ValueError("Select the source sheet")
                r = add(
                    db,
                    Schedule,
                    project_id=p.id,
                    drawing_sheet_id=sheet.id,
                    r2_crop_key=sheet.r2_titleblock_crop_key,
                    confidence_score="1.00",
                )
            else:
                r = rr[idx]
            r.rows_json = [row]
            r.schedule_type = wf.SHAPES[row["shape"]]
            r.qa_verified = True
        elif verb == "risk":
            r = (
                await one(db, RiskItem, project_id=p.id, id=str(UUID(str(b["id"]))))
                if b.get("id")
                else None
            )
            if b.get("id") and not r:
                raise HTTPException(404, "Unknown risk")
            if b.get("decision") in ["approved", "dismissed"] and r:
                if b["decision"] == "approved" and not r.citation_verified:
                    raise ValueError("Verify all citations before approval")
                r.qa_status = b["decision"].upper()
                r.qa_edited_by_user_id = u.id
                param = await one(db, Parameter, project_id=p.id, risk_id=r.id)
                if param:
                    param.qa_status = r.qa_status
            else:
                await wf.save_risk(
                    db,
                    p,
                    b,
                    await wf.pageset(db, p),
                    wf.docs(await wf.files(db, p)),
                    u.id,
                    r,
                )
        elif verb != "upload":
            raise HTTPException(404)
        if verb in ("sheet", "schedule", "upload"):
            await db.flush()
            await wf.calculate(
                db,
                p,
                b.get("waste", p.rollup_json.get("waste")),
                b.get("lap", p.rollup_json.get("lap", "12")),
            )
    p.assigned_qa_user_id = u.id
    p.revision += 1
    if verb != "deliver":
        audit(db, p, u.id, verb.upper(), revision=p.revision)
    await db.commit()
    return await wf.view(db, p, u, org)


@app.post("/templates/dry-run")
async def inspect_map(b: MapTemplate, ctx=Depends(staff)):
    _, _, raw = await template_file(ctx, b)
    return await asyncio.to_thread(rel.dry_run, raw, b.sheet, b.mapping)


class TemplateChoice(BaseModel):
    template: UUID


@app.post("/projects/{id}/dry-run")
async def inspect_quantities(id: UUID, b: TemplateChoice, ctx=Depends(staff)):
    db, _, org = ctx
    p = await wf.project(db, id)
    if p.shadow_intake.get("awaiting_nda"):
        raise HTTPException(403, "Signed mutual NDA required")
    t = await wf.accessible_template(db, str(b.template))
    raw = await asyncio.to_thread(store.get, org.id, t.r2_file_key)
    cfg = t.mapping_config_json
    return await asyncio.to_thread(
        rel.dry_run, raw, cfg["sheet"], cfg["mapping"], p.rollup_json.get("totals")
    )


@app.get("/projects/{id}/rfi")
@app.get("/projects/{id}/rfi.pdf")
async def rfis(id: UUID, req: Request, ctx=Depends(auth)):
    db, u, org = ctx
    p = await wf.project(db, id)
    if u.role == "CLIENT_USER" and p.status != "DELIVERED":
        raise HTTPException(403, "Await QA release")
    data = dict(
        title=p.title, docs=wf.docs(await wf.files(db, p)), risks=await wf.risks(db, p)
    )
    if req.url.path.endswith(".pdf"):
        await throttle(f"cm:rfi:{org.id}:{u.id}", 40, 600)
        raw = await asyncio.to_thread(rel.rfi_pdf, data)
        key = await asyncio.to_thread(store.put, org.id, p.id, raw, "pdf")
        return RedirectResponse(store.signed(org.id, key, rel.RFI_FILE))
    return rel.pack(data)


@app.post("/projects/{id}/share")
@app.post("/projects/{id}/share/revoke")
async def share(id: UUID, req: Request, ctx=Depends(auth)):
    db, u, org = ctx
    await throttle(f"cm:grant:{org.id}:{u.id}", 20, 600)
    p = await wf.project(db, id, True)
    if u.role != "CLIENT_USER" or p.status != "DELIVERED":
        raise HTTPException(403, "Delivered client projects only")
    if req.url.path.endswith("/revoke"):
        p.executive_access = {}
        result = {"revoked": True}
        event = "EXECUTIVE_REVOKED"
    else:
        token, p.executive_access = rel.issue(
            os.environ["CM_SESSION_KEY"], org.id, p.id
        )
        result = {"token": token, "expires": p.executive_access["expires"]}
        event = "EXECUTIVE_CREATED"
    audit(db, p, u.id, event)
    await db.commit()
    return result


class ReadOnly(BaseModel):
    token: str = Field(min_length=20, max_length=2048)


@app.post("/share")
async def read_share(b: ReadOnly, req: Request):
    await throttle("cm:read:" + str(req.client.host if req.client else "edge"), 240, 60)
    try:
        org, pid, _, _ = rel.decode_link(os.environ["CM_SESSION_KEY"], b.token)
    except ValueError:
        raise HTTPException(404, "Link expired or revoked") from None
    async with session(org) as db:
        p = await wf.project(db, pid)
        if p.status != "DELIVERED" or not rel.authorized(p.executive_access, b.token):
            raise HTTPException(404, "Link expired or revoked")
        sig = await one(db, wf.Signoff, project_id=p.id)
        return rel.executive(
            dict(
                title=p.title,
                location=p.project_location,
                status=p.status,
                signer=sig.qa_engineer_name_snapshot,
                signed=sig.signed_off_at.isoformat(),
                grid=sig.calibration_reference_grid,
                docs=wf.docs(await wf.files(db, p)),
                roll=p.rollup_json,
                risks=await wf.risks(db, p),
            )
        )
