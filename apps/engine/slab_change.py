"""Stateless public what-if calculations. No tenant data or file access."""

import re
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from .imperial import ImperialParseError, decimal, feet, fmt, slab


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    area: str = Field(max_length=24)
    before: str = Field(max_length=32)
    after: str = Field(max_length=32)
    waste: str = Field(max_length=8, default="0")


def inches(value: str) -> str:
    if not re.fullmatch(r"(?:\d+(?:\.\d+)?(?:[ -]\d+/\d+)?|\d+/\d+)", value):
        raise ImperialParseError("Use inches only, such as 6 or 6 1/2.")
    return value + '"'


def compare(b: Change) -> dict[str, str]:
    if not re.fullmatch(r"(?:\d{1,9}|\d{1,3}(?:,\d{3}){1,2})(?:\.\d{1,4})?", b.area):
        raise ImperialParseError(
            "Use a positive area in square feet, such as 7,840.80."
        )
    area = decimal(b.area.replace(",", ""))
    waste = decimal(b.waste, True)
    original, revised = inches(b.before), inches(b.after)
    old, old_gross = slab(area, original, waste)
    new, new_gross = slab(area, revised, waste)
    if min(old, new) < Decimal("0.005"):
        raise ImperialParseError("Enter an area and thickness giving at least 0.01 CY.")

    def signed(n: Decimal) -> str:
        rounded = fmt(n)
        if not Decimal(rounded):
            return "0.00"
        return ("+" if n > 0 else "") + rounded

    return dict(
        original=fmt(old),
        revised=fmt(new),
        delta=signed(new - old),
        gross=signed(new_gross - old_gross),
        revised_gross=fmt(new_gross),
        before_inches=fmt(feet(original) * 12),
        after_inches=fmt(feet(revised) * 12),
        warning="Check slab thickness outside the usual 3½–18 inch range."
        if any(not Decimal("3.5") <= feet(v) * 12 <= 18 for v in [original, revised])
        else "",
    )
