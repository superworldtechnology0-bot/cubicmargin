"""Run against the local demo API with the full service stack enabled."""

import os
from io import BytesIO
from pathlib import Path
from time import sleep
from zipfile import ZipFile

import httpx

root = Path(".data/apex")
with httpx.Client(
    base_url=os.getenv("STACK_API", "http://127.0.0.1:8125"), timeout=40
) as c:
    assert c.get("/accounts").json()["demo"]
    c.post("/login", json={"account": "client"}).raise_for_status()
    data = dict(
        title="South Annex · Queue verification",
        gc="Sample GC",
        location="Dallas, TX",
        zone="CST",
        due="2099-02-15T12:00",
        template="standard",
    )
    files = {
        k: (name, (root / name).read_bytes())
        for k, name in [
            ("drawings", "Drawings.pdf"),
            ("specs", "Project Manual.pdf"),
            ("addenda", "Addendum 01.pdf"),
        ]
    }
    id = c.post("/projects", data=data, files=files).raise_for_status().json()["id"]
    for _ in range(50):
        p = c.get("/projects/" + id).raise_for_status().json()
        if p["status"] == "AI_READY_FOR_QA":
            break
        sleep(0.5)
    assert p["status"] == "AI_READY_FOR_QA"
    assert "risks" not in p
    z = ZipFile(BytesIO(c.get("/projects/apex/file/bundle").raise_for_status().content))
    assert len(z.namelist()) == 4
    c.post("/login", json={"account": "engineer"}).raise_for_status()
    p = c.get("/projects/" + id).raise_for_status().json()
    assert (
        len(p["sheets"]) == 6
        and len(p["schedules"]) == 3
        and all(r["verified"] for r in p["risks"])
    )
    print("Intake indexed by worker, sheets and quotes verified, stored ZIP retrieved.")
