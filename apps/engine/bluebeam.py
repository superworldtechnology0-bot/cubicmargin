"""Parse Revu Markups Summary and XFDF attributes into unit-bearing line items."""

import csv
import re
from io import StringIO

from defusedxml import ElementTree

from .imperial import (
    UNITS,
    D,
    ImperialParseError,
    decimal,
    dimensions,
    feet,
    fmt,
    pct,
    steel,
)


def read_rows(data):
    text = data.decode("utf-8-sig")
    if text.lstrip().startswith("<"):
        try:
            root = ElementTree.fromstring(text)
        except ElementTree.ParseError as e:
            raise ValueError("Invalid XFDF export") from e
        raw = []
        for a in root.iter():
            fields = {k.split("}")[-1].lower(): v for k, v in a.attrib.items()}
            if "subject" not in fields:
                continue
            for child in a.iter():
                if child.attrib.get("name"):
                    fields[child.attrib["name"].lower()] = child.attrib.get(
                        "value", child.text or ""
                    )
            raw.append(fields)
    else:
        raw = csv.DictReader(StringIO(text))
    for r in raw:
        row = {k.strip().capitalize(): (v or "").strip() for k, v in r.items() if k}
        row["Subject"] = row.get("Subject") or row.get("Label", "")
        row["Sheet"] = row.get("Sheet") or row.get("Page label", "")
        qty = (
            row.get("Measurement")
            or row.get("Count")
            or row.get("Length")
            or row.get("Area", "")
        )
        m = re.fullmatch(r"([\d.,-]+)\s*([a-zA-Z²³]+)?", qty)
        if m:
            qty = m[1]
            if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", qty):
                qty = qty.replace(",", "")
            row["Unit"] = (row.get("Unit") or row.get("Units") or m[2] or "").upper()
        row["Measurement"] = qty
        yield row


