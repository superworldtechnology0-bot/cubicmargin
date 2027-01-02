import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import fitz
import pytest

from backend import fixtures, release, shadow
from backend.compiler import report, workbook

contact = dict(
    name="Alex Reed",
    role="Estimator",
    company="Example",
    email="alex@example.test",
    project="Apex",
    bids="1–4",
    zone="CST",
    due="2099-02-01T10:00",
    nda=True,
)


def test_intake_is_private(client):
    docs = fixtures.sources()
    files = {
        key: (name, docs[name])
        for key, name in zip(
            shadow.KINDS,
            [
                "Drawings.pdf",
                "Project Manual.pdf",
                "Addendum 01.pdf",
                "Bid Template.xlsx",
            ],
            strict=True,
        )
    }
    client.post("/logout")
    result = (
        client.post(
            "/shadow/submit", data={"contact": json.dumps(contact)}, files=files
        )
        .raise_for_status()
        .json()
    )
    assert result["status"] == "INTAKE" and result["zone"] == "CST"
    token = result["token"]
    status = (
        client.post("/shadow/status", json={"token": token}).raise_for_status().json()
    )
    assert set(status) == {"id", "status", "target", "zone", "awaiting_nda"}
    assert (
        client.post("/shadow/status", json={"token": "x" + token[1:]}).status_code
        == 404
    )
    for role in ["client", "north", "engineer"]:
        client.post("/login", json={"account": role}).raise_for_status()
        assert client.get("/projects/" + result["id"]).status_code == 404
    for bad in [dict(nda=False), dict(due="2010-01-02T10:00"), dict(zone="GMT")]:
        assert (
            client.post(
                "/shadow/submit",
                data={"contact": json.dumps(contact | bad)},
                files=files,
            ).status_code
            == 422
        )
    assert (
        client.post(
            "/shadow/submit",
            data={"contact": json.dumps(contact)},
            files={"DRAWINGS": files["DRAWINGS"]},
        ).status_code
        == 422
    )


def test_public_sample_and_proposal_exports(client):
    client.post("/logout")
    for raw in [
        client.get("/sample/bundle").raise_for_status().content,
        Path("public/samples/Apex-Deliverables.zip").read_bytes(),
    ]:
        with ZipFile(BytesIO(raw)) as z:
            assert z.testzip() is None
            for name in ["03 Margin Shield.pdf", "04 Pre-Bid RFIs.pdf"]:
                with fitz.open("pdf", z.read(name)) as pdf:
                    text = " ".join(" ".join(page.get_text().split()) for page in pdf)
                    assert "Bid Proposal Exclusions & Qualifications" in text
                    assert "03 30 00 p. 22" in text
                    if name.startswith("03"):
                        assert len(pdf) == 1


def test_only_approved_grounded_qualifications_are_exported():
    finding = dict(
        state="approved",
        verified=True,
        category="EXCLUSION",
        title="Custom",
        rfi="Clarify",
        severity="HIGH",
        qualification="Off-site work excluded.",
        citations=[dict(file="1", section="A1", page=2, quote="Excluded work")],
    )
    data = dict(
        title="Review",
        docs=[dict(name="A.pdf", id="1", kind="drawings")],
        risks=[
            finding,
            finding | dict(state="pending"),
            finding | dict(verified=False),
            finding | dict(state="dismissed"),
        ],
    )
    assert release.pack(data)["exclusions"] == ["1. Off-site work excluded. (A1 p. 2)"]
    with fitz.open("pdf", report(data)) as pdf:
        assert "Off-site work excluded." in pdf[0].get_text()


def test_default_template_is_quantities_only():
    raw, cfg = shadow.quantity_sheet()
    w = workbook(raw)
    assert all(w[cfg["sheet"]][cell].value is None for cell in cfg["mapping"].values())
    with pytest.raises(ValueError):
        shadow.validate_files(["SPEC_BOOK", "BLUEBEAM_CSV"])
