"""Run python -m backend.fixtures to regenerate the synthetic source package."""

from io import BytesIO
from pathlib import Path

import fitz
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

NAME = "Apex Logistics Warehouse"
CONFLICT = "Provide 3,500 PSI concrete for slab-on-grade."
SPEC = "Provide 4,000 PSI concrete for slab-on-grade with 15-mil Class A taped vapor barrier."
TRAP = "Provide a 10' x 10' architectural concrete finish mockup. Liquidated damages are $2,500/day."
CHANGE = 'Loading dock slab thickness revised from 6" to 8" on S1.01.'
SHEETS = [
    ("S0.01", "General Notes"),
    ("S1.01", "Foundation Plan"),
    ("S1.02", "Slab Reinforcement"),
    ("S2.01", "Structural Schedules"),
    ("S3.01", "Pier Details"),
    ("S4.01", "Wall Sections"),
]


def drawing(marked=False):
    out = BytesIO()
    c = Canvas(out, pagesize=(900, 640))
    for i, (code, title) in enumerate(SHEETS):
        c.setLineWidth(1)
        c.setStrokeColor(HexColor("#1543a0"))
        c.setFillColor(HexColor("#142e5c"))
        c.rect(22, 20, 856, 600)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(44, 586, NAME.upper() + "   /   DALLAS, TX")
        c.setFont("Helvetica", 10)
        c.drawString(660, 588, "FOR BID     /     SYNTHETIC     /     03")
        c.line(22, 565, 878, 565)
        c.line(22, 80, 878, 80)
        c.setFont("Helvetica-Bold", 19)
        c.drawString(760, 42, code)
        c.drawString(45, 43, title)
        c.setFont("Helvetica", 11)
        c.drawString(428, 45, 'Scale: 1/32" = 1\'-0"     |     Grid A-B = 28\'-0"')
        if i in [1, 2, 4, 5]:
            # 2.25 points/ft. Eight 28 ft bays by 187 ft 6 in = 42,000 SF.
            x0, y0 = 182, 110
            X, Y = 504, 421.875
            for a in range(9):
                x = x0 + 63 * a
                c.setDash(5, 4)
                c.setLineWidth(0.5)
                c.line(x, 96, x, 539)
                c.setDash()
                c.circle(x, 549, 9)
                c.drawCentredString(x, 546, chr(65 + a))
            for b in range(6):
                y = y0 + b * Y / 5
                c.line(152, y, 709, y)
                c.circle(142, y, 9)
                c.drawCentredString(142, y - 3, str(b + 1))
                for a in range(9):
                    x = x0 + 63 * a
                    c.setLineWidth(0.8)
                    c.rect(x - 7, y - 7, 14, 14)
                    c.rect(x - 3, y - 3, 6, 6)
            c.setLineWidth(2)
            c.rect(x0, y0, X, Y)
            c.rect(x0 + 5, y0 + 5, X - 10, Y - 10)
            c.setFont("Helvetica-Bold", 10)
            c.drawString(721, 496, "KEYNOTES")
            c.setFont("Helvetica", 9)
            for j, txt in enumerate(
                [
                    "A-B  /  28 ft",
                    "01-02  /  37 ft 6 in",
                    "WF-1 perimeter",
                    "F-2 interior pads",
                    "See S2.01 schedule",
                    "Main slab  /  6 in",
                    "Void  /  2,196.60 SF",
                    "Dock  /  7,840.80 SF",
                ]
            ):
                c.drawString(721, 475 - j * 18, txt)
            c.saveState()
            c.setFillColorRGB(1, 1, 1)
            c.rect(280, 342, 94.5, 117.675, fill=1)
            c.setFillColor(HexColor("#142e5c"))
            c.drawString(298, 403, "NO SLAB")
            c.restoreState()
            c.drawCentredString(
                434, 87, 'SOG  6"    /    WF-1    /    #5 CONT. + #4 @ 12" E.W.'
            )
            if marked:
                c.saveState()
                c.setFillColor(HexColor("#1568ee"))
                c.setFillAlpha(0.16)
                blue = c.beginPath()
                blue.rect(x0, y0, X, Y)
                blue.rect(280, 342, 94.5, 117.675)
                blue.rect(434, 110, 252, 157.51607143)
                c.drawPath(blue, fill=1, stroke=0, fillMode=0)
                c.setFillColor(HexColor("#eb851e"))
                c.setFillAlpha(0.30)
                c.rect(434, 110, 252, 157.51607143, fill=1)
                c.restoreState()
                c.drawString(475, 174, 'DOCK   /   8"   /   ADD. 01')
            else:
                c.setDash(4, 2)
                c.rect(434, 110, 252, 157.51607143)
                c.setDash()
                c.drawString(475, 174, 'DOCK   /   6"   /   BASE BID')
        elif i == 3:
            c.drawString(75, 520, "STRUCTURAL SCHEDULE   /   CAST-IN-PLACE CONCRETE")
            for x in [75, 188, 305, 408, 510, 825]:
                c.line(x, 382, x, 494)
            for j, row in enumerate(
                [
                    ["Mark", "Length", "Width", "Depth", "Reinforcement"],
                    ["WF-1", "28'", "2'", '12"', "#5 CONT."],
                    ["F-2", "6'", "6'", '18"', '#4 @ 12" E.W.'],
                    ["P-1", "2'", "2'", "4'", "8 #5 VERTICAL"],
                ]
            ):
                y = 494 - 28 * j
                c.line(75, y, 825, y)
                for x, v in zip([84, 199, 315, 418, 521], row):
                    c.drawString(x, y - 18, v)
            c.line(75, 382, 825, 382)
        else:
            for j, t in enumerate(
                [
                    CONFLICT,
                    "Refer to Division 03 for workmanship and testing.",
                    "Dimensions govern over scaled measurements.",
                    "Verify footing elevations before placement.",
                ]
            ):
                c.drawString(66, 492 - j * 45, f"03.0{j + 1}    " + t)
        c.showPage()
    c.save()
    with fitz.open(stream=out.getvalue(), filetype="pdf") as pdf:
        pix = pdf[4].get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
        pdf.delete_page(4)
        p = pdf.new_page(4, width=900, height=640)
        p.insert_image(p.rect, pixmap=pix)
        if marked:
            for j in (1, 2):
                page = pdf[j]
                for x, col, msg in [
                    (182, (0.1, 0.32, 0.9), "SOG_CY / Main slab"),
                    (434, (0.93, 0.47, 0.05), "8 inch dock / Addendum 01"),
                ]:
                    a = page.add_rect_annot(
                        fitz.Rect(x, 108.125 if x == 182 else 372.484, 686, 530)
                    )
                    a.set_colors(stroke=col)
                    a.set_info(content=msg, title="Civil QA")
                    a.update()
        return pdf.tobytes(deflate=True)