def rollup(data, waste=None, lap="12", schedules=(), sheets=None):
    totals = {}
    warnings = []
    rows = []
    details = []

    def add(key, q):
        totals[key] = totals.get(key, D(0)) + q

    for i, r in enumerate(read_rows(data), 2):
        if i > 50001:
            raise ValueError("Split exports larger than 50,000 measurements")
        tag = r["Subject"].upper()
        sheet = r["Sheet"].upper()
        unit = r.get("Unit", "").upper()
        if re.fullmatch(r"MM|CM|M|M[²³23]|KG|METERS?", unit):
            raise ImperialParseError("Metric units rejected. Use US imperial units.")
        flags = []

        def flag(level, msg, flags=flags, i=i):
            flags.append(level + " · " + msg)
            warnings.append(f"{level} · Row {i} · {msg}")

        if not sheet or (sheets is not None and sheet not in sheets):
            flag("CRITICAL", "Missing or unknown sheet reference")
        parts = [x.strip() for x in tag.split("|")]
        code = parts[1] if len(parts) >= 3 and parts[0] == "DIV03" else tag
        mark = parts[2] if len(parts) > 2 else ""
        percent = str(
            waste
            if waste not in (None, "")
            else ("3" if code in ("PIER", "WALL", "PIER_CY", "WALL_CY") else "5")
        )
        values = {}

        def require(u, unit=unit):
            if unit != u:
                raise ValueError(f"Imperial {u} expected")

        try:
            if code not in UNITS and code not in {
                "WF",
                "PIER",
                "SF",
                "WALL",
                "SOG",
                "EDGE_FORM",
                "CURB",
                "GRADE_BEAM",
                "REBAR",
            }:
                flag("HIGH", "unmapped label " + tag)
                continue
            q = decimal(r["Measurement"])
            if unit == "EA" and int(q) != q:
                raise ValueError("Whole EA count required")
            if code in ("WF", "PIER", "SF", "GRADE_BEAM"):
                matches = [s for s in schedules if s["mark"].strip().upper() == mark]
                if len(matches) != 1:
                    raise ValueError("Missing or ambiguous schedule mark " + mark)
                s = matches[0]
                shape = s["shape"]
                if (
                    shape
                    not in {
                        "WF": ["Wall footing", "Continuous wall footing"],
                        "PIER": ["Round pier", "Square pier", "Rectangular pier"],
                        "SF": ["Spread footing"],
                        "GRADE_BEAM": ["Grade beam"],
                    }[code]
                ):
                    raise ValueError("Schedule shape does not match label")
                continuous = code in ("WF", "GRADE_BEAM")
                require("LF" if continuous else "EA")
                cy, form = dimensions(
                    shape,
                    q if continuous else feet(s["length"]),
                    feet(s["width"]),
                    feet(s["depth"]),
                )
                count = 1 if continuous else q
                values[
                    {"PIER": "PIER_CY", "GRADE_BEAM": "GRADE_BEAM_CY"}.get(
                        code, "FOOTING_CY"
                    )
                ] = cy * count
                values["PIER_SFCA" if code == "PIER" else "WF_SFCA"] = form * count
            elif code == "SOG" or (code == "SOG_CY" and unit == "SF"):
                require("SF")
                t = feet(mark or r.get("Thickness", ""))
                if not D("3.5") <= t * 12 <= 18:
                    flag("HIGH", 'slab thickness outside 3.5"–18"')
                values["SOG_CY"] = q * t / 27
            elif code == "WALL":
                require("LF")
                h = feet(
                    parts[3].removeprefix("H")
                    if len(parts) > 3
                    else r.get("Height", "")
                )
                if h > 30:
                    flag("HIGH", "Wall height exceeds 30 ft")
                values["WALL_CY"], values["WALL_SFCA"] = dimensions(
                    "Wall", q, feet(mark), h
                )
            elif code == "CURB":
                require("LF")
                w, h = mark.split("X")
                values["CURB_CY"] = q * feet(w + '"') * feet(h + '"') / 27
            elif code == "EDGE_FORM":
                require("LF")
                values["EDGE_SFCA"] = q * feet(mark)
            elif code == "REBAR" or (code == "REBAR_LBS" and unit == "LF"):
                require("LF")
                values["REBAR_LBS"] = steel(mark or r.get("Bar"), q, lap)[0]
            else:
                require(UNITS[code])
                if code == "REBAR_TONS":
                    values["REBAR_LBS"] = q * 2000
                else:
                    values[code] = q
            for k, v in values.items():
                if k.endswith("_CY"):
                    v *= pct(percent)
                add(k, v)
                rows.append([sheet, k, fmt(v), UNITS[k]])
                details.append(
                    dict(
                        sheet=sheet,
                        label=tag,
                        code=k,
                        element=code,
                        inputs=r,
                        value=str(v),
                        waste=percent if k.endswith("_CY") else "0",
                        flags=flags,
                    )
                )
        except ImperialParseError as exc:
            if "Metric" in str(exc):
                raise
            flag("CRITICAL", str(exc))
        except ValueError as exc:
            flag("CRITICAL", str(exc))
        finally:
            if flags and not values:
                details.append(
                    dict(
                        sheet=sheet,
                        label=tag,
                        code="REVIEW",
                        element=code,
                        inputs=r,
                        value="0",
                        waste="0",
                        flags=flags,
                    )
                )
    cy = sum((v for k, v in totals.items() if k.endswith("_CY")), D(0))
    lbs = totals.get("REBAR_LBS", D(0))
    if lbs:
        add("REBAR_TONS", lbs / 2000)
        if not cy or not 30 <= lbs / cy <= 300:
            warning = "HIGH · Rebar density outside 30–300 LBS/CY"
            warnings.append(warning)
            for d in details:
                if d["code"] == "REBAR_LBS":
                    d["flags"].append(warning)
    if not rows:
        warnings.append("CRITICAL · No valid quantities")
    return {
        "totals": {k: fmt(v) for k, v in totals.items()},
        "rows": rows,
        "warnings": warnings,
        "lines": details,
        "kpi": [
            fmt(cy),
            fmt(sum((v for k, v in totals.items() if k.endswith("_SFCA")), D(0))),
            fmt(lbs / 2000),
        ],
    }
