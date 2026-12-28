from io import BytesIO
import re, os, uuid
import fitz, pdfplumber
from apps.engine import ai
from apps.engine.imperial import measure
import base64, unicodedata
from pydantic import BaseModel, Field
from typing import Literal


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

            def crop(area, dpi=260):
                clip = fitz.Rect(*area) & rect
                if clip.width * clip.height > 1700000:
                    raise ValueError("Crop area exceeds review limits")
                pix = page.get_pixmap(dpi=dpi, clip=clip)
                try:
                    return put(pix.tobytes("png"))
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
                "vertical": crop([rect.width * 0.87, 0, rect.width, rect.height])
                if not (scale and code)
                else None,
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
                "block": crop(
                    [rect.width * 0.45, rect.height * 0.82, rect.width, rect.height]
                ),
            }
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
                        img = crop(table.bbox, 300)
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
                metrics is not None
                and os.getenv("AI_PROVIDER", "offline") != "offline"
                and (sheet["routing"] == "SCHEDULES" or (not native and index == 0))
                and not any(row["page"] == number for row in schedules)
            ):
                for region in page.find_tables().tables:
                    pix = page.get_pixmap(dpi=300, clip=region.bbox)
                    raw = pix.tobytes("png")
                    del pix
                    table, n, m = ai.request(
                        "", ai.Table, base64.b64encode(raw).decode()
                    )
                    ai.record(metrics, n, m)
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
            del page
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
                if d["kind"] == "specs" and (header := HEADER.search(line)):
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
                if re.search(
                    r"mockup|liquidated damages|mock-up|retainage|prevailing wage",
                    line,
                    re.I,
                ):
                    add(
                        "Contract requirement · " + line[:72],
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
                        "Addendum revision · " + line[:85],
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
                        "Concrete requirement · " + line[:68],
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
