"""Translate tenant-owned normalized records into the portal and workbench views."""

import asyncio
import hashlib
import json
import re
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import delete

from backend import proposal
from backend import release as rel
from backend.compiler import compile_excel, report
from backend.documents import Risk, assess, verify

from . import storage as store
from .bluebeam import rollup
from .database import add, audit, many, one, query
from .imperial import UNITS, feet, measure
from .models import (
    Job,
    Line,
    Mail,
    Parameter,
    Project,
    ProjectFile,
    RiskItem,
    Schedule,
    Sheet,
    Signoff,
    Template,
    User,
    ident,
    now,
)

CHECKS = [
    "Grid scale calibrated on all measured sheets",
    "Imperial units and conversions verified",
    "Structural notes reconciled with Division 03",
    "All addenda reconciled",
    "Schedules verified against plans",
    "Color-coded marked PDF and sheet references checked",
    "Client Excel formulas verified intact",
    "Exclusions and RFIs reviewed",
]
INPUTS = {"DRAWINGS": "drawings", "SPEC_BOOK": "specs", "ADDENDUM": "addenda"}
OUTPUTS = {
    "marked": ("QA_MARKED_PDF", "01 Marked Plans.pdf"),
    "excel": ("FINAL_EXCEL", "02 Client Bid.xlsx"),
    "report": ("FINAL_RISK_PDF", "03 Margin Shield.pdf"),
    "bundle": ("FINAL_ZIP", "CubicMargin.zip"),
}
REVIEW = {"BLUEBEAM_CSV", "BLUEBEAM_XFDF"}
CATEGORIES = {
    "PARAMETER": "SPEC_REQUIREMENT",
    "CONFLICT": "SPEC_DRAWING_CONFLICT",
    "DIV 01 TRAP": "DIV01_TRAP",
    "ADDENDUM": "ADDENDUM_CHANGE",
    "EXCLUSION": "SCOPE_GAP_EXCLUSION",
}
SHAPES = {
    "Wall footing": "FOOTING",
    "Spread footing": "FOOTING",
    "Grade beam": "GRADE_BEAM",
    "Slab": "SLAB",
    "Slab edge": "SLAB",
    "Round pier": "PIER_COLUMN",
    "Square pier": "PIER_COLUMN",
    "Rectangular pier": "PIER_COLUMN",
    "Wall": "WALL",
}


async def project(db, pid, lock=False):
    q = query(db, Project, id=str(pid))
    p = await db.scalar(q.with_for_update() if lock else q)
    if not p:
        raise HTTPException(404, "Project not found")
    return p


async def files(db, p):
    return list(
        (
            await db.scalars(
                query(
                    db,
                    ProjectFile,
                    project_id=p.id,
                    current=True,
                    upload_status="UPLOADED",
                ).order_by(ProjectFile.created_at)
            )
        ).all()
    )


def docs(rows):
    return [
        dict(id=f.id, name=f.original_filename, kind=INPUTS[f.file_category])
        for f in rows
        if f.file_category in INPUTS
    ]


def original(files, category):
    return next((f for f in files if f.file_category == category), None)


def shape(r):
    return dict(
        id=r.id,
        title=r.title,
        category=next(k for k, v in CATEGORIES.items() if v == r.item_type),
        severity=r.severity,
        description=r.description,
        impact=r.cost_impact_note,
        rfi=r.suggested_rfi,
        qualification=r.qualification,
        citations=r.citations,
        state=r.qa_status.lower(),
        verified=r.citation_verified,
    )


async def sheets(db, p):
    return list(
        (
            await db.scalars(
                query(db, Sheet, project_id=p.id).order_by(
                    Sheet.source_file_id, Sheet.page_number
                )
            )
        ).all()
    )


async def schedules(db, p):
    return list(
        (
            await db.scalars(
                query(db, Schedule, project_id=p.id).order_by(
                    Schedule.created_at, Schedule.id
                )
            )
        ).all()
    )


async def risks(db, p):
    return [
        shape(r)
        for r in (
            await db.scalars(
                query(db, RiskItem, project_id=p.id).order_by(RiskItem.created_at)
            )
        ).all()
    ]


async def summary(db, p, org):
    eng = (
        await one(db, User, id=p.assigned_qa_user_id) if p.assigned_qa_user_id else None
    )
    return dict(
        id=p.id,
        org=org.name,
        title=p.title,
        location=p.project_location,
        gc=p.gc_name,
        status=p.status,
        due=p.bid_due_at.isoformat(),
        zone=p.zone,
        engineer=eng.full_name if eng else "Unassigned",
        progress=p.progress,
    )


