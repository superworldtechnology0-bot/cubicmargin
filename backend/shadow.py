"""Account-free Division 03 intake. A tracking credential grants status only."""

from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Literal
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from pydantic import BaseModel, ConfigDict, Field, StrictBool

ZONES = dict(
    EST="America/New_York",
    CST="America/Chicago",
    MST="America/Denver",
    PST="America/Los_Angeles",
)
KINDS = dict(
    DRAWINGS="drawings",
    SPEC_BOOK="specs",
    ADDENDUM="addenda",
    CLIENT_TEMPLATE="template",
)


class Contact(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=2, max_length=100)
    role: str = Field(min_length=2, max_length=90)
    company: str = Field(min_length=2, max_length=150)
    email: str = Field(
        pattern=r"^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$", max_length=180
    )
    bids: Literal["1–4", "5–10", "11–20", "20+"]
    project: str = Field(min_length=2, max_length=150)
    due: datetime
    zone: Literal["EST", "CST", "MST", "PST"]
    sitework: StrictBool = False
    nda: StrictBool

    def deadline(self):
        if not self.nda:
            raise ValueError("Acknowledge the confidentiality terms")
        if self.due.tzinfo:
            raise ValueError("Enter a local date and time")
        local = self.due.replace(tzinfo=ZoneInfo(ZONES[self.zone]))
        due = local.astimezone(timezone.utc)
        if due <= datetime.now(timezone.utc) or due.astimezone(local.tzinfo) != local:
            raise ValueError("Choose a valid future bid deadline")
        return due


class Token(BaseModel):
    token: str = Field(min_length=24, max_length=1200)


def validate_files(kinds):
    if (
        not 2 <= len(kinds) <= 24
        or set(kinds) - KINDS.keys()
        or kinds.count("DRAWINGS") != 1
        or kinds.count("SPEC_BOOK") != 1
        or kinds.count("CLIENT_TEMPLATE") > 1
    ):
        raise ValueError("Upload one drawing set, one manual and at most one workbook")


def target():
    return (datetime.now(timezone.utc) + timedelta(hours=48)).isoformat()


def tracker(pid, status, data):
    return {
        "id": pid,
        "status": status,
        "target": data["target"],
        "zone": data["zone"],
        "awaiting_nda": bool(data.get("awaiting_nda")),
    }


def quantity_sheet():
    from apps.engine.imperial import UNITS

    w = Workbook()
    s = w.active
    s.title = "Quantities"
    s.append(["Division 03 code", "Unit", "Audited quantity"])
    mapping = {}
    for code, unit in UNITS.items():
        s.append([code, unit])
        mapping[code] = f"C{s.max_row}"
    for col, width in zip("ABC", [32, 15, 26], strict=True):
        s.column_dimensions[col].width = width
    stream = BytesIO()
    w.save(stream)
    return stream.getvalue(), dict(sheet=s.title, mapping=mapping)
