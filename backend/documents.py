import base64
import os
import re
import unicodedata
import uuid
from io import BytesIO
from typing import Literal

import fitz
import pdfplumber
from pydantic import BaseModel, Field

from apps.engine import ai
from apps.engine.imperial import measure

HEADER = re.compile(r"(?im)^(?:\s*SECTION\s+)?(\d\d)\s+(\d\d)\s+(\d\d)\b")


def chunks(text):
    hits = list(HEADER.finditer(text))
    out = []
    for i, h in enumerate(hits):
        part = text[
            h.start() : hits[i + 1].start() if i + 1 < len(hits) else None
        ].strip()
        if h[1] in ("00", "01", "03") or (
            h[1] in ("07", "31")
            and re.search(
                r"concrete|slab|vapor|waterproof|foundation|footing", part, re.I
            )
        ):
            out.append(part)
    return out


def clean(s):
    value = (
        unicodedata.normalize("NFKC", s)
        .replace("\u00ad", "")
        .replace("’", "'")
        .replace("“", '"')
        .replace("”", '"')
    )
    return " ".join(value.split())


def verify(citation, pages):
    file_pages = pages.get(citation.get("file"), {})
    p = file_pages.get(str(citation.get("page")))
    quote = clean(citation.get("quote", ""))
    section = citation.get("section", "").strip()
    if not p:
        return False
    reference = clean(section).lower()
    found = reference in clean(p).lower()
    # Continuation pages inherit only the immediately preceding CSI section.
    if (
        not found
        and re.fullmatch(r"\d{2} \d{2} \d{2}", reference)
        and not HEADER.search(p)
    ):
        for n in range(int(citation["page"]) - 1, 0, -1):
            prior = list(HEADER.finditer(file_pages.get(str(n), "")))
            if prior:
                found = " ".join(prior[-1].groups()) == reference
                break
    return bool(p and quote and section and quote in clean(p) and found)