async def view(db, p, u, org):
    d = await summary(db, p, org)
    d["direct"] = True
    d["awaiting_nda"] = bool(p.shadow_intake.get("awaiting_nda"))
    rows = await files(db, p)
    d.update(
        docs=docs(rows),
        notes=p.client_notes,
        template=p.client_template_id,
        revision=p.revision,
        error=p.error_message,
    )
    ss = await sheets(db, p)
    rr = await risks(db, p)
    d["readiness"] = rel.readiness(
        [
            dict(relevant=s.is_relevant_to_trade, calibrated=s.scale_verified_by_qa)
            for s in ss
        ],
        rr,
        p.rollup_json,
        p.status == "DELIVERED",
    )
    d["share_until"] = p.executive_access.get("expires")
    if u.role == "CLIENT_USER" and p.status != "DELIVERED":
        return d
    d["risks"] = rr
    d["impacts"] = rel.impacts(dict(d, history=p.quantity_history))
    d["roll"] = p.rollup_json or None
    d["formula"] = p.formula_verified
    if p.status == "DELIVERED":
        sig = await one(db, Signoff, project_id=p.id)
        d.update(
            grid=sig.calibration_reference_grid,
            signer=sig.qa_engineer_name_snapshot,
            signed=sig.signed_off_at.isoformat(),
        )
    if u.role == "CLIENT_USER":
        d["risks"] = [r for r in d["risks"] if r["state"] == "approved"]
        return d
    if p.status in ("INTAKE", "PROCESSING_AI"):
        return d
    lookup = {s.id: s for s in ss}
    d.update(
        marked=bool(original(rows, "QA_MARKED_PDF")),
        export=any(f.file_category in REVIEW for f in rows),
        waste=p.rollup_json.get("waste", ""),
        lap=p.rollup_json.get("lap", "12"),
    )
    d["sheets"] = [
        dict(
            id=s.id,
            file=s.source_file_id,
            page=s.page_number,
            number=s.sheet_number,
            title=s.sheet_title,
            scale=s.printed_scale,
            type=s.pdf_type,
            relevant=s.is_relevant_to_trade,
            calibrated=s.scale_verified_by_qa,
            block="block-" + s.id,
            split="sheet-" + s.id,
            thumb="thumb-" + s.id,
            vertical="vertical-" + s.id if s.vertical_crop_key else None,
            note=s.qa_calibration_note,
            discipline=s.discipline,
            date=s.revision_date,
        )
        for s in ss
    ]
    d["schedules"] = [
        dict(
            **r.rows_json[0],
            file=lookup[r.drawing_sheet_id].source_file_id,
            page=lookup[r.drawing_sheet_id].page_number,
            crop="schedule-" + r.id,
            verified=r.qa_verified,
        )
        for r in await schedules(db, p)
    ]
    return d


async def pageset(db, p):
    return {
        f.id: json.loads(
            await asyncio.to_thread(store.get, p.organization_id, f.pages_key)
        )
        for f in await files(db, p)
        if f.pages_key
    }


async def save_risk(db, p, b, pages, sources, user=None, old=None):
    parsed = Risk.model_validate(b).model_dump()
    if not parsed["rfi"].strip() or not parsed["title"].strip():
        raise ValueError("Enter a finding and RFI")
    names = {f["id"]: f["name"] for f in sources}
    if any(
        c["file"] not in names or not c["quote"].strip() or not c["section"].strip()
        for c in parsed["citations"]
    ):
        raise ValueError("Cite a source document from this project")
    r = assess(parsed, pages)
    if r["category"] == "CONFLICT" and len({c["file"] for c in r["citations"]}) < 2:
        raise ValueError("Cite both the drawings and the specification")
    c = r["citations"][0]
    for item in r["citations"]:
        item["source_doc_name"] = names[item["file"]]
    item_type = CATEGORIES.get(r["category"], "SCOPE_GAP_EXCLUSION")
    risk = old or add(db, RiskItem, project_id=p.id, id=ident())
    impact = b.get("impact") or {
        "CONFLICT": "Confirm governing material before quoting.",
        "ADDENDUM": "Reconcile affected quantities and reinforcement against the latest revision.",
        "DIV 01 TRAP": "Allow for contractual scope and schedule exposure.",
    }.get(r["category"], "Confirm scope before placing the order.")
    desc = b.get("description") or c["quote"]
    match = re.search(r"from (.*?) to (.*?)(?: on |\.$|$)", c["quote"], re.I)
    if item_type == "ADDENDUM_CHANGE" and match:
        desc = f"Before: {match[1]} → After: {match[2]}"
    for k, v in dict(
        item_type=item_type,
        severity=r["severity"],
        title=r["title"],
        description=desc,
        cost_impact_note=impact,
        qualification=proposal.custom(b.get("qualification", "")) if user else "",
        suggested_rfi=r["rfi"],
        source_doc_name=names[c["file"]],
        source_file_id=c["file"],
        source_ref=c["section"],
        source_page_number=c["page"],
        verbatim_quote=c["quote"],
        citation_verified=r["verified"],
        citations=r["citations"],
        qa_status="EDITED" if user else "PENDING",
        qa_edited_by_user_id=user,
    ).items():
        setattr(risk, k, v)
    await db.flush()
    param = await one(db, Parameter, project_id=p.id, risk_id=risk.id)
    if item_type == "SPEC_REQUIREMENT":
        param = param or add(db, Parameter, project_id=p.id, risk_id=risk.id)
        param.source_file_id = c["file"]
        param.csi_section = c["section"]
        param.parameter_key = r["title"]
        param.extracted_value = c["quote"]
        param.page_number = c["page"]
        param.verbatim_quote = c["quote"]
        param.citation_verified = r["verified"]
        param.qa_status = risk.qa_status
    elif param:
        await db.delete(param)


