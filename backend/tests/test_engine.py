from decimal import Decimal as D
from io import BytesIO
from zipfile import ZipFile

import fitz
import pytest

from backend import fixtures as fx
from backend.compiler import FormulaOverwriteGuard, compile_excel, formulas, workbook
from backend.documents import analyze, chunks, verify
from backend.quantities import feet, measure, rollup, steel


@pytest.mark.parametrize(
    "s,v",
    [
        ("""14'-6" """, "14.5"),
        ("""14'-6 3/4" """, "14.5625"),
        ("""0'-8" """, D(8) / 12),
        ('8"', D(8) / 12),
        ("12.5'", "12.5"),
    ],
)
def test_feet(s, v):
    assert feet(s) == D(v)


@pytest.mark.parametrize(
    "s", ["1mm", "2 cm", "5m", "10 meters", '0"', "-1'", '1/0"', "1.2"]
)
def test_reject(s):
    with pytest.raises(ValueError):
        feet(s)


def test_calculations():
    assert measure("Wall footing", "27'", "2'", '12"', "10") == dict(
        net="2.00", gross="2.20", form="58.00"
    )
    assert measure("Round pier", "1'", "2'", "9'")["form"] == "56.55"
    assert measure("Square pier", "2'", "2'", "2'")["form"] == "16.00"
    assert measure("Wall", "12'", "1'", "8'")["form"] == "192.00"
    assert steel("#5", D(1000), "10") == (D("1147.30"), D("0.57365"))


def test_markup():
    assert rollup(fx.CSV)["kpi"] == ["785.50", "1420.00", "24.85"]
    assert (
        rollup(
            b'<xfdf><annots><polyline subject="REBAR_LBS" unit="LF" measurement="200" bar="#4"/></annots></xfdf>'
        )["totals"]["REBAR_LBS"]
        == "133.60"
    )
    rows = b'Subject,Measurement,Unit,Thickness\nSOG_CY,500,SF,2"\nUNKNOWN,10,LF,\nWF_SFCA,-1,SFCA,\nREBAR_LBS,12000,LBS,'
    warnings = " ".join(rollup(rows)["warnings"])
    for msg in ["thickness", "unmapped", "Negative", "density"]:
        assert msg in warnings


def test_pages():
    docs = fx.sources()
    assert len(fitz.open(stream=docs["Project Manual.pdf"], filetype="pdf")) == 25
    _, sheets, schedules = analyze(
        docs["Drawings.pdf"], dict(id="a", kind="drawings"), lambda b: "file"
    )
    assert [s["type"] for s in sheets].count("RASTER") == 1 and len(sheets) == 6
    assert len(schedules) == 3 and schedules[0]["mark"] == "WF-1"


def test_specs():
    assert (
        len(
            chunks(
                "SECTION 00 01 00\nSECTION 01 10 00\nSECTION 03 10 00\nSECTION 26 00 00"
            )
        )
        == 3
    )
    p = {"a": {"22": "SECTION 03 30 00\n" + fx.SPEC}}
    c = dict(file="a", page=22, quote=fx.SPEC, section="03 30 00")
    assert verify(c, p)
    for k, v in [
        ("file", "bad"),
        ("page", 142),
        ("section", "03 10 00"),
        ("quote", "not in source"),
    ]:
        assert not verify({**c, k: v}, p)


def test_template_guard():
    raw = fx.template()
    roll = rollup(fx.CSV)
    with pytest.raises(FormulaOverwriteGuard):
        compile_excel(raw, {**fx.MAPPING, "SOG_CY": "E12"}, "Concrete", roll, [], [])
    output = workbook(compile_excel(raw, fx.MAPPING, "Concrete", roll, [], []))
    assert formulas(workbook(raw)) == formulas(output)
    assert output.active["C12"].value == 785.5 and output.active["C24"].value == 24.85
    assert output.sheetnames[-2:] == ["CM_Quantity_Backup", "CM_Spec_Risk_Log"]


