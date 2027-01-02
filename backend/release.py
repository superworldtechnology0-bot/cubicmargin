"""Release projections shared by the two independent persistence adapters."""

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import BytesIO
from xml.sax.saxutils import escape

from itsdangerous import BadData, URLSafeTimedSerializer
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle

from .compiler import FormulaOverwriteGuardError, validate, workbook
from .proposal import exclusions

RFI_FILE = "04 Pre-Bid RFIs.pdf"
TTL = 7 * 86400


def dry_run(raw, sheet, mapping, totals=None):
    w = workbook(raw)
    rows = []
    values = totals or {}
    for code, cell in mapping.items():
        before = ""
        state = "SAFE INPUT CELL"
        if sheet not in w.sheetnames:
            state = "SHEET NOT FOUND"
        else:
            try:
                validate(w, {code: cell}, sheet)
                if list(mapping.values()).count(cell) > 1:
                    state = "DUPLICATE TARGET"
            except FormulaOverwriteGuardError:
                state = "BLOCKED — CONTAINS FORMULA"
            except (ValueError, IndexError, KeyError, TypeError):
                state = "INVALID TARGET"
            if not state.startswith("INVALID"):
                value = w[sheet][cell].value
                before = "" if value is None else str(value)
        rows.append(
            dict(
                code=code,
                sheet=sheet,
                cell=cell,
                state=state,
                before=before,
                after=values.get(code),
            )
        )
    problems = []
    for ws in w:
        for c in ws._cells.values():
            if c.data_type in ("e", "f") and re.search(
                r"#(?:REF!|VALUE!)", str(c.value), re.I
            ):
                problems.append(f"{ws.title}!{c.coordinate} contains an Excel error")
        if ws.title.lower() in ("cm_spec_risk_log", "cm_quantity_backup"):
            problems.append("Reserved audit worksheet already exists")
    for code in values:
        if code not in mapping and not (
            code in ("REBAR_TONS", "REBAR_LBS")
            and {"REBAR_TONS", "REBAR_LBS"}.intersection(mapping)
        ):
            problems.append("Missing mapping for " + code)
    return dict(
        rows=rows,
        issues=problems,
        safe=bool(rows)
        and not problems
        and all(r["state"] == "SAFE INPUT CELL" for r in rows),
    )


def revisions(history, source, current):
    """Compare each complete, verified-unit export to the original takeoff."""
    kpi = current["kpi"]
    if source and "base" not in history:
        raise ValueError("Import the Rev 0 export first")
    if current.get("warnings"):
        return history
    if not source:
        return {"base": kpi, "changes": {}}
    delta = [
        format(Decimal(a) - Decimal(b), "+.2f")
        for a, b in zip(kpi, history["base"], strict=True)
    ]
    return {"base": history["base"], "changes": {**history["changes"], source: delta}}


def impacts(d):
    result = []
    for doc in d.get("docs", []):
        if doc["kind"] != "addenda":
            continue
        changes = []
        for risk in d.get("risks", []):
            if (
                risk["state"] == "dismissed"
                or risk["category"] != "ADDENDUM"
                or not risk.get("verified")
            ):
                continue
            for c in risk["citations"]:
                if c["file"] != doc["id"]:
                    continue
                m = re.search(r"\bfrom (.+?) to (.+?)(?: on |[.]$|$)", c["quote"], re.I)
                prior = next(
                    (x["quote"] for x in risk["citations"] if x["file"] != doc["id"]),
                    "Review Rev 0",
                )
                changes.append(
                    dict(
                        before=m[1] if m else prior,
                        after=m[2] if m else c["quote"],
                        ref=c["section"],
                        page=c["page"],
                    )
                )
        result.append(
            dict(
                name=doc["name"],
                id=doc["id"],
                changes=changes,
                delta=d.get("history", {}).get("changes", {}).get(doc["id"]),
            )
        )
    return result


def readiness(ss, rr, roll, signed):
    measured = [s for s in ss if s["relevant"]]
    citations = [
        r["verified"] for r in rr if r["state"] != "dismissed" for _ in r["citations"]
    ]
    return dict(
        measured=bool(roll and roll.get("rows")),
        calibrated=sum(bool(s["calibrated"]) for s in measured),
        sheets=len(measured),
        grounded=sum(citations),
        citations=len(citations),
        critical=sum("CRITICAL" in f for f in (roll or {}).get("warnings", [])),
        checks=8 if signed else 0,
    )


