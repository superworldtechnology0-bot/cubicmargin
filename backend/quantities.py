"""Compatibility imports for the original four-sided footing worksheet."""

from apps.engine.bluebeam import read_rows
from apps.engine.bluebeam import rollup as _rollup
from apps.engine.imperial import (
    UNITS,
    decimal,
    feet,
    fmt,
    pct,
    steel,
)
from apps.engine.imperial import measure as _measure


def rollup(data, waste="0", lap="0", schedules=(), sheets=None):
    """The original sample workbook includes its own waste allowances."""
    return _rollup(data, waste, lap, schedules, sheets)


__all__ = [
    "UNITS",
    "feet",
    "fmt",
    "steel",
    "decimal",
    "pct",
    "measure",
    "rollup",
    "read_rows",
]


def measure(shape, length_ft, w, h, waste="0"):
    return _measure(
        "Spread footing" if shape == "Wall footing" else shape, length_ft, w, h, waste
    )
