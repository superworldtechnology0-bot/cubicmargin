from datetime import datetime, timedelta, timezone
from io import BytesIO

import fitz
import pytest

from backend import fixtures as fx
from backend import release as rel
from backend.compiler import FormulaOverwriteGuardError, compile_excel, workbook
from backend.quantities import rollup


@pytest.mark.parametrize(
    "sheet,ref,state",
    [
        ("Concrete", "C12", "SAFE INPUT CELL"),
        ("Missing", "C12", "SHEET NOT FOUND"),
        ("Concrete", "E28", "BLOCKED — CONTAINS FORMULA"),
        ("Concrete", "XFE1", "INVALID TARGET"),
        ("Concrete", "A0", "INVALID TARGET"),
    ],
)
def test_inspect_mapping(sheet, ref, state):
    check = rel.dry_run(fx.template(), sheet, {"SOG_CY": ref}, {"SOG_CY": "21.10"})
    assert check["rows"][0]["state"] == state
    assert check["rows"][0]["after"] == "21.10"
    assert check["safe"] == (ref == "C12" and sheet == "Concrete")


@pytest.mark.parametrize("error", ["=#REF!", "#VALUE!"])
def test_detect_existing_errors(error):
    wb = workbook(fx.template())
    wb.active["D42"] = error
    out = BytesIO()
    wb.save(out)
    assert not rel.dry_run(out.getvalue(), "Concrete", fx.MAPPING)["safe"]
    with pytest.raises(ValueError, match="Excel error"):
        compile_excel(out.getvalue(), fx.MAPPING, "Concrete", rollup(fx.CSV), [], [])


def test_guard_literal_equals():
    wb = workbook(fx.template())
    wb.active["C12"] = "=client material"
    wb.active["C12"].data_type = "s"
    out = BytesIO()
    wb.save(out)
    with pytest.raises(FormulaOverwriteGuardError):
        compile_excel(out.getvalue(), fx.MAPPING, "Concrete", rollup(fx.CSV), [], [])


def test_multirevision():
    base = rel.revisions({}, "", dict(kpi=["15.33", "900", "2.80"]))
    one = rel.revisions(base, "a1", dict(kpi=["63.73", "1042", "4.65"]))
    two = rel.revisions(one, "a2", dict(kpi=["10.32", "890", "2.80"]))
    assert two["changes"] == {
        "a1": ["+48.40", "+142.00", "+1.85"],
        "a2": ["-5.01", "-10.00", "+0.00"],
    }
    assert rel.revisions(two, "a3", dict(kpi=[], warnings=["invalid"])) == two
    with pytest.raises(ValueError):
        rel.revisions({}, "a3", dict(kpi=[]))


def test_pack(client):
    client.post("/login", json=dict(account="client"))
    path = "/projects/apex/rfi"
    record = client.get(path).json()
    assert len(record["rows"]) == 2
    assert all(
        k in record["email"]
        for k in ["RFI-001", "RFI-002", "p. 22", "03 30 00", "S0.01"]
    )
    with fitz.open(stream=client.get(path + ".pdf").content, filetype="pdf") as doc:
        assert "RFI-002" in doc[0].get_text()
    assert not rel.pack(dict(title="Stage", docs=[], risks=[dict(state="pending")]))[
        "rows"
    ]


def test_share_cycle(client):
    client.post("/login", json=dict(account="client"))
    assert client.post("/projects/missing/share").status_code == 404
    url = "/projects/apex/share"
    first = client.post(url).json()["token"]
    token = client.post(url).json()["token"]
    assert first != token
    client.cookies.clear()

    def read(v):
        return client.post("/share", json={"token": v})

    assert read(first).status_code == 404
    assert read(token + "x").status_code == 404
    result = read(token).json()
    assert result["signer"] == "Morgan Ellis" and result["risks"]
    assert not {
        "docs",
        "org",
        "id",
        "files",
        "notes",
        "template",
        "export",
    }.intersection(result)
    client.post("/login", json={"account": "north"})
    assert client.post(url + "/revoke").status_code == 404
    client.post("/login", json={"account": "client"})
    assert client.post(url + "/revoke").json()["revoked"]
    assert read(token).status_code == 404


