"""Anonymous, write-only intake grants. No account lookup by unverified email."""

import asyncio
import hashlib
import json
import os
import secrets
from types import SimpleNamespace

from fastapi import APIRouter, HTTPException, Request
from itsdangerous import BadData, URLSafeTimedSerializer
from pydantic import BaseModel, Field

from backend import shadow

from . import storage
from .auth import ph, redis, throttle
from .database import add, audit, one, session
from .models import Organization, Project, ProjectFile, Template, User, ident
from .workflow import notify

router = APIRouter(prefix="/shadow")


class File(BaseModel):
    filename: str = Field(min_length=1, max_length=180, pattern=r"^[^/\\\r\n]+$")
    category: str
    size: int = Field(gt=0, le=storage.MAX_BYTES, strict=True)


class Draft(BaseModel):
    contact: shadow.Contact
    files: list[File] = Field(min_length=2, max_length=24)


def key(token):
    return "cm:shadow:" + hashlib.sha256(token.encode()).hexdigest()


def signing():
    return URLSafeTimedSerializer(os.environ["CM_SESSION_KEY"], salt="shadow-status-v1")


@router.post("/prepare")
async def prepare(b: Draft, req: Request):
    await throttle("cm:shadow:global", 80, 3600)
    await throttle("cm:shadow:email:" + key(b.contact.email.casefold()), 4, 3600)
    b.contact.deadline()
    shadow.validate_files([x.category for x in b.files])
    if sum(x.size for x in b.files) > 1024**3:
        raise ValueError("Package exceeds 1 GB")
    org, pid, token = ident(), ident(), secrets.token_urlsafe(36)
    grants, files = [], []
    for f in b.files:
        ext = storage.CATEGORIES[f.category]
        if not f.filename.lower().endswith("." + ext) or (
            ext == "xlsx" and f.size > 25 * 1024**2
        ):
            raise ValueError("Upload PDFs and an optional .xlsx up to 25 MB")
        dest = storage.newkey(org, pid, "staging")
        mime = storage.MIME[ext]
        files.append(
            dict(
                r2_key=dest,
                original_filename=f.filename,
                file_category=f.category,
                content_type=mime,
                file_size_bytes=f.size,
            )
        )
        grants.append(
            dict(
                url=storage.presign(org, dest, mime, f.size),
                headers={"Content-Type": mime},
            )
        )
    await redis.set(
        key(token),
        json.dumps(
            dict(
                org=org, pid=pid, contact=b.contact.model_dump(mode="json"), files=files
            )
        ),
        ex=1800,
    )
    return {"token": token, "grants": grants}


@router.post("/confirm")
async def confirm(b: shadow.Token):
    raw = await redis.getdel(key(b.token))
    if not raw:
        raise HTTPException(404, "Upload expired. Please submit again.")
    data = json.loads(raw)
    org, pid = data["org"], data["pid"]
    info = shadow.Contact.model_validate(data["contact"])
    due = info.deadline()
    template = None
    sources = []
    for f in data["files"]:
        loc, digest, count = await asyncio.to_thread(
            storage.confirm, org, SimpleNamespace(project_id=pid, **f)
        )
        f.update(r2_key=loc, sha256_hash=digest, page_count=count)
        if f["file_category"] == "CLIENT_TEMPLATE":
            template = loc
        else:
            sources.append(f)
    if template:
        mapping = dict(sheet="", mapping={})
        name = "Client workbook · mapping required"
    else:
        book, mapping = shadow.quantity_sheet()
        template = await asyncio.to_thread(storage.put, org, pid, book, "xlsx")
        name = "Division 03 quantities"
    slug = "audit-" + org
    status = signing().dumps([org, pid])
    meta = info.model_dump(mode="json") | dict(
        target=shadow.target(), awaiting_nda=True
    )
    async with session(org) as db:
        db.add(
            Organization(
                id=org,
                slug=slug,
                name=info.company,
                us_timezone=shadow.ZONES[info.zone],
            )
        )
        await db.flush()
        # An inactive placeholder cannot authenticate or collide with existing client accounts.
        owner = add(
            db,
            User,
            role="CLIENT_USER",
            is_active=False,
            email=pid + "@shadow.invalid",
            full_name=info.name,
            password_hash=await asyncio.to_thread(ph.hash, secrets.token_hex(32)),
        )
        t = add(
            db, Template, name=name, r2_file_key=template, mapping_config_json=mapping
        )
        await db.flush()
        p = add(
            db,
            Project,
            id=pid,
            owner_id=owner.id,
            title=info.project,
            project_location="To confirm",
            gc_name="Shadow audit",
            client_template_id=t.id,
            bid_due_at=due,
            zone=info.zone,
            status="INTAKE",
            expected_files=len(sources),
            shadow_intake=meta,
        )
        await db.flush()
        for f in sources:
            add(
                db,
                ProjectFile,
                project_id=pid,
                uploaded_by_user_id=owner.id,
                upload_status="UPLOADED",
                current=True,
                **f,
            )
        audit(db, p, None, "SHADOW_SUBMITTED", nda_terms_acknowledged=True)
        notify(
            db,
            info.email,
            "Shadow audit received",
            f"Tracking ID {pid}. We confirm scope and the mutual NDA before review. Bid documents are private and excluded from AI training. Your status link expires in 30 days.",
            "/shadow-audit/status#" + status,
        )
        for to in {
            os.getenv("FOUNDER_ALERT_EMAIL") or os.getenv("CM_NOTIFY"),
            os.getenv("QA_QUEUE_EMAIL") or os.getenv("CM_NOTIFY"),
        }:
            notify(
                db,
                to,
                "Shadow audit awaiting NDA",
                f"{slug} · {info.company} · {info.name}, {info.role} · {info.email} · {info.bids} bids/month · due {info.due} {info.zone} · Div 31 interest {info.sitework}. Provision a named reviewer in this organization after qualification.",
                f"/workbench/projects/{pid}",
            )
        await db.commit()
    return dict(token=status, **shadow.tracker(pid, "INTAKE", meta))


@router.post("/status")
async def status(b: shadow.Token):
    await throttle("cm:shadow:read:" + key(b.token), 120, 600)
    try:
        org, pid = signing().loads(b.token, max_age=30 * 86400)
    except (BadData, ValueError):
        raise HTTPException(404, "Tracking link expired") from None
    async with session(org) as db:
        p = await one(db, Project, id=pid)
        if not p or not p.shadow_intake:
            raise HTTPException(404, "Tracking link expired")
        return shadow.tracker(pid, p.status, p.shadow_intake)