TOPICS = [
    "Instructions to bidders",
    "Trade package boundaries",
    "Site access and staging",
    "Pre-bid conference",
    "Substitution procedures",
    "Bid submission",
    "Supplementary conditions",
    "Permits and inspections",
    "Existing utilities",
    "Site coordination",
    "Submittal register",
    "Quality assurance",
    "Temporary facilities",
    "Material handling",
    "Field engineering",
    "Testing agency",
    "Closeout documents",
    "Summary of work",
    "Formwork submittals",
    "Form removal",
    "Reinforcement",
    "Cast-in-place concrete",
    "Concrete finishing",
    "Joint layouts",
    "Electrical general requirements",
]


def book(add=False):
    out = BytesIO()
    c = Canvas(out)
    for n in range(1, 2 if add else 26):
        section, text = (
            ("ADDENDUM 01   /   S1.01", CHANGE)
            if add
            else {
                18: ("SECTION 01 10 00", TRAP),
                22: ("SECTION 03 30 00", SPEC),
                25: ("SECTION 26 00 00", "Electrical conduit and wiring distribution."),
            }.get(
                n,
                (
                    "SECTION 00 21 13" if n < 18 else "SECTION 03 10 00",
                    "Coordinate scope with contract drawings and approved submittals.",
                ),
            )
        )
        c.setFillColor(HexColor("#173f87"))
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, 780, NAME.upper() + "     /     DALLAS, TX")
        c.line(50, 761, 545, 761)
        c.setFont("Helvetica-Bold", 22)
        c.drawString(50, 701, section)
        c.setFont("Helvetica", 10)
        c.drawString(50, 656, text)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(
            50, 600, "01   /   " + ("Loading dock revision" if add else TOPICS[n - 1])
        )
        c.setFont("Helvetica", 10)
        for j, line in enumerate(
            (
                [
                    "Revision area 7,840.80 SF. See the dock zone on S1.01.",
                    "The main floor area outside this revision remains unchanged.",
                    "Acknowledge this issue on the bid form and carry only the revised scope.",
                ]
                if add
                else [
                    "A.    Coordinate this work with the general contractor and the structural plan set.",
                    "B.    Submit discrepancies in writing before proceeding with construction.",
                    "C.    Record clarifications in the corresponding bid package and reference this section.",
                ]
            )
        ):
            c.drawString(50, 565 - j * 24, line)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(50, 420, "02   /   Document control")
        c.setFont("Helvetica", 10)
        c.drawString(
            50,
            385,
            "Review status     /     Issued for bid         Reference     /     "
            + ("ADD-01" if add else "PM-" + str(n).zfill(3)),
        )
        c.line(50, 95, 545, 95)
        c.drawString(50, 70, f"BID DOCUMENTS     /     SYNTHETIC      |      PAGE {n}")
        c.showPage()
    c.save()
    return out.getvalue()


