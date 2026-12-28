from decimal import Decimal as D
from pathlib import Path
from io import BytesIO
import json
import pytest, httpx, fitz
from PIL import Image
from apps.engine import ai
from apps.engine.config import validate
from apps.engine.imperial import (
    parse_imperial_to_feet,
    ImperialParseError,
    measure,
    longitudinal,
    mat_grid,
    slab_edge,
    slab,
)
from apps.engine.bluebeam import rollup
from apps.engine.models import Base
from backend.documents import assess, chunks, analyze
from backend.compiler import (
    FormulaOverwriteGuardError,
    validate as validate_cells,
    workbook,
)
from backend.fixtures import template


@pytest.mark.parametrize(
    "expr,expected",
    [
        ("14'-6-3/4\"", D("14.5625")),
        ("12.5 ft", D("12.5")),
        ("14'-6 3/4\"", D("14.5625")),
        ("12'", D(12)),
        ('8"', D(8) / 12),
    ],
)
def test_imperial(expr, expected):
    assert parse_imperial_to_feet(expr) == expected


@pytest.mark.parametrize(
    "bad",
    ["4 cm", "1.1m", "12mm", "1'12\"", '6.5 1/4"', '0/3"', "1'---2\"", "2.5", None],
)
def test_parse_error(bad):
    with pytest.raises(ImperialParseError):
        parse_imperial_to_feet(bad)


def test_geometry():
    assert measure("Wall footing", "27'", "2'", '12"') == dict(
        net="2.00", gross="2.10", form="54.00"
    )
    assert measure("Spread footing", "27'", "2'", '12"')["form"] == "58.00"
    assert measure("Rectangular pier", "2'", "3'", "9'") == dict(
        net="2.00", gross="2.06", form="90.00"
    )
    assert slab_edge("100'", '6"') == 50
    assert slab("540", '6"') == (D(10), D("10.5"))
    assert longitudinal("#3", "100'", 2)[0] == D("84.224")
    assert mat_grid("#4", "10'", "10'", '12"')[0] == D("164.59520")


@pytest.mark.parametrize("unit", ["m", "mm", "cm", "m²"])
def test_metric_exports(unit):
    with pytest.raises(ImperialParseError):
        rollup(("Subject,Measurement,Unit,Sheet\nSOG_CY,4," + unit + ",S1").encode())


def test_taxonomy():
    schedules = [
        dict(mark=mark, length="6'", width="2'", depth='12"', shape=shape)
        for mark, shape in [
            ("WF-1", "Wall footing"),
            ("F-1", "Spread footing"),
            ("P-1", "Square pier"),
            ("GB-1", "Grade beam"),
        ]
    ]
    examples = json.loads(Path("public/div03_taxonomy.json").read_text())["examples"]
    for item in examples:
        r = rollup(
            (
                "Subject,Measurement,Unit,Sheet\n"
                + item["Subject"]
                + ",12,"
                + item["Unit"]
                + ",S1"
            ).encode(),
            None,
            "12",
            schedules,
            {"S1"},
        )
        assert r["rows"], item
    assert rollup(
        b"Subject,Measurement,Unit,Sheet\nDIV03 | WF | WF-1,27,LF,S1",
        None,
        "12",
        schedules,
    )["totals"] == {"FOOTING_CY": "2.10", "WF_SFCA": "54.00"}
    assert (
        rollup(
            b'<xfdf><annots><square subject="DIV03 | SF | F-1" measurement="2" unit="EA" sheet="S1"/></annots></xfdf>',
            None,
            "12",
            schedules,
        )["totals"]["WF_SFCA"]
        == "32.00"
    )
    r = rollup(
        b"Subject,Measurement,Unit,Sheet\nDIV03 | WALL | 12IN | H31FT,20,LF,\nJOINT_LF,-1,LF,S1\nOTHER,1,LF,S1"
    )
    assert all(
        s in " ".join(r["warnings"])
        for s in [
            "HIGH",
            "CRITICAL",
            "30 ft",
            "sheet reference",
            "Negative",
            "unmapped",
        ]
    )