def _vision(raw, model, metrics):
    # Retain the original high-DPI evidence for QA. Bound the model input independently.
    if (
        len(raw) > 3_500_000
        or max(int.from_bytes(raw[i : i + 4], "big") for i in (16, 20)) > 7500
    ):
        from PIL import Image

        with Image.open(BytesIO(raw)) as im:
            im.thumbnail((3000, 3000))
            im = im.convert("L")
            while True:
                buf = BytesIO()
                im.save(buf, format="PNG")
                raw = buf.getvalue()
                if len(raw) <= 3_500_000:
                    break
                im.thumbnail((im.width * 3 // 4, im.height * 3 // 4))
    result, n, m = ai.request("", model, base64.b64encode(raw).decode())
    ai.record(metrics, n, m)
    return result


def _schedule_regions(page, metrics):
    # A scanned sheet can have no native table edges at all.
    rect = page.rect
    factor = 1650 / max(rect.width, rect.height)
    pix = page.get_pixmap(matrix=fitz.Matrix(factor, factor))
    try:
        layout = _vision(pix.tobytes("png"), ai.Layout, metrics)
    finally:
        del pix
    if len(layout.regions) > 30:
        raise ValueError("Too many schedule regions on one sheet")
    seen = set()
    for r in layout.regions:
        if not (0 <= r.left < r.right <= 1000 and 0 <= r.top < r.bottom <= 1000):
            raise ValueError("Invalid schedule region")
        box = (r.left, r.top, r.right, r.bottom)
        if box in seen:
            continue
        seen.add(box)
        yield tuple(
            v * (rect.width if i % 2 == 0 else rect.height) / 1000
            for i, v in enumerate(box)
        )


def analyze(data, doc, put, metrics=None):
    pages = {}
    sheets = []
    schedules = []
    with (
        fitz.open(stream=data, filetype="pdf")
        if isinstance(data, bytes)
        else fitz.open(data, filetype="pdf")
    ) as pdf:
        if not len(pdf) or pdf.needs_pass:
            raise ValueError("Use an unlocked PDF with at least one page")
        for index, page in enumerate(pdf):
            text = page.get_text()
            number = index + 1
            pages[str(number)] = text
            if doc["kind"] != "drawings":
                continue
            rect = page.rect

            live = (
                metrics is not None and os.getenv("AI_PROVIDER", "offline") != "offline"
            )

            def render(area, dpi=260, source=page, rect=rect):
                clip = fitz.Rect(*area) & rect
                if clip.is_empty or clip.width * clip.height > 1700000:
                    raise ValueError("Crop area exceeds review limits")
                pix = source.get_pixmap(dpi=dpi, clip=clip)
                try:
                    return pix.tobytes("png")
                finally:
                    del pix

            code = re.search(r"\b[SAC]\d+[.\-]\d+[A-Z]?\b", text)
            scale = re.search(r"Scale:\s*([^|\n]+)", text, re.I)
            lines = [line for line in text.splitlines() if line.strip()]
            single = fitz.open()
            single.insert_pdf(pdf, from_page=index, to_page=index)
            try:
                split = put(single.tobytes(deflate=True))
            finally:
                single.close()
            paths = len(page.get_drawings())
            has_image = any(
                fitz.Rect(im["bbox"]).get_area() > rect.get_area() * 0.15
                for im in page.get_image_info()
            )
            native = len(text.strip()) > 40 or paths > 30
            date = re.search(
                r"(?i)(?:rev(?:ision)?|date)[: ]+(\d{1,4}[-/]\d{1,2}[-/]\d{1,4})", text
            )
            thumb = page.get_pixmap(
                matrix=fitz.Matrix(
                    460 / max(rect.width, rect.height),
                    460 / max(rect.width, rect.height),
                )
            )
            try:
                thumbnail = put(thumb.tobytes("png"))
            finally:
                del thumb
            block = render(
                [rect.width * 0.45, rect.height * 0.82, rect.width, rect.height]
            )
            vertical = None
            if not (scale and code):
                vertical = render([rect.width * 0.87, 0, rect.width, rect.height])
            sheet = {
                "file": doc["id"],
                "page": number,
                "number": code.group() if code else f"Sheet {number}",
                "title": lines[3] if len(lines) > 3 else "Review title block",
                "scale": scale[1].strip() if scale else "",
                "type": "HYBRID"
                if native and has_image
                else "VECTOR"
                if native
                else "RASTER",
                "thumb": thumbnail,
                "vertical": put(vertical) if vertical else None,
                "discipline": code[0][0] if code else "Review",
                "date": date[1] if date else None,
                "routing": "SCHEDULES"
                if "SCHEDULE" in text.upper()
                else "GENERAL STRUCTURAL NOTES"
                if "GENERAL" in text.upper() and "NOTES" in text.upper()
                else "PLAN",
                "relevant": True,
                "calibrated": False,
                "split": split,
                "block": put(block),
            }
            if live and (vertical or has_image or not date):
                fields = {}
                for raw in (block, vertical):
                    if not raw:
                        continue
                    title = _vision(raw, ai.TitleBlock, metrics)
                    for field, value in title.model_dump().items():
                        if value.strip():
                            fields.setdefault(field, value.strip()[:200])
                    if all(k in fields for k in ("number", "title", "scale")):
                        break
                if "revision_date" in fields:
                    fields["date"] = fields.pop("revision_date")
                sheet.update(fields)
                heading = sheet["title"].upper()
                if "SCHEDULE" in heading:
                    sheet["routing"] = "SCHEDULES"
                elif "STRUCTURAL" in heading and "NOTES" in heading:
                    sheet["routing"] = "GENERAL STRUCTURAL NOTES"
                if metrics is not None:
                    metrics[sheet["routing"]] = metrics.get(sheet["routing"], 0) + 1
                del raw
            del block, vertical
            sheets.append(sheet)
            if re.search("schedule", text, re.I):
                with pdfplumber.open(
                    BytesIO(data) if isinstance(data, bytes) else data, pages=[number]
                ) as src:
                    for table in src.pages[0].find_tables():
                        rows = table.extract()
                        if not rows or not all(
                            k in rows[0] for k in ["Mark", "Length", "Width", "Depth"]
                        ):
                            continue
                        img = put(render(table.bbox, 300))
                        for row in rows[1:]:
                            cells = dict(zip(rows[0], row))
                            mark = cells.get("Mark") or ""
                            schedules.append(
                                {
                                    "mark": mark,
                                    "length": cells["Length"],
                                    "width": cells["Width"],
                                    "depth": cells["Depth"],
                                    "rebar": cells.get("Reinforcement", ""),
                                    "shape": "Square pier"
                                    if mark.startswith("P")
                                    else "Wall footing"
                                    if mark.startswith("WF")
                                    else "Grade beam"
                                    if mark.startswith("GB")
                                    else "Slab"
                                    if mark.startswith("SL")
                                    else "Wall"
                                    if mark.startswith("W")
                                    else "Spread footing",
                                    "crop": img,
                                    "file": doc["id"],
                                    "page": number,
                                }
                            )
            if (
                live
                and (sheet["routing"] == "SCHEDULES" or has_image or not native)
                and not any(row["page"] == number for row in schedules)
            ):
                regions = (
                    [] if not native else [t.bbox for t in page.find_tables().tables]
                )
                if not regions or has_image:
                    detected = list(_schedule_regions(page, metrics))
                    regions = detected or regions
                for bbox in regions:
                    raw = render(bbox, 300)
                    table = _vision(raw, ai.Table, metrics)
                    if not table.rows:
                        continue
                    img = put(raw)
                    for row in table.rows:
                        schedules.append(
                            dict(
                                **row.model_dump(),
                                crop=img,
                                file=doc["id"],
                                page=number,
                            )
                        )
            for row in schedules:
                if row["page"] == number:
                    try:
                        row["unit"] = measure(
                            row["shape"], row["length"], row["width"], row["depth"]
                        )
                    except ValueError as exc:
                        row["warning"] = str(exc)
            del render, page
    return pages, sheets, schedules


class Cite(BaseModel):
    file: str
    page: int = Field(gt=0)
    section: str
    quote: str


class Risk(BaseModel):
    title: str
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "INFO"]
    category: str
    rfi: str
    citations: list[Cite] = Field(min_length=1)


def assess(risk, pages):
    for c in risk["citations"]:
        if not verify(c, pages):
            candidates = [{**c, "page": c["page"] + offset} for offset in [-1, 1]]
            hits = [x for x in candidates if verify(x, pages)]
            if len(hits) == 1:
                c.update(hits[0])
    risk["verified"] = bool(risk["citations"]) and all(
        verify(c, pages) for c in risk["citations"]
    )
    return risk


def extract(docs, pages, metrics=None):
    risks = []
    strengths = {}
    baseline = {}
    context = []

    def add(title, category, rfi, cites, sev="HIGH"):
        risks.append(
            dict(title=title, category=category, rfi=rfi, citations=cites, severity=sev)
        )

    for d in sorted(docs, key=lambda d: d["kind"] == "addenda"):
        current = ""
        for n, text in pages[d["id"]].items():
            if d["kind"] == "specs":
                if not HEADER.search(text) and current and text.strip():
                    text = "SECTION " + current + "\n" + text
                headers = list(HEADER.finditer(text))
                if headers:
                    current = " ".join(headers[-1].groups())
                text = "\n".join(chunks(text))
            if not text.strip():
                continue
            context.append(f"file {d['id']} | {d['name']} | page {n}\n{text}")
            sec = re.search(
                r"\b(?:(?:0[0137]|31)\s?\d\d\s?\d\d|[SCA]\d+[.-]\d+)\b", text
            )
            for line in text.splitlines():
                if not line.strip():
                    continue
                if d["kind"] == "specs" and HEADER.search(line):
                    sec = re.search(r"\b(?:0[0137]|31)\s+\d\d\s+\d\d\b", line)
                c = {
                    "file": d["id"],
                    "section": sec.group() if sec else "Review section",
                    "page": int(n),
                    "quote": line.strip(),
                }
                strength = re.search(r"([\d,]+)\s*PSI", line, re.I)
                element = re.search(
                    r"\b(slab|footing|wall|pier|column|grade beam|SOG)s?\b", line, re.I
                )
                if strength and element:
                    subject = element[1].lower().replace("sog", "slab")
                    strengths.setdefault(subject, {})[d["kind"]] = (strength[1], c)
                if d["kind"] != "addenda":
                    baseline.setdefault(c["section"], []).append(c)
                terms = re.findall(
                    r"mock-?up|liquidated damages|retainage|prevailing wage",
                    line.lower(),
                )
                if terms:
                    add(
                        "Contract requirement · " + " and ".join(dict.fromkeys(terms)),
                        "DIV 01 TRAP",
                        "Confirm applicability, acceptance criteria and responsible party for this requirement.",
                        [c],
                    )
                if (
                    d["kind"] == "addenda"
                    and re.search(
                        r"\b(?:revis(?:e|ed|es)|chang(?:e|ed|es)|replace(?:s|d)?|thicken(?:ed|s)?|increas(?:e|ed|es)|decreas(?:e|ed|es)|omit(?:ted)?|delete(?:d)?|substitute(?:d)?)\b",
                        line,
                        re.I,
                    )
                    and not re.search(
                        r"\b(?:no change|unchanged|revised scope|as revised)\b",
                        line,
                        re.I,
                    )
                ):
                    evidence = [c]
                    delta = re.search(r"from (.*?) to (.*?)(?: on |\.$|$)", line, re.I)
                    if delta:
                        old = delta[1].lower()
                        keywords = set(
                            re.findall(
                                r"\b(?:dock|wall|pier|footing|slab|barrier|rebar|column|beam)\b",
                                line.lower(),
                            )
                        )
                        matches = [
                            x
                            for x in baseline.get(c["section"], [])
                            if old in x["quote"].lower()
                            and any(word in x["quote"].lower() for word in keywords)
                        ]
                        if len(matches) == 1:
                            evidence.append(matches[0])
                    add(
                        "Addendum revision · "
                        + (line.strip() if len(line.strip()) <= 110 else c["section"]),
                        "ADDENDUM",
                        "Confirm revised extents and whether reinforcement changes with this revision.",
                        evidence,
                    )
                if d["kind"] == "specs" and re.search(
                    r"vapor barrier|vapour retarder|curing compound|air entrain|slump|w/c ratio|ASTM A[0-9]+|epoxy coat|flatness|FF/FL|cold weather|hot weather|\bPSI\b",
                    line,
                    re.I,
                ):
                    add(
                        "Concrete requirement · "
                        + (line.strip() if len(line.strip()) <= 110 else c["section"]),
                        "PARAMETER",
                        "Please confirm the governing material requirement and installation limits.",
                        [c],
                        "INFO",
                    )
    for subject, values in strengths.items():
        a = values.get("drawings")
        b = values.get("specs")
        if a and b and a[0].replace(",", "") != b[0].replace(",", ""):
            add(
                f"{subject.title()} strength conflict · {a[0]} vs {b[0]} PSI",
                "CONFLICT",
                f"Which concrete strength governs the {subject}? Confirm the applicable mix design.",
                [a[1], b[1]],
                "CRITICAL",
            )
    if metrics is not None:
        # Evidence can span multiple provider batches. Keep the whole-set checks.
        def signature(r):
            return sorted(
                (c["file"], c["page"], clean(c["quote"])) for c in r["citations"]
            )

        evidence = {tuple(signature(r)) for r in risks}
        for r in ai.audit(context, metrics):
            key = tuple(signature(r))
            if key not in evidence:
                risks.append(r)
                evidence.add(key)
    risks.sort(
        key=lambda r: ["CRITICAL", "HIGH", "MEDIUM", "INFO"].index(r["severity"])
    )
    return [
        assess(dict(r, id=str(uuid.uuid4()), state="pending"), pages) for r in risks
    ]
