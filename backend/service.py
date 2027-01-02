import asyncio
import os
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from celery import Celery

from . import fixtures as fx
from . import proposal
from . import release as rel
from .compiler import bundle, compile_excel, report, validate, verified, workbook
from .documents import Risk, analyze, assess, extract
from .quantities import feet, measure, rollup
from .store import Record, get, put, record, session, uid

CHECKS = [
    "Grid scale calibrated",
    "Imperial dimensions verified",
    "Structural notes cross-checked against specs",
    "Addenda reconciled",
    "Schedules checked",
    "Marked-up PDF uploaded",
    "Excel formulas intact",
    "Exclusions and RFIs reviewed",
]
FILES = {
    "marked": "01 Marked Plans.pdf",
    "excel": "02 Client Bid.xlsx",
    "report": "03 Margin Shield.pdf",
}


def process(d):
    pages = {}
    sheets = []
    rows = []
    for doc in d["docs"]:
        text, ss, rr = analyze(get(doc["id"]), doc, put)
        pages[doc["id"]] = text
        sheets += ss
        rows += rr
    if not sheets:
        raise ValueError("Drawings required")
    d.update(
        pages=pages,
        sheets=sheets,
        schedules=rows,
        risks=extract(d["docs"], pages),
        status="AI_READY_FOR_QA",
        progress=100,
    )
    return d


def ready_risks(d):
    for r in d["risks"]:
        if r["state"] == "dismissed":
            continue
        if (
            r["state"] != "approved"
            or not assess(r, d["pages"])["verified"]
            or not r["rfi"].strip()
        ):
            raise ValueError("Verify every active citation, RFI and approval")


def compile_bid(d, t):
    if not d.get("marked") or not d.get("roll"):
        raise ValueError("Upload a marked plan and Bluebeam quantities")
    ready_risks(d)
    if d["roll"]["warnings"]:
        raise ValueError("Resolve Bluebeam anomalies before compilation")
    excel = compile_excel(
        get(t["file"]), t["mapping"], t["sheet"], d["roll"], d["risks"], d["docs"]
    )
    d.update(
        excel=put(excel), report=put(report(d)), status="QA_VERIFICATION", formula=True
    )


def deliver(d, checks, grid, name):
    if (
        d["status"] != "QA_VERIFICATION"
        or not isinstance(checks, list)
        or len(checks) != 8
        or any(c is not True for c in checks)
    ):
        raise ValueError("All eight QA checks and compilation are mandatory")
    if not d.get("formula") or not all(d.get(k) for k in FILES) or not d.get("export"):
        raise ValueError("Incomplete deliverables")
    if (
        not name
        or not grid.partition("=")[0].strip()
        or not grid.partition("=")[2].strip()
    ):
        raise ValueError("Enter a named grid and dimension separated by =")
    feet(grid.partition("=")[2].strip())
    if not any(s["relevant"] for s in d["sheets"]) or not all(
        s["calibrated"]
        and s["scale"].strip()
        and s["number"].strip()
        and s["title"].strip()
        for s in d["sheets"]
        if s["relevant"]
    ):
        raise ValueError(
            "Calibrate every relevant sheet and complete its scale, number and title"
        )
    for s in d["schedules"]:
        measure(s["shape"], s["length"], s["width"], s["depth"])
    ready_risks(d)
    if not verified(d["risks"]) and not d.get("no_findings"):
        raise ValueError("Document the no-findings review")
    d["report"] = put(
        report(
            d,
            "Verified by " + name + "   /   " + grid + "   /   8 of 8 checks complete",
        )
    )
    d["bundle"] = put(
        bundle(
            {**{v: get(d[k]) for k, v in FILES.items()}, rel.RFI_FILE: rel.rfi_pdf(d)}
        )
    )
    d.update(
        grid=grid,
        checks=checks,
        signer=name,
        signed=datetime.now(timezone.utc).isoformat(),
        status="DELIVERED",
    )


def invalidate(d):
    for k in ("formula", "excel", "report", "bundle"):
        d.pop(k, None)
    d["status"] = "IN_QA_MEASUREMENT"


def parse_risk(r, pages):
    risk = Risk.model_validate(r).model_dump()
    risk["qualification"] = proposal.custom(r.get("qualification", ""))
    if not risk["title"].strip() or not risk["rfi"].strip():
        raise ValueError("Enter a finding and draft RFI")
    return assess({**risk, "id": r.get("id") or uid(), "state": "pending"}, pages)


def make_template(raw, sheet, mapping, name):
    validate(workbook(raw), mapping, sheet)
    return dict(file=put(raw), sheet=sheet, mapping=mapping, name=name)


async def seed(db):
    if await db.get(Record, "apex"):
        return
    src = fx.sources()
    t = make_template(
        src["Bid Template.xlsx"], "Concrete", fx.MAPPING, "Lone Star · Concrete Bid"
    )
    db.add(record("template", "Lone Star Concrete", t, "standard"))
    db.add(
        record(
            "template",
            "Northline Concrete",
            make_template(fx.template(), "Concrete", fx.MAPPING, "Northline · Bid"),
            "north",
        )
    )
    docs = [
        dict(id=put(src[n]), name=n, kind=k)
        for k, n in zip(["drawings", "specs", "addenda"], list(src)[:3])
    ]
    d = process(
        dict(
            title=fx.NAME,
            synthetic=True,
            gc="Summit Constructors",
            location="Dallas, TX",
            zone="CST",
            due=(datetime.now(timezone.utc) + timedelta(hours=38)).isoformat(),
            docs=docs,
            template="standard",
            notes="42,000 SF · Synthetic training bid",
            engineer="Morgan Ellis",
        )
    )
    d["sheets"][4].update(
        number="S3.01", title="Pier Details", scale=d["sheets"][1]["scale"]
    )
    d.update(
        roll=rollup(fx.CSV), marked=put(src["Marked Plans.pdf"]), export=put(fx.CSV)
    )
    db.add(record("project", "Lone Star Concrete", deepcopy(d), "review"))
    for sheet in d["sheets"]:
        sheet["calibrated"] = True
    for risk in d["risks"]:
        risk["state"] = "approved"
    compile_bid(d, t)
    deliver(d, [True] * 8, "S1.01 Grid A-B = 28'-0\"", "Morgan Ellis")
    db.add(record("project", "Lone Star Concrete", d, "apex"))
    await db.commit()


queue = Celery("cm", broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"))


async def index_project(id):
    async with session() as db:
        rec = await db.get(Record, id)
        if rec.data["status"] not in ["INTAKE", "PROCESSING_AI"]:
            return
        rec.data = {**rec.data, "status": "PROCESSING_AI", "progress": 25}
        await db.commit()
        try:
            rec.data = await asyncio.to_thread(process, deepcopy(rec.data))
        except Exception:
            rec.data = {
                **rec.data,
                "status": "INTAKE",
                "progress": 0,
                "error": "Indexing failed. Check PDF readability or provider configuration.",
            }
        await db.commit()


@queue.task
def run_index(id):
    asyncio.run(index_project(id))
