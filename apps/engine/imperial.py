import re
from decimal import ROUND_CEILING, ROUND_HALF_UP
from decimal import Decimal as D

PI = D("3.141592653589793238462643383")
BAR = {
    f"#{i}": D(v)
    for i, v in enumerate(
        [
            "0.376",
            "0.668",
            "1.043",
            "1.502",
            "2.044",
            "2.670",
            "3.400",
            "4.303",
            "5.313",
        ],
        3,
    )
}
UNITS = {
    "CURB_CY": "CY",
    "GRADE_BEAM_CY": "CY",
    "ANCHOR_EA": "EA",
    "SOG_CY": "CY",
    "FOOTING_CY": "CY",
    "WALL_CY": "CY",
    "PIER_CY": "CY",
    "WF_SFCA": "SFCA",
    "WALL_SFCA": "SFCA",
    "PIER_SFCA": "SFCA",
    "EDGE_SFCA": "SFCA",
    "VB_SF": "SF",
    "JOINT_LF": "LF",
    "REBAR_LBS": "LBS",
    "REBAR_TONS": "TONS",
}


def fmt(n):
    return str(n.quantize(D(".01"), rounding=ROUND_HALF_UP))


def decimal(v, allow_zero=False):
    s = str(v).strip()
    if not re.fullmatch(r"-?\d{1,10}(?:\.\d{1,9})?", s):
        raise ValueError(f"Expected an imperial numeric value, got {s[:50]}")
    n = D(s)
    if n < 0 or (not n and not allow_zero):
        raise ValueError("Negative or zero quantity")
    return n


class ImperialParseError(ValueError):
    pass


def parse_imperial_to_feet(text):
    try:
        return _parse(text)
    except (ValueError, ArithmeticError) as exc:
        raise ImperialParseError(str(exc)) from exc


feet = parse_imperial_to_feet


def _parse(text):
    s = str(text).strip().replace("′", "'").replace("″", '"')
    if re.search(r"(?i)(?:mm|cm|m|meters?|metres?)\b", s):
        raise ValueError("Metric dimensions rejected. Use imperial feet and inches.")
    if len(s) > 60:
        raise ValueError("Imperial input too long")
    s = re.sub(r"(?i)\s*(?:ft|feet|foot)$", "'", s)
    s = re.sub(r"(?i)\s*(?:in|inches)$", '"', s)
    s = re.sub(r'(?<=\d)-(?=\d+/\d+")', " ", s)
    if not re.fullmatch(
        r"""(?:(?:\d+(?:\.\d+)?)'|(?:\d+'\s*-?\s*)?(?:\d+(?:\.\d+)?(?:\s+\d+/\d+)?|\d+/\d+)")""",
        s,
    ):
        raise ValueError("Expected an imperial dimension such as 8\" or 12.5'")
    if s.endswith("'"):
        return decimal(s[:-1])
    f, _, inch = s[:-1].rpartition("'")
    parts = inch.strip().lstrip("-").split()
    if len(parts) > 1 and "." in parts[0]:
        raise ValueError("Malformed mixed fraction")
    inches = D(0)
    if "/" in parts[-1]:
        a, b = parts.pop().split("/")
        if not 0 < int(a) < int(b):
            raise ValueError("Invalid inch fraction")
        inches = decimal(a) / decimal(b)
    inches += decimal(parts[0], True) if parts else 0
    if f and inches >= 12:
        raise ValueError("Inches must be under 12 after feet")
    total = decimal(f or 0, True) + inches / 12
    if not total:
        raise ValueError("Negative or zero dimension")
    return total


def pct(n):
    x = decimal(n, True)
    if x > 100:
        raise ValueError("Percentage must be between 0 and 100")
    return 1 + x / 100


def dimensions(shape, L, W, H):
    if min(L, W, H) <= 0:
        raise ImperialParseError("Negative or zero dimension")
    area = L * W
    if shape == "Round pier":
        area = PI * W * W / 4
        form = PI * W * H
    elif shape in {"Wall", "Wall footing", "Continuous wall footing", "Grade beam"}:
        form = 2 * L * H
    elif shape in {
        "Spread footing",
        "Slab edge",
        "Square pier",
        "Rectangular pier",
        "Slab",
    }:
        form = 2 * (L + W) * H
    else:
        raise ValueError("Unknown concrete shape")
    return area * H / 27, form


def waste_pct(shape):
    return (
        "3"
        if shape in ("Wall", "Round pier", "Square pier", "Rectangular pier")
        else "5"
    )


def measure(shape, length_ft, w, h, waste=None):
    net, form = dimensions(shape, feet(length_ft), feet(w), feet(h))
    return {
        "net": fmt(net),
        "gross": fmt(net * pct(waste if waste is not None else waste_pct(shape))),
        "form": fmt(form),
    }


def slab(area_sf, thickness, waste="5"):
    net = decimal(area_sf) * feet(thickness) / 27
    return net, net * pct(waste)


def slab_edge(perimeter, thickness):
    return feet(perimeter) * feet(thickness)


def mat_grid(size, length, width, spacing, lap="12"):
    length_ft, w, step = map(feet, (length, width, spacing))

    def count(span):
        return (span / step).to_integral_value(rounding=ROUND_CEILING) + 1

    return steel(size, count(w) * length_ft + count(length_ft) * w, lap)


def longitudinal(size, length, bars, lap="12"):
    n = decimal(bars)
    if n != int(n):
        raise ImperialParseError("Use a whole bar count")
    return steel(size, feet(length) * n, lap)


def steel(size, length, lap="12"):
    if size not in BAR:
        raise ValueError("Use an ASTM bar size #3 through #11")
    if length <= 0:
        raise ImperialParseError("Negative or zero rebar length")
    lbs = length * BAR[size] * pct(lap)
    return lbs, lbs / 2000
