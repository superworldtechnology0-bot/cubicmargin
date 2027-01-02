import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from api.demo import app, cache

# Check that independent browsers cannot share an uploaded bid.
with (
    TestClient(app, base_url="https://testserver") as x,
    TestClient(app, base_url="https://testserver") as y,
):

    def route(a):
        return "/api/demo?route=" + a

    def client(c, path, data):
        r = c.post(route(path), json=data)
        r.raise_for_status()
        return r.json()

    calc = client(
        x, "tools/slab-change", {"area": "7840.80", "before": "6", "after": "8"}
    )
    assert calc["delta"] == "+48.40" and "cm_preview" not in x.cookies
    for c in x, y:
        print(client(c, "login", {"account": "client"}))
        assert len(c.get(route("/projects")).raise_for_status().json()) == 2
    root = Path(".data/apex")
    data = dict(
        title="Vercel",
        gc="Synthetic",
        location="Dallas",
        zone="CST",
        due="2099-01-01T09:00",
        template="standard",
    )
    files = {
        k: (n, (root / n).read_bytes())
        for k, n in [
            ("drawings", "Drawings.pdf"),
            ("specs", "Project Manual.pdf"),
            ("addenda", "Addendum 01.pdf"),
        ]
    }
    a = (
        x.post(route("/projects"), data=data, files=files)
        .raise_for_status()
        .json()["id"]
    )
    for c in x, y:
        client(c, "login", {"account": "engineer"})
    assert y.get(route("/projects/" + a)).status_code == 404
    p = x.get(route("/projects/" + a)).raise_for_status().json()
    assert p["status"] == "AI_READY_FOR_QA"
    # Even after adding a second Apex bid, revisions must be atomic.
    owner = hashlib.sha256(x.cookies["cm_preview"].encode()).hexdigest()
    snapshot = cache.get(owner)
    assert "archive" in snapshot and "parts" not in snapshot
    assert len(json.dumps(snapshot).encode()) < 2_000_000
    print("Session isolation verified and ready,", len(p["sheets"]), len(p["risks"]))
    client(x, "login", {"account": "client"})
    token = client(x, "/projects/apex/share", {})["token"]
    y.cookies.clear()
    assert client(y, "/share", {"token": token})["signer"] == "Morgan Ellis"
    assert y.get(route("/projects/apex")).status_code == 401
    client(x, "/projects/apex/share/revoke", {})
    assert y.post(route("/share"), json={"token": token}).status_code == 404
    print("Anonymous executive view and revocation passed")

    # Anonymous submission gets an isolated demo session without a portal login.
    contact = {
        "name": "Example",
        "role": "Chief estimator",
        "company": "Test",
        "email": "user@example.test",
        "bids": "5–10",
        "project": "Warehouse",
        "zone": "CST",
        "due": "2099-01-01T09:00",
        "nda": True,
    }
    receipt = (
        y.post(
            route("shadow/submit"),
            data={"contact": json.dumps(contact)},
            files={"DRAWINGS": files["drawings"], "SPEC_BOOK": files["specs"]},
        )
        .raise_for_status()
        .json()
    )
    query = {"token": receipt["token"]}
    assert client(y, "shadow/status", query)["id"] == receipt["id"]
    assert y.get(route("projects")).status_code == 401
    assert x.post(route("shadow/status"), json=query).status_code == 404
    print("Anonymous shadow intake, tracking and isolation passed")
    y.cookies.clear()
    assert y.post(route("shadow/status"), json=query).status_code == 404
