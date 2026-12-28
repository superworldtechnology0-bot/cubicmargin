"""Durable job records, idempotent Celery dispatch, and tenant-scoped mail outbox."""

import asyncio
import html
import json
import os
from datetime import timedelta

import resend
from celery import Celery
from sqlalchemy import select

from backend.documents import analyze, extract

from . import storage
from .database import MODE, add, audit, engine, one, query, session
from .models import Job, Mail, Organization, Project, Schedule, Sheet, ident, now
from .workflow import SHAPES, docs, files, notify, save_risk

queue = Celery("engine", broker=os.environ["REDIS_URL"])
queue.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    task_time_limit=3200,
    broker_connection_retry_on_startup=True,
    beat_schedule={"recover-and-notify": {"task": "cm.sweep", "schedule": 45.0}},
)
TYPES = ["SPLIT_INDEX", "SCHEDULE_EXTRACT", "SPEC_AUDIT", "ADDENDUM_DIFF"]


def enqueue(db, p):
    p.status = "PROCESSING_AI"
    p.progress = 2
    p.error_message = None
    for kind in TYPES:
        add(db, Job, project_id=p.id, job_type=kind, status="QUEUED")


def start(org, pid):
    try:
        process.delay(org, pid)
    except Exception:
        pass  # The persistent queue scanner retries unclaimed rows.


async def pending(db, pid):
    return list(
        (
            await db.scalars(
                query(db, Job, project_id=pid)
                .where(Job.status.in_(["RUNNING", "QUEUED"]))
                .with_for_update()
            )
        ).all()
    )


def extract_file(org, pid, f, doc, metrics):
    def store(raw):
        return storage.put(org, pid, raw, "pdf" if raw.startswith(b"%PDF") else "png")

    with storage.materialize(org, f.r2_key) as (path, digest):
        if digest != f.sha256_hash:
            raise ValueError("Original file has changed")
        text, ss, rows = analyze(path, doc, store, metrics)
    return text, ss, rows, storage.put(org, pid, json.dumps(text).encode(), "json")


async def index(org, pid):
    async with session(org) as db:
        p = await db.scalar(query(db, Project, id=pid).with_for_update())
        if not p or p.status != "PROCESSING_AI":
            return
        jobs = await pending(db, pid)
        if not jobs or any(j.status == "RUNNING" for j in jobs):
            return
        for j in jobs:
            j.status = "RUNNING"
            j.started_at = now()
            j.progress_pct = 5
        p.progress = 8
        inputs = await files(db, p)
        sources = docs(inputs)
        await db.commit()
        pages = {}
        metrics = {}
        schedule_metrics = {}
        batches = []
        try:
            for i, doc in enumerate(sources):
                f = next(f for f in inputs if f.id == doc["id"])
                text, ss, rr, key = await asyncio.to_thread(
                    extract_file, org, pid, f, doc, schedule_metrics
                )
                pages[f.id] = text
                batches.append((f, ss, rr, key))
                p.progress = 10 + 55 * (i + 1) // len(sources)
                for j in jobs:
                    if j.job_type in TYPES[:2]:
                        j.progress_pct = 100 * (i + 1) // len(sources)
                await db.commit()
            findings = await asyncio.to_thread(extract, sources, pages, metrics)
            for f, ss, rr, key in batches:
                f.pages_key = key
                mapping = {}
                for s in ss:
                    row = add(
                        db,
                        Sheet,
                        id=ident(),
                        project_id=pid,
                        source_file_id=f.id,
                        page_number=s["page"],
                        r2_single_page_key=s["split"],
                        r2_thumbnail_key=s["thumb"],
                        r2_titleblock_crop_key=s["block"],
                        vertical_crop_key=s["vertical"],
                        pdf_type=s["type"],
                        sheet_number=s["number"],
                        sheet_title=s["title"],
                        discipline=s["discipline"],
                        printed_scale=s["scale"],
                        revision_date=s["date"],
                        confidence_score="0.90" if s["scale"] else "0.20",
                    )
                    mapping[s["page"]] = row.id
                await db.flush()
                for r in rr:
                    add(
                        db,
                        Schedule,
                        project_id=pid,
                        drawing_sheet_id=mapping[r["page"]],
                        schedule_type=SHAPES[r["shape"]],
                        r2_crop_key=r["crop"],
                        rows_json=[
                            {
                                k: r[k]
                                for k in (
                                    "mark",
                                    "length",
                                    "width",
                                    "depth",
                                    "shape",
                                    "rebar",
                                    "unit",
                                    "warning",
                                )
                                if k in r
                            }
                        ],
                        confidence_score="0.30" if r.get("warning") else "0.85",
                    )
            for finding in findings:
                await save_risk(db, p, finding, pages, sources)
            for j in jobs:
                j.status = "SUCCEEDED"
                j.completed_at = now()
                j.progress_pct = 100
                j.metrics_json = {
                    "SPEC_AUDIT": dict(metrics, findings=len(findings)),
                    "SCHEDULE_EXTRACT": dict(
                        schedule_metrics, rows=sum(len(x[2]) for x in batches)
                    ),
                    "ADDENDUM_DIFF": {
                        "changes": sum(r["category"] == "ADDENDUM" for r in findings)
                    },
                    "SPLIT_INDEX": {"pages": sum(map(len, pages.values()))},
                }[j.job_type]
            p.progress = 100
            p.status = "AI_READY_FOR_QA"
            p.revision += 1
            notify(
                db,
                os.getenv("CM_NOTIFY"),
                "Civil review requested",
                p.title + " is ready for measurement.",
                f"/workbench/projects/{pid}",
            )
            audit(
                db, p, None, "INDEXED", documents=len(sources), findings=len(findings)
            )
            await db.commit()
        except Exception as error:
            await db.rollback()
            p = await one(db, Project, id=pid)
            p.status = "INTAKE"
            p.progress = 0
            p.error_message = "Indexing failed. Review document quality and provider settings, then retry."
            for j in await pending(db, pid):
                j.status = "FAILED"
                j.error_message = type(error).__name__
                j.completed_at = now()
                if j.job_type == "SPEC_AUDIT":
                    j.metrics_json = metrics
            audit(db, p, None, "INDEX_FAILED", reason=type(error).__name__)
            await db.commit()
            raise RuntimeError("Indexing failed; inspect job status") from None