def auth(c, role):
    assert c.post("/login", json={"account": role}).is_success


def test_isolation(client):
    client.cookies.clear()
    assert client.get("/projects").status_code == 401
    auth(client, "north")
    assert client.get("/projects").json() == []
    for path in [
        "/projects/apex",
        "/projects/apex/file/bundle",
        "/projects/review/file/marked",
    ]:
        assert client.get(path).status_code == 404
    auth(client, "client")
    assert client.get("/projects/review/file/marked").status_code == 404
    assert client.post("/projects/review/action/deliver", json={}).status_code == 403
    assert "pages" not in client.get("/projects/review").json()


def test_intake(client):
    auth(client, "client")
    data = dict(
        title="Trial",
        gc="GC",
        location="Austin",
        due="2099-01-01T09:00",
        zone="CST",
        template="north",
    )
    files = {
        "drawings": ("Plan.pdf", fx.drawing()),
        "specs": ("Manual.pdf", fx.book()),
        "addenda": ("Add.pdf", fx.book(True)),
    }
    assert client.post("/projects", data=data, files=files).status_code == 404
    data["template"] = "standard"
    id = client.post("/projects", data=data, files=files).json()["id"]
    auth(client, "admin")
    p = client.get("/projects/" + id).json()
    assert p["status"] == "AI_READY_FOR_QA"
    assert len(p["risks"]) == 4
    assert {r["category"] for r in p["risks"]} == {
        "PARAMETER",
        "CONFLICT",
        "DIV 01 TRAP",
        "ADDENDUM",
    }
    assert all(r["verified"] for r in p["risks"])
    assert not any(
        c["section"].startswith("26") for r in p["risks"] for c in r["citations"]
    )
    assert (
        client.post(
            "/projects/" + id + "/action/compile", json={"revision": p["revision"]}
        ).status_code
        == 422
    )


def test_gate(client):
    auth(client, "engineer")
    path = "/projects/review"
    p = client.get(path).json()

    def change(action, code=200, **kwargs):
        nonlocal p
        r = client.post(
            path + "/action/" + action, json=dict(revision=p["revision"], **kwargs)
        )
        assert r.status_code == code, r.text
        if code == 200:
            p = r.json()

    grid = "S1.01 Grid A-B = 28'-0\""
    change("deliver", 422, checks=[True] * 8, grid=grid)
    change("compile", 422)
    risk = p["risks"][0]
    original = [dict(c) for c in risk["citations"]]
    risk["citations"][0]["quote"] = "invented"
    change("risk", **risk)
    change("risk", 422, id=risk["id"], decision="approved")
    change("risk", **{**risk, "citations": original})
    for r in p["risks"]:
        change("risk", id=r["id"], decision="approved")
    change("compile")
    change("deliver", 422, checks=[True] * 8, grid=grid)
    for i, s in enumerate(p["sheets"]):
        change("sheet", index=i, **{**s, "calibrated": True})
    assert not p.get("formula")
    change("compile")
    for i in range(8):
        change("deliver", 422, checks=[j != i for j in range(8)], grid=grid)
    change("deliver", 422, checks=None, grid=grid)
    change("deliver", 422, checks=[True] * 8, grid="")
    change("deliver", 422, checks=[True] * 8, grid="A-B = 7m")
    change("deliver", checks=[True] * 8, grid=grid, signer="forged")
    assert p["signer"] == "Morgan Ellis"
    change("compile", 409)
    auth(client, "client")
    z = ZipFile(BytesIO(client.get(path + "/file/bundle").content))
    assert len(z.namelist()) == 4
    report = fitz.open(stream=z.read("03 Margin Shield.pdf"), filetype="pdf")
    assert len(report) == 1 and "Morgan Ellis" in report[0].get_text()
    assert "p. 22" in report[0].get_text()