def template():
    w = Workbook()
    s = w.active
    s.title = "Concrete"
    s.column_dimensions["A"].width = 36
    for col in "BCDE":
        s.column_dimensions[col].width = 19
    s.merge_cells("A2:E2")
    s.freeze_panes = "C9"
    s.sheet_view.showGridLines = False
    s["A4"] = (
        "Enter contractor rates in column D. Highlighted cells contain audited quantities."
    )
    s.merge_cells("A4:E4")
    s["A2"] = "DIVISION 03   /   BID WORKSHEET"
    s["A2"].font = Font(bold=True, color="1D4ED8", size=15)
    for j, v in enumerate(["SCOPE", "UNIT", "QUANTITY", "CLIENT RATE", "EXTENSION"], 1):
        cell = s.cell(8, j, v)
        cell.fill = PatternFill("solid", fgColor="183569")
        cell.font = Font(bold=True, color="FFFFFF")
    for i, name, unit in [
        (12, "Slab on grade", "CY"),
        (18, "Footing formwork", "SFCA"),
        (24, "Reinforcing steel", "TONS"),
    ]:
        s.row_dimensions[i].height = 22
        s[f"C{i}"].fill = PatternFill("solid", fgColor="DBEAFE")
        s[f"C{i}"].font = Font(bold=True, color="1D4ED8")
        s[f"D{i}"].fill = PatternFill("solid", fgColor="F1F5F9")
        s[f"A{i}"] = name
        s[f"B{i}"] = unit
        s[f"C{i}"].number_format = "#,##0.00"
        s[f"E{i}"] = f'=IF(D{i}="","",C{i}*D{i})'
    s["E28"] = "=SUM(E12:E24)"
    s["A28"] = "TOTAL"
    out = BytesIO()
    w.save(out)
    return out.getvalue()


MAPPING = {"SOG_CY": "C12", "WF_SFCA": "C18", "REBAR_TONS": "C24"}
CSV = b"""Subject,Measurement,Unit,Sheet,Thickness,Bar
SOG_CY,31962.6,SF,S1.01,6",
SOG_CY,7840.8,SF,S1.01,8",
WF_SFCA,1420,SFCA,S1.01,,
REBAR_LBS,49700,LBS,S1.02,,
"""


def sources():
    return {
        "Drawings.pdf": drawing(),
        "Project Manual.pdf": book(),
        "Addendum 01.pdf": book(True),
        "Bid Template.xlsx": template(),
        "Bluebeam.csv": CSV,
        "Marked Plans.pdf": drawing(True),
    }


if __name__ == "__main__":
    path = Path(".data/apex")
    path.mkdir(exist_ok=True, parents=True)
    for name, data in sources().items():
        (path / name).write_bytes(data)