def test_citation_resolution():
    risk = dict(
        citations=[dict(file="f", page=6, section="03 30 00", quote="Use 4,000 PSI")]
    )
    pages = {"f": {"5": "SECTION 03 30 00\nUse 4,000 PSI"}}
    assert assess(risk, pages)["verified"] and risk["citations"][0]["page"] == 5
    risk["citations"][0]["quote"] = "Use 3,000 PSI"
    assert not assess(risk, pages)["verified"]
    assert (
        len(
            chunks(
                "SECTION 07 00 00 concrete waterproofing\nSECTION 26 00 00 conduit\n31 21 00 footing excavations\n07 90 00 roof vent"
            )
        )
        == 2
    )


def test_hybrid():
    img = BytesIO()
    Image.new("RGB", (20, 20), "white").save(img, "PNG")
    with fitz.open() as doc:
        p = doc.new_page()
        p.insert_image(p.rect, stream=img.getvalue())
        p.insert_text(
            (20, 30), "S0.01 General structural notes for concrete slab on grade"
        )
        raw = doc.tobytes()
    _, ss, _ = analyze(raw, dict(kind="drawings", id="f"), lambda b: "image")
    assert ss[0]["type"] == "HYBRID" and ss[0]["vertical"] and ss[0]["thumb"]


def test_formula_guard():
    with pytest.raises(FormulaOverwriteGuardError):
        validate_cells(workbook(template()), {"SOG_CY": "E28"}, "Concrete")


def test_fail_closed():
    with pytest.raises(RuntimeError):
        validate({"APP_ENV": "production"})
    with pytest.raises(RuntimeError):
        validate({"APP_ENV": "production", "AI_PROVIDER": "offline"})
    with pytest.raises(RuntimeError, match="DATABASE_URL_UNPOOLED"):
        validate({"APP_ENV": "production", "AI_PROVIDER": "openai"})
    assert len(Base.metadata.tables) >= 13
    for t in Base.metadata.tables.values():
        if t.name != "organizations":
            assert "organization_id" in t.c


@pytest.mark.parametrize("provider", ["openai", "anthropic", "gemini"])
def test_provider_contract(monkeypatch, provider):
    for k, v in dict(
        AI_PROVIDER=provider,
        AI_API_KEY="unit-test",
        AI_MODEL="model",
        CM_ZDR_CONFIRMED="yes",
        AI_INPUT_USD_PER_MILLION="1",
        AI_OUTPUT_USD_PER_MILLION="2",
    ).items():
        monkeypatch.setenv(k, v)
    sent = []

    def submit(url, **opts):
        sent.append(opts["json"])
        request = httpx.Request("POST", url)
        if len(sent) == 1:
            return httpx.Response(429, request=request)
        output = '{"risks":[]}'
        if provider == "openai":
            assert opts["json"]["store"] is False
            body = {"output": [{"content": [dict(type="output_text", text=output)]}]}
        elif provider == "anthropic":
            body = {"content": [dict(type="text", text=output)]}
        else:
            body = {
                "candidates": [{"content": {"parts": [{"text": output}]}}],
                "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 3},
            }
        body["usage"] = {"input_tokens": 10, "output_tokens": 3}
        return httpx.Response(200, json=body, request=request)

    monkeypatch.setattr(ai.httpx, "post", submit)
    monkeypatch.setattr(ai.time, "sleep", lambda _: None)
    metrics = {}
    assert ai.audit(["source"], metrics) == []
    assert len(sent) == 2 and D(metrics["usd"]) == D("0.000016")


def test_default_allowances():
    r = rollup(
        b"Subject,Measurement,Unit,Sheet\n"
        b"SOG_CY,100,CY,S1\nPIER_CY,100,CY,S1\n"
        b"DIV03 | REBAR | #4,10000,LF,S1"
    )
    assert r["totals"]["SOG_CY"] == "105.00"
    assert r["totals"]["PIER_CY"] == "103.00"
    assert r["totals"]["REBAR_LBS"] == "7481.60"