def pack(d):
    docs = {x["id"]: x for x in d["docs"]}
    rows = []
    for risk in d["risks"]:
        if (
            risk["state"] != "approved"
            or not risk.get("verified")
            or risk["category"]
            not in (
                "CONFLICT",
                "EXCLUSION",
                "ADDENDUM",
                "SCOPE_GAP_EXCLUSION",
                "SPEC_DRAWING_CONFLICT",
                "ADDENDUM_CHANGE",
            )
            or not risk.get("rfi", "").strip()
        ):
            continue
        drawing, specs = [], []
        for c in risk["citations"]:
            doc = docs[c["file"]]
            dest = drawing if doc["kind"] == "drawings" else specs
            dest.append(f"{doc['name']} · {c['section']} · p. {c['page']}")
        title = risk["title"]
        if risk.get("description") and risk["description"] != title:
            title += " — " + risk["description"]
        rows.append(
            [
                f"RFI-{len(rows) + 1:03d}",
                ", ".join(drawing) or "—",
                ", ".join(specs) or "—",
                title,
                risk["rfi"],
                risk.get("impact") or "Scope and schedule pending clarification.",
            ]
        )
    labels = [
        "Reference",
        "Drawing sheet",
        "Spec / addendum",
        "Discrepancy",
        "Proposed clarification",
        "Cost / schedule impact",
    ]
    email = [
        f"Subject: {d['title']} | Division 03 pre-bid RFIs",
        "",
        "Hello,",
        "",
        "Please confirm the following concrete scope items before bid close.",
        "",
    ]
    for row in rows:
        email.extend(
            [row[0]]
            + [
                f"{k}: {v}"
                for k, v in zip(labels[1:], row[1:], strict=True)
                if v != "—"
            ]
            + [""]
        )
    if not rows:
        email.append("No approved clarification requests.")
    return dict(
        rows=rows,
        columns=labels,
        exclusions=exclusions(d),
        email="\n".join(email + ["Thank you."]),
    )


def rfi_pdf(d):
    data = pack(d)
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(letter),
        leftMargin=32,
        rightMargin=32,
        topMargin=94,
        bottomMargin=46,
        title="CubicMargin Pre-Bid RFI Pack",
    )

    def header(c, _):
        c.setFillColor(colors.HexColor("#1D4ED8"))
        c.setFont("Helvetica-Bold", 11)
        c.drawString(32, 577, "CubicMargin    /    DIVISION 03")
        c.setFillColor(colors.HexColor("#0F172A"))
        c.setFont("Helvetica-Bold", 18)
        c.drawString(32, 550, "Pre-Bid Requests for Information")
        c.setFont("Helvetica", 10)
        c.drawString(32, 531, d["title"][:112])
        c.drawRightString(758, 22, f"PRE-CONSTRUCTION     /     {doc.page}")

    def row(values, first=False):
        return [
            Paragraph(
                escape(str(v)),
                ParagraphStyle(
                    "cell",
                    fontName="Helvetica-Bold" if first or i == 0 else "Helvetica",
                    fontSize=8.5,
                    leading=12,
                    textColor=colors.white if first else colors.HexColor("#0f172a"),
                ),
            )
            for i, v in enumerate(values)
        ]

    matrix = [row(data["columns"], True)] + [row(values) for values in data["rows"]]
    if not data["rows"]:
        matrix.append(
            row(["—", "—", "—", "No approved clarification requests.", "—", "—"])
        )
    t = LongTable(
        matrix, colWidths=[58, 104, 120, 154, 154, 124], repeatRows=1, splitInRow=1
    )
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e40af")),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#f1f5f9")],
                ),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story = [t]
    if data["exclusions"]:
        story.append(
            Paragraph(
                "Bid Proposal Exclusions &amp; Qualifications",
                ParagraphStyle(
                    "heading",
                    fontName="Helvetica-Bold",
                    fontSize=13,
                    spaceBefore=20,
                    spaceAfter=10,
                    keepWithNext=True,
                ),
            )
        )
        story.extend(
            Paragraph(
                escape(s),
                ParagraphStyle("qualification", fontSize=9, leading=13, spaceAfter=6),
            )
            for s in data["exclusions"]
        )
    doc.build(story, onFirstPage=header, onLaterPages=header)
    return buf.getvalue()


def issue(secret, org, pid, workspace=""):
    token = URLSafeTimedSerializer(secret, salt="executive-v1").dumps(
        [org, pid, secrets.token_urlsafe(32), workspace]
    )
    until = (datetime.now(timezone.utc) + timedelta(seconds=TTL)).isoformat()
    return token, {
        "digest": hashlib.sha256(token.encode()).hexdigest(),
        "expires": until,
    }


def decode_link(secret, token):
    try:
        return URLSafeTimedSerializer(secret, salt="executive-v1").loads(
            token, max_age=TTL
        )
    except (BadData, TypeError, ValueError) as exc:
        raise ValueError("Link expired or revoked") from exc


def authorized(state, token):
    return bool(
        state
        and secrets.compare_digest(
            state["digest"], hashlib.sha256(token.encode()).hexdigest()
        )
        and datetime.fromisoformat(state["expires"]) > datetime.now(timezone.utc)
    )


def executive(d):
    if d["status"] != "DELIVERED":
        raise ValueError("Delivery required")
    names = {x["id"]: x["name"] for x in d["docs"]}
    return dict(
        title=d["title"],
        location=d.get("location", ""),
        signer=d["signer"],
        signed=d["signed"],
        grid=d["grid"],
        kpi=d["roll"]["kpi"],
        risks=[
            dict(
                title=r["title"],
                severity=r["severity"],
                rfi=r["rfi"],
                sources=[
                    dict(
                        name=names[c["file"]],
                        section=c["section"],
                        page=c["page"],
                        quote=c["quote"],
                    )
                    for c in r["citations"]
                ],
            )
            for r in d["risks"]
            if r["state"] == "approved" and r["verified"]
        ],
    )