async def invalidate(db, p):
    p.status = "IN_QA_MEASUREMENT"
    p.formula_verified = False
    for f in await files(db, p):
        if f.file_category.startswith("FINAL_"):
            f.current = False


async def calculate(db, p, waste=None, lap="12"):
    rows = await files(db, p)
    f = next((f for f in rows if f.file_category in REVIEW), None)
    if not f:
        return
    ss = await sheets(db, p)
    marks = [s.rows_json[0] for s in await schedules(db, p)]
    valid = {s.sheet_number.strip().upper() for s in ss if s.is_relevant_to_trade}
    data = await asyncio.to_thread(store.get, p.organization_id, f.r2_key)
    result = await asyncio.to_thread(rollup, data, waste, lap, marks, valid)
    await db.execute(
        delete(Line).filter_by(organization_id=p.organization_id, project_id=p.id)
    )
    for line in result.pop("lines"):
        inputs = line["inputs"]
        code = line["code"]
        unit = UNITS.get(code)
        field = {
            "CY": "computed_cy",
            "SF": "computed_sf",
            "SFCA": "computed_sfca",
            "LF": "computed_lf",
            "LBS": "computed_rebar_lbs",
            "EA": "computed_count",
        }.get(unit)
        value = int(Decimal(line["value"])) if unit == "EA" else Decimal(line["value"])
        add(
            db,
            Line,
            project_id=p.id,
            source_import_file_id=f.id,
            sheet_number=line["sheet"],
            bluebeam_label=line["label"],
            canonical_code=code,
            csi_division="03",
            description=line["label"],
            element_type=line["element"],
            raw_imperial_inputs_json=inputs,
            waste_factor_pct=Decimal(line["waste"]),
            anomaly_flags_json=line["flags"],
            **({field: value} if field else {}),
        )
    p.quantity_history = rel.revisions(p.quantity_history, f.revision_label, result)
    p.rollup_json = dict(result, waste=waste or "", lap=lap, source=f.revision_label)


async def output(db, p, u, key, raw):
    category, name = OUTPUTS[key]
    for f in await files(db, p):
        if f.file_category == category:
            f.current = False
    await db.flush()
    ext = name.split(".")[-1]
    if key == "bundle":
        loc, size, digest = await asyncio.to_thread(
            store.put_bundle, p.organization_id, p.id, raw
        )
    else:
        loc = await asyncio.to_thread(store.put, p.organization_id, p.id, raw, ext)
        size, digest = len(raw), hashlib.sha256(raw).hexdigest()
    return add(
        db,
        ProjectFile,
        project_id=p.id,
        file_category=category,
        original_filename=name,
        upload_status="UPLOADED",
        r2_key=loc,
        file_size_bytes=size,
        sha256_hash=digest,
        uploaded_by_user_id=u.id,
        current=True,
        content_type=store.MIME[ext],
        page_count=1 if key == "report" else None,
    )


async def release_inputs(db, p):
    rows = await files(db, p)
    if not original(rows, "QA_MARKED_PDF") or not any(
        f.file_category in REVIEW for f in rows
    ):
        raise ValueError("Upload marked plans and Revu measurements")
    if not p.rollup_json.get("rows") or p.rollup_json.get("warnings"):
        raise ValueError("Resolve quantity warnings and recalculate")
    rr = await risks(db, p)
    pages = await pageset(db, p)
    active = [r for r in rr if r["state"] != "dismissed"]
    if not active and not p.review_notes.strip():
        raise ValueError("Record the no-findings review")
    if any(
        r["state"] != "approved"
        or not r["verified"]
        or not r["rfi"].strip()
        or not r["citations"]
        or not all(verify(c, pages) for c in r["citations"])
        for r in active
    ):
        raise ValueError("Verify and resolve all citations and RFIs")
    return dict(title=p.title, docs=docs(rows), risks=active)


