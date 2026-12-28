"""Browser acceptance test. Run against a disposable demo instance only."""

import os, shutil
from pathlib import Path
from zipfile import ZipFile
from playwright.sync_api import sync_playwright, expect

base = os.getenv("APP_URL", "http://localhost:3000")
root = Path(".data/apex")
auth = os.getenv("CM_BROWSER_AUTH")
demo = os.getenv("CM_HOSTED_DEMO") == "1"


with sync_playwright() as driver:
    b = driver.chromium.launch(executable_path=shutil.which("chromium"))
    t = b.new_page(viewport={"width": 1440, "height": 980})
    t.set_default_timeout(20000)
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))

    def page(path):
        t.goto(base + path, wait_until="networkidle", timeout=90000)

    def button(name):
        return t.get_by_role("button", name=name, exact=True)

    def tab(name):
        t.get_by_role("tab", name=name, exact=True).click()

    def login(key):
        page("/login")
        client = key == "client"
        if auth:
            slug, password = Path(auth).read_text().splitlines()
            t.locator("input[name=organization]").fill(slug)
            t.locator("input[name=account]").fill(
                ("client_user" if client else "qa_engineer") + "@" + slug + ".example"
            )
            t.locator("input[name=password]").fill(password)
            button("Sign in").click()
        else:
            t.get_by_role(
                "button",
                name="Lone Star Concrete" if client else "Senior Civil QA Engineer",
            ).click()
        t.wait_for_url("**/portal" if client else "**/workbench")

    def act(name, fn):
        with t.expect_response(
            lambda r: (
                (name == "deliver" and r.url.endswith("/deliver"))
                or "/action/" + name in r.url
                or "%2Faction%2F" + name in r.url
            )
        ) as response:
            fn()
        assert response.value.ok, response.value.text()
        t.wait_for_timeout(180)

    page("/")
    tab("Client Excel Output")
    expect(t.get_by_text("785.50 CY", exact=True)).to_be_visible()
    tab("Bluebeam & QA")
    tab("Margin Shield")
    if not auth:
        for field, val in [
            ("name", "Test estimator"),
            ("company", "QA Sample"),
            ("email", "qa@example.test"),
            ("due", "2099-01-01"),
            ("software", "Bluebeam"),
        ]:
            t.locator("input[name=" + field + "]").fill(val)
        t.locator("[name=bids]").select_option(index=1)
        button("Request 48-Hour Bid Test").click()
        expect(
            t.get_by_text("Demo form validated" if demo else "Bid test requested")
        ).to_be_visible()
        print(
            "Demo form validation passed"
            if demo
            else "Marketing and lead capture passed"
        )
    login("client")
    t.get_by_text("New Bid Package").click()
    for key, v in [
        ("title", "QA workflow test"),
        ("gc", "Summit"),
        ("location", "Dallas, TX"),
        ("due", "2099-01-01T09:00"),
    ]:
        t.locator("[name=" + key + "]").fill(v)
    expect(button("Add documents")).to_be_enabled(timeout=20000)
    button("Add documents").click()
    for k, n in [
        ("drawings", "Drawings"),
        ("specs", "Project Manual"),
        ("addenda", "Addendum 01"),
    ]:
        t.locator("[name=" + k + "]").set_input_files(root / (n + ".pdf"))
    button("Submit bid package").click()
    t.wait_for_url("**/portal/projects/*")
    id = t.url.split("/")[-1]
    print("Intake passed", id)
    login("engineer")
    page("/workbench/projects/" + id)
    expect(t.get_by_text("Sheet index")).to_be_visible(timeout=45000)
    t.wait_for_function('document.querySelector("canvas")?.width > 400')
    for width in (375, 768, 1440):
        t.set_viewport_size({"width": width, "height": 960})
        t.wait_for_function("document.body.scrollWidth === innerWidth")
        t.wait_for_function(
            "document.querySelector('canvas').getBoundingClientRect().width < innerWidth / (innerWidth > 1024 ? 2 : 1)"
        )
    tab("Margin Shield")
    t.get_by_role("button", name="Project Manual.pdf · 03 30 00").first.click()
    expect(t.get_by_text("p. 22 / 25", exact=True)).to_be_visible()
    print("PDF citation passed")
    for i in range(4):
        act("risk", lambda i=i: button("Approve").nth(i).click())
    tab("Schedules")
    expect(t.get_by_text("2.07 CY", exact=False).first).to_be_visible()
    if auth:
        for _ in range(3):
            act("schedule", button("Verify schedule row").first.click)
    tab("Sheets")
    for i in range(6):
        if i == 4:
            for n, v in [
                ("Sheet #", "S3.01"),
                ("Title", "Pier Details"),
                ("Scale", '1/32" = 1\'-0"'),
            ]:
                t.get_by_label(n, exact=True).nth(i).fill(v)
        t.get_by_label("Scale calibrated").nth(i).check()
        act("sheet", button("Save sheet").nth(i).click)
    tab("Bluebeam & Excel")
    t.locator("input[name=marked]").set_input_files(root / "Marked Plans.pdf")
    t.locator("input[name=export]").set_input_files(root / "Bluebeam.csv")
    if auth:
        t.locator("input[name=waste]").fill("0")
    act("upload", button("Upload & recalculate").click)
    act("compile", button("Compile Deliverables").click)
    expect(t.get_by_text("8-point QA sign-off")).to_be_visible()
    t.get_by_label("Calibration reference grid").fill("S1.01 Grid A-B = 28'-0\"")
    for i in range(7):
        t.get_by_role("checkbox").nth(i).check()
    expect(button("Sign & deliver · 7/8")).to_be_disabled()
    t.get_by_role("checkbox").nth(7).check()
    act("deliver", button("Sign & deliver · 8/8").click)
    expect(
        t.get_by_text(
            "Signed by Civil Reviewer" if auth else "Signed by Morgan Ellis",
            exact=False,
        )
    ).to_be_visible()
    login("client")
    page("/portal/projects/" + id)
    with t.expect_download() as download:
        t.get_by_text("Download ZIP bundle").click()
    with ZipFile(download.value.path()) as archive:
        assert set(archive.namelist()) == {
            "01 Marked Plans.pdf",
            "02 Client Bid.xlsx",
            "03 Margin Shield.pdf",
        }
        assert archive.testzip() is None
    assert not errors, errors
    print("Schedules, calibration, upload, release and client download passed")
