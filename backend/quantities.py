"""Compatibility imports for the original four-sided footing worksheet."""

from apps.engine.imperial import (
    UNITS,
    feet,
    fmt,
    steel,
    decimal,
    pct,
    measure as _measure,
)
from apps.engine.bluebeam import read_rows, rollup as _rollup


def rollup(data, waste="0", lap="0", schedules=(), sheets=None):
    """The original sample workbook includes its own waste allowances."""
    return _rollup(data, waste, lap, schedules, sheets)


def measure(shape, l, w, h, waste="0"):
    return _measure(
        "Spread footing" if shape == "Wall footing" else shape, l, w, h, waste
    )