async def accessible_template(db, template):
    t = await one(db, Template, id=template)
    if not t:
        raise HTTPException(404, "Template not found")
    held = (
        query(db, Project, client_template_id=t.id)
        .where(Project.shadow_intake["awaiting_nda"].as_boolean().is_(True))
        .limit(1)
    )
    if await db.scalar(held):
        raise HTTPException(403, "Signed mutual NDA required")
    return t


async def compile_bid(db, p, u, template, notes):
    t = await accessible_template(db, template)
    p.review_notes = notes
    content = await release_inputs(db, p)
    raw = await asyncio.to_thread(store.get, p.organization_id, t.r2_file_key)
    config = t.mapping_config_json
    excel = await asyncio.to_thread(
        compile_excel,
        raw,
        config["mapping"],
        config["sheet"],
        p.rollup_json,
        content["risks"],
        content["docs"],
    )
    pdf = report(content)
    await output(db, p, u, "excel", excel)
    await output(db, p, u, "report", pdf)
    p.client_template_id = t.id
    p.status = "QA_VERIFICATION"
    p.formula_verified = True
    add(
        db,
        Job,
        project_id=p.id,
        job_type="COMPILE_DELIVERABLES",
        status="SUCCEEDED",
        progress_pct=100,
        started_at=now(),
        completed_at=now(),
        metrics_json={"formula_verified": True, "rows": len(p.rollup_json["rows"])},
    )


def notify(db, to, subject, text, path):
    if to:
        add(db, Mail, recipient=to, subject=subject, body=text, link=path)


async def deliver(db, p, u, checks, grid, notes):
    if u.role != "QA_ENGINEER":
        raise HTTPException(403, "A named QA engineer must sign")
    if (
        p.status != "QA_VERIFICATION"
        or not p.formula_verified
        or not isinstance(checks, list)
        or len(checks) != 8
        or not all(x is True for x in checks)
    ):
        raise ValueError("Compile and complete all eight QA checks")
    prefix, sep, dim = grid.partition("=")
    if not prefix.strip() or not sep or not dim.strip():
        raise ValueError("Record an imperial grid reference and dimension")
    feet(dim)
    if not u.full_name.strip():
        raise ValueError("A named QA engineer must sign")
    ss = [s for s in await sheets(db, p) if s.is_relevant_to_trade]
    if not ss or not all(
        s.scale_verified_by_qa
        and s.sheet_number.strip()
        and s.sheet_title.strip()
        and s.printed_scale.strip()
        for s in ss
    ):
        raise ValueError("Calibrate every relevant sheet")
    for s in await schedules(db, p):
        if not s.qa_verified:
            raise ValueError("Verify every schedule")
        for row in s.rows_json:
            measure(row["shape"], row["length"], row["width"], row["depth"])
    lines = await many(db, Line, project_id=p.id)
    if not lines or any(
        line_item.anomaly_flags_json
        or line_item.sheet_number not in {s.sheet_number.upper().strip() for s in ss}
        for line_item in lines
    ):
        raise ValueError("Resolve takeoff anomalies and measured sheet references")
    content = await release_inputs(db, p)
    rows = await files(db, p)
    for key in ("marked", "excel", "report"):
        f = original(rows, OUTPUTS[key][0])
        if (
            not f
            or (await asyncio.to_thread(store.head, p.organization_id, f.r2_key))[
                "ContentLength"
            ]
            != f.file_size_bytes
        ):
            raise ValueError("Missing or changed deliverable")
    pdf = report(
        content, f"Verified by {u.full_name}   /   {grid}   /   8 of 8 checks complete"
    )
    final_report = await output(db, p, u, "report", pdf)
    entries = [
        (OUTPUTS[k][1], original(rows, OUTPUTS[k][0])) for k in ("marked", "excel")
    ]
    entries.append((OUTPUTS["report"][1], final_report))
    appendix = await asyncio.to_thread(rel.rfi_pdf, content)
    entries.append((rel.RFI_FILE, appendix))
    await output(db, p, u, "bundle", entries)
    for line_item in lines:
        line_item.qa_verified = True
    add(
        db,
        Signoff,
        project_id=p.id,
        qa_engineer_user_id=u.id,
        qa_engineer_name_snapshot=u.full_name,
        calibration_reference_grid=grid,
        checklist_json=checks,
        final_notes=notes,
    )
    p.status = "DELIVERED"
    p.assigned_qa_user_id = u.id
    audit(db, p, u.id, "DELIVERED", checks=checks, grid=grid)
    owner = await one(db, User, id=p.owner_id, is_active=True)
    if owner or p.shadow_intake:
        cy, form, tons = p.rollup_json["kpi"]
        notify(
            db,
            owner.email if owner else p.shadow_intake["email"],
            "Your concrete bid is ready",
            f"{p.title} · {cy} CY · {form} SFCA · {tons} TONS · {len(content['risks'])} findings. Signed by {u.full_name}.",
            f"/portal/projects/{p.id}",
        )