def test_expiration():
    t, state = rel.issue("testing", "org", "bid")
    assert (
        604790
        < (
            datetime.fromisoformat(state["expires"]) - datetime.now(timezone.utc)
        ).total_seconds()
        <= 604800
    )
    state["expires"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    assert not rel.authorized(state, t)
    with pytest.raises(ValueError):
        rel.decode_link("rotated", t)


def test_empty_pack_pdf():
    with fitz.open(
        stream=rel.rfi_pdf(dict(title="Concrete", docs=[], risks=[])), filetype="pdf"
    ) as doc:
        assert "No approved" in doc[0].get_text()


@pytest.mark.parametrize(
    "subject",
    [
        "New 48-hour bid request",
        "Bid test request received",
        "Bid package received",
        "Civil review requested",
        "Your concrete bid is ready",
    ],
)
def test_resend_notification(monkeypatch, subject):
    from types import SimpleNamespace

    from apps.engine import mail

    received = []
    monkeypatch.setenv("WEB_ORIGIN", "https://cubicmargin.com")
    monkeypatch.setenv("RESEND_API_KEY", "test")
    monkeypatch.setenv("CM_FROM", "review@example.test")
    monkeypatch.setattr(
        mail.resend.Emails,
        "send",
        lambda body, options: received.append((body, options)),
    )
    mail.send(
        SimpleNamespace(
            id="sample",
            body="Review <Apex>",
            link="/portal",
            subject=subject,
            recipient="recipient@example.test",
        )
    )
    body, options = received[0]
    assert options["idempotency_key"] == "cm-sample"
    assert (
        "attachments" not in body and "https://cubicmargin.com/portal" in body["html"]
    )
    assert "&lt;Apex&gt;" in body["html"] and subject in body["subject"]


@pytest.mark.parametrize(
    "env_key",
    [
        "ALLOWED_ORIGINS",
        "CM_SESSION_KEY",
        "DATABASE_URL",
        "DATABASE_URL_UNPOOLED",
        "CM_SCRATCH",
        "AI_API_KEY",
        "AWS_SECRET_ACCESS_KEY",
        "RESEND_API_KEY",
        "REDIS_URL",
    ],
)
def test_required_settings(env_key):
    from apps.engine.config import validate

    e = {
        k: "present"
        for k in [
            "ALLOWED_ORIGINS",
            "CM_SESSION_KEY",
            "DATABASE_URL",
            "DATABASE_URL_UNPOOLED",
            "CM_SCRATCH",
            "AI_API_KEY",
            "AWS_SECRET_ACCESS_KEY",
            "RESEND_API_KEY",
            "REDIS_URL",
            "WEB_ORIGIN",
            "CM_FROM",
            "CM_NOTIFY",
            "S3_ENDPOINT",
            "S3_BUCKET",
            "AWS_ACCESS_KEY_ID",
            "AI_MODEL",
            "AI_INPUT_USD_PER_MILLION",
            "AI_OUTPUT_USD_PER_MILLION",
        ]
    }
    e.update(APP_ENV="production", AI_PROVIDER="gemini")
    e.pop(env_key)
    with pytest.raises(RuntimeError, match=env_key):
        validate(e)


def test_private_storage_confirmation(monkeypatch):
    import hashlib
    from types import SimpleNamespace
    from urllib.parse import parse_qs, urlsplit

    from botocore.response import StreamingBody

    from apps.engine import storage

    monkeypatch.setenv("S3_BUCKET", "test")
    monkeypatch.setenv("S3_ENDPOINT", "https://test.r2.cloudflarestorage.com")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    storage.client.cache_clear()
    key = storage.newkey("a", "p", "staging")
    raw = fx.book()
    url = storage.presign("a", key, "application/pdf", len(raw))
    query = parse_qs(urlsplit(url).query)
    assert query["X-Amz-Expires"] == ["900"]
    assert "content-length;content-type" in query["X-Amz-SignedHeaders"][0]
    assert "X-Amz-Expires=600" in storage.signed("a", key)
    with pytest.raises(ValueError):
        storage.signed("b", key)
    writes = []

    class Bucket:
        def head_object(self, **kw):
            return dict(
                ContentLength=len(raw), ContentType="application/pdf", ETag="v1"
            )

        def get_object(self, **kw):
            assert kw["IfMatch"] == "v1"
            return dict(Body=StreamingBody(BytesIO(raw), len(raw)))

        def copy_object(self, **kw):
            writes.append(kw)

    storage.client.cache_clear()
    monkeypatch.setattr(storage, "client", Bucket)
    f = SimpleNamespace(
        file_size_bytes=len(raw),
        content_type="application/pdf",
        file_category="SPEC_BOOK",
        project_id="p",
        r2_key=key,
    )
    dest, digest, pages = storage.confirm("a", f)
    assert (
        dest != key
        and digest == hashlib.sha256(raw).hexdigest()
        and pages == 25
        and writes[0]["CopySourceIfMatch"] == "v1"
    )
    f.file_size_bytes += 1
    with pytest.raises(ValueError, match="size"):
        storage.confirm("a", f)


def test_finding_headings_preserve_complete_clauses_and_verbatim_evidence():
    from backend.documents import extract

    sources = [{"id": "manual", "name": "Project Manual.pdf", "kind": "specs"}]
    pages = {
        "manual": {
            "18": "SECTION 01 10 00\n" + fx.TRAP,
            "22": "SECTION 03 30 00\n" + fx.SPEC,
        }
    }
    trap, material = extract(sources, pages)
    assert trap["title"] == "Contract requirement · mockup and liquidated damages"
    assert material["title"].endswith(fx.SPEC)
    for finding, quote in [(trap, fx.TRAP), (material, fx.SPEC)]:
        assert finding["verified"]
        assert finding["citations"][0]["quote"] == quote
