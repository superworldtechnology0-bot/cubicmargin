import re
from decimal import Decimal
from io import BytesIO
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from .proposal import exclusions
from .quantities import UNITS


class FormulaOverwriteGuardError(ValueError):
    pass


FormulaOverwriteGuard = FormulaOverwriteGuardError


def safe(v):
    return "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v


def workbook(raw):
    try:
        with ZipFile(BytesIO(raw)) as z:
            if sum(i.file_size for i in z.infolist()) > 80000000:
                raise ValueError("Workbook exceeds the expansion limit")
        return load_workbook(BytesIO(raw), data_only=False)
    except (BadZipFile, KeyError, OSError) as error:
        raise ValueError("Choose a valid .xlsx template") from error


def preview(raw):
    w = workbook(raw)
    return {
        s.title: [
            [str(c.value if c.value is not None else "")[:150] for c in row]
            for row in s.iter_rows(
                max_row=min(60, s.max_row), max_col=min(10, s.max_column)
            )
        ]
        for s in w
    }


def validate(w, mapping, sheet):
    if not isinstance(mapping, dict) or not all(
        isinstance(v, str) for v in mapping.values()
    ):
        raise ValueError("Invalid cell mapping")
    if sheet not in w.sheetnames or not mapping:
        raise ValueError("Select a sheet and map quantities")
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Map each quantity to a unique cell")
    for key, ref in mapping.items():
        if key not in UNITS or not re.fullmatch("[A-Z]{1,3}[1-9][0-9]{0,6}", ref):
            raise ValueError("Invalid mapping or cell")
        cell = w[sheet][ref]
        if cell.column > 16384 or isinstance(cell, MergedCell):
            raise ValueError(
                "Choose a writable Excel cell within columns A through XFD"
            )
        if cell.data_type == "f" or str(cell.value).startswith("="):
            raise FormulaOverwriteGuard(
                f"{ref} contains a live formula. Select an input cell."
            )


def verified(risks):
    return [r for r in risks if r["state"] != "dismissed"]


def cite(c, docs):
    name = next(d["name"] for d in docs if d["id"] == c["file"])
    return f"{name} | {c['section']} | p. {c['page']} | {c['quote']}"


def formulas(w):
    return {
        (s.title, c.coordinate): str(c.value)
        for s in w
        for c in s._cells.values()
        if c.data_type == "f"
    }


def compile_excel(raw, mapping, sheet, roll, risks, docs):
    w = workbook(raw)
    validate(w, mapping, sheet)
    from .release import dry_run

    check = dry_run(raw, sheet, mapping, roll["totals"])
    if check["issues"]:
        raise ValueError(check["issues"][0])
    before = formulas(w)
    for k, v in roll["totals"].items():
        if k not in mapping and not (
            k in ["REBAR_LBS", "REBAR_TONS"]
            and set(mapping) & {"REBAR_LBS", "REBAR_TONS"}
        ):
            raise ValueError("Missing template mapping for " + k)
        if k in mapping:
            w[sheet][mapping[k]] = Decimal(v)
    for name, rows in [
        ("CM_Quantity_Backup", [["Sheet", "Key", "Quantity", "Unit"], *roll["rows"]]),
        (
            "CM_Spec_Risk_Log",
            [
                [
                    "Severity",
                    "Finding",
                    "Source & quote",
                    "Draft RFI",
                    "Requirement or revision",
                    "Cost impact",
                ],
                *[
                    [
                        r["severity"],
                        r["title"],
                        cite(c, docs),
                        r["rfi"],
                        r.get("description", ""),
                        r.get("impact", ""),
                    ]
                    for r in verified(risks)
                    for c in r["citations"]
                ],
            ],
        ),
    ]:
        if name in w.sheetnames:
            raise ValueError("Reserved audit tab already exists")
        s = w.create_sheet(name)
        for row in rows:
            s.append([safe(v) for v in row])
        for c in s[1]:
            c.fill = PatternFill("solid", fgColor="1D4ED8")
            c.font = Font(color="FFFFFF", bold=True)
        s.freeze_panes = "A2"
        s.auto_filter.ref = s.dimensions
        s.sheet_view.showGridLines = False
        s.row_dimensions[1].height = 23
        if name == "CM_Spec_Risk_Log":
            wrap = Alignment(vertical="top", wrap_text=True)
            for row in s.iter_rows(min_row=2):
                s.row_dimensions[row[0].row].height = 75
                for cell in row:
                    cell.alignment = wrap
            widths = [16, 46, 75, 55, 42, 40]
        else:
            widths = [22, 32, 18, 14]
        for i, width in enumerate(widths, 1):
            s.column_dimensions[get_column_letter(i)].width = width
    out = BytesIO()
    w.save(out)
    if before != formulas(workbook(out.getvalue())):
        raise FormulaOverwriteGuard("Live formula verification failed")
    return out.getvalue()


def report(project, signer="DRAFT - NOT RELEASED"):
    out = BytesIO()
    c = Canvas(out, pagesize=landscape(letter))
    c.setFillColor(HexColor("#123370"))
    c.rect(0, 522, 792, 90, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 21)
    c.drawString(30, 569, "CubicMargin   /   Margin Shield")
    if project.get("synthetic"):
        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(760, 570, "SYNTHETIC SAMPLE    /    FOR DEMONSTRATION ONLY")
    c.setFont("Helvetica", 11)
    c.drawString(
        30,
        543,
        project["title"][:80]
        + "     |     DIVISION 03     /     SPEC & ADDENDUM RISK LOG",
    )
    lines = []
    for r in verified(project["risks"]):
        lines.append(
            ("bold", f"{r['severity']}    /    {r['category']}    |    {r['title']}")
        )
        lines.extend(("source", cite(x, project["docs"])) for x in r["citations"])
        lines.append(("rfi", "Draft RFI   /   " + r["rfi"]))
        lines.append(("blank", " "))
    if notes := exclusions(project):
        lines.append(("bold", "Bid Proposal Exclusions & Qualifications"))
        lines.extend(("source", note) for note in notes)
    for size in [11, 10, 9, 8, 7]:
        rows = [
            (t, part)
            for t, s in lines
            for part in (
                [" "] if t == "blank" else simpleSplit(s, "Helvetica-Bold", size, 722)
            )
        ]
        if len(rows) * (size + 4) < 440:
            break
    else:
        raise ValueError(
            "One-page risk log exceeds legible capacity. Consolidate findings before release."
        )
    y = 492
    step = min(size + 13, 434 / max(1, len(rows)))
    c.setStrokeColor(HexColor("#CBD5E1"))
    c.setLineWidth(0.7)
    for t, s in rows:
        if t == "blank":
            c.line(30, y + 4, 760, y + 4)
        c.setFillColor(
            HexColor({"bold": "#0F172A", "rfi": "#1D4ED8"}.get(t, "#475569"))
        )
        c.setFont("Helvetica-Bold" if t == "bold" else "Helvetica", size)
        c.drawString(30, y, s)
        y -= step
    if not lines:
        c.drawString(30, 460, "No outstanding findings after engineering review.")
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(HexColor("#183462"))
    c.line(30, 48, 760, 48)
    c.drawString(30, 28, signer[:120])
    c.drawRightString(760, 28, "01 / 01")
    c.save()
    return out.getvalue()


def bundle(files):
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return out.getvalue()
