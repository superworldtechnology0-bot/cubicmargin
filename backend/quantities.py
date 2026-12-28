from decimal import Decimal as D, ROUND_HALF_UP
from csv import DictReader
from io import StringIO
from defusedxml import ElementTree
import re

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


def feet(text):
    s = str(text).strip().replace("′", "'").replace("″", '"')
    if re.search(r"(?i)(?:mm|cm|m|meters?|metres?)\b", s):
        raise ValueError("Metric dimensions rejected. Use imperial feet and inches.")
    if not re.fullmatch(
        r"""(?:(?:\d+(?:\.\d+)?)'|(?:\d+'\s*-?\s*)?(?:\d+(?:\.\d+)?(?:\s+\d+/\d+)?|\d+/\d+)")""",
        s,
    ):
        raise ValueError("Expected an imperial dimension such as 8\" or 12.5'")
    if s.endswith("'"):
        return decimal(s[:-1])
    f, _, inch = s[:-1].rpartition("'")
    parts = inch.strip().lstrip("-").split()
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


def measure(shape, l, w, h, waste="0"):
    L, W, H = map(feet, [l, w, h])
    area = L * W
    if shape == "Round pier":
        area = PI * W * W / 4
        form = PI * W * H
    elif shape == "Wall":
        form = 2 * L * H
    elif shape in [
        "Spread footing",
        "Wall footing",
        "Slab edge",
        "Square pier",
        "Slab",
    ]:
        if shape == "Square pier":
            L = W
            area = W * W
        form = 2 * (L + W) * H
    else:
        raise ValueError("Unknown concrete shape")
    net = area / 27 * H
    return {"net": fmt(net), "gross": fmt(net * pct(waste)), "form": fmt(form)}


def steel(size, length, lap):
    if size not in BAR:
        raise ValueError("Use an ASTM bar size #3 through #11")
    lbs = length * BAR[size] * pct(lap)
    return lbs, lbs / 2000


def read_rows(data):
    if data.lstrip().startswith(b"<"):
        root = ElementTree.fromstring(data)
        return [
            {k.capitalize(): v for k, v in node.attrib.items()}
            for node in root.iter()
            if "subject" in node.attrib
        ]
    return list(DictReader(StringIO(data.decode("utf-8-sig"))))


def rollup(data, waste="0", lap="0"):
    totals = {}
    warnings = []
    rows = []

    def add(key, value):
        totals[key] = totals.get(key, D(0)) + value

    for index, row in enumerate(read_rows(data), 2):
        tag = (row.get("Subject") or "").strip().upper()
        if tag not in UNITS:
            warnings.append(f"Row {index} · unmapped label {tag}")
            continue
        unit = (row.get("Unit") or "").upper()
        try:
            q = decimal(row.get("Measurement", ""))
            if tag == "REBAR_LBS" and unit == "LF":
                q = steel(row.get("Bar"), q, lap)[0]
            elif tag == "SOG_CY" and unit == "SF":
                t = feet(row.get("Thickness", ""))
                if not D("3.5") <= t * 12 <= 18:
                    warnings.append(f'Row {index} · slab thickness outside 3.5"–18"')
                q = q * t / 27
            elif unit != UNITS[tag]:
                raise ValueError(f"Imperial {UNITS[tag]} expected")
            if tag.endswith("_CY"):
                q *= pct(waste)
            if tag == "REBAR_TONS":
                tag = "REBAR_LBS"
                q *= 2000
            add(tag, q)
            rows.append([row.get("Sheet", ""), tag, fmt(q), UNITS[tag]])
        except ValueError as exc:
            warnings.append(f"Row {index} · {exc}")
    cy = sum((v for k, v in totals.items() if k.endswith("_CY")), D(0))
    lbs = totals.get("REBAR_LBS", D(0))
    if lbs:
        add("REBAR_TONS", lbs / 2000)
        if cy and not 30 <= lbs / cy <= 300:
            warnings.append("Rebar density outside 30–300 LBS/CY")
    if not rows:
        warnings.append("No valid quantities")
    return {
        "totals": {k: fmt(v) for k, v in totals.items()},
        "rows": rows,
        "warnings": warnings,
        "kpi": [
            fmt(cy),
            fmt(sum((v for k, v in totals.items() if k.endswith("_SFCA")), D(0))),
            fmt(lbs / 2000),
        ],
    }