def send(m):
    resend.api_key = os.environ["RESEND_API_KEY"]
    link = html.escape(os.environ["WEB_ORIGIN"].rstrip("/") + m.link, quote=True)
    body = f'<main style="font:16px Arial;color:#0f172a"><h2 style="color:#1d4ed8">CubicMargin</h2><h3>{html.escape(m.subject)}</h3><p>{html.escape(m.body)}</p><a href="{link}">Open secure workspace</a><p>Division 03 · Commercial concrete</p></main>'
    resend.Emails.send(
        {
            "from": os.environ["CM_FROM"],
            "to": [m.recipient],
            "subject": "CubicMargin · " + m.subject,
            "html": body,
        },
        {"idempotency_key": "cm-" + m.id},
    )


async def sweep():
    async with session() as db:
        ids = list((await db.scalars(select(Organization.id))).all())
    for org in ids:
        async with session(org) as db:
            queued = set()
            for j in (
                await db.scalars(
                    query(db, Job)
                    .where(Job.status.in_(["QUEUED", "RUNNING"]))
                    .with_for_update(skip_locked=True)
                )
            ).all():
                if j.status == "QUEUED" or j.started_at < now() - timedelta(hours=1):
                    j.status = "QUEUED"
                    queued.add(j.project_id)
            await db.commit()
            for pid in queued:
                start(org, pid)
            if MODE == "production":
                out = (
                    await db.scalars(
                        query(db, Mail, sent_at=None)
                        .where(Mail.attempts < 8)
                        .limit(20)
                        .with_for_update(skip_locked=True)
                    )
                ).all()
                for msg in out:
                    msg.attempts += 1
                    try:
                        await asyncio.to_thread(send, msg)
                        msg.sent_at = now()
                    except Exception:
                        continue
                await db.commit()


async def run(job):
    try:
        await job
    finally:
        await engine.dispose()


@queue.task(name="cm.process")
def process(org, pid):
    asyncio.run(run(index(org, pid)))


@queue.task(name="cm.sweep")
def scan():
    asyncio.run(run(sweep()))
