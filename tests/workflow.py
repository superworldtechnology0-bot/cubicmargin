"""Browser acceptance test. Run against a disposable demo instance only."""

import os
import shutil
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

expect.set_options(timeout=25000)
base = os.getenv("APP_URL", "http://localhost:3000")
root = Path(".data/apex")
auth = os.getenv("CM_BROWSER_AUTH")
demo = os.getenv("CM_HOSTED_DEMO") == "1"


sizes = {375: 812, 768: 1024, 1440: 900}
specific = int(os.getenv("CM_VIEWPORT", "0"))
widths = [specific] if specific else list(sizes)


def viewport(width):
    return {"width": width, "height": sizes[width]}


with sync_playwright() as driver:
    b = driver.chromium.launch(executable_path=shutil.which("chromium"))
    t = b.new_page(
        viewport=viewport(widths[-1]), permissions=["clipboard-read", "clipboard-write"]
    )
    t.set_default_timeout(45000)
    errors = []

    def track(response):
        if response.status >= 400:
            errors.append((urlsplit(response.url).path, response.status))

    t.on("response", track)
    t.on("pageerror", lambda e: errors.append(str(e)))

    t.on(
        "console", lambda m: errors.append(m.text[:110]) if m.type == "error" else None
    )

    def layout(view, name):
        for width in widths:
            view.set_viewport_size(viewport(width))
            view.wait_for_timeout(380)
            size = view.evaluate("document.documentElement.scrollWidth")
            assert size == width, (name, width, size)
            if os.getenv("CM_CAPTURE"):
                view.screenshot(
                    caret="initial",
                    path=os.environ["CM_CAPTURE"] + name + str(width) + ".png",
                )
        print("Responsive widths passed", name)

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

    def select(label, option):
        t.get_by_role("combobox", name=label).click()
        t.get_by_role("option", name=option, exact=True).click()

    def benchmark(view):
        view.get_by_role(
            "button", name="Benchmark Against Your In-House Estimate"
        ).click()
        view.get_by_label("Your Concrete CY").fill("785.50")
        expect(view.get_by_text("+48.40", exact=True)).to_be_visible()
        view.get_by_role(
            "button", name="Benchmark Against Your In-House Estimate"
        ).click()

    page("/")
    layout(t, "landing")
    assert not t.evaluate(
        """() => [...document.querySelectorAll('a[href^="#"]')].some(a=>!document.getElementById(a.hash.slice(1)))"""
    )
    t.get_by_role("radio", name="Blueprint").click()
    t.get_by_role("radio", name="Site view").click()
    button("Copy RFI").first.click()
    t.wait_for_function(
        "async()=> (await navigator.clipboard.readText()).includes('03 30 00')"
    )
    button("Copy Exclusion").first.click()
    t.wait_for_function(
        "async()=> (await navigator.clipboard.readText()).includes('excluded')"
    )
    with t.expect_download() as sample:
        t.get_by_text("Download Sample Bundle (.zip)", exact=True).click()
    with ZipFile(sample.value.path()) as archive:
        assert archive.testzip() is None
    t.locator("#faq").evaluate("(a)=>a.scrollIntoView()")
    for entry in t.locator("#faq button").all():
        entry.scroll_into_view_if_needed()
        entry.click()
        expect(entry).to_have_attribute("aria-expanded", "true")
    tab("Client Excel Output")
    expect(t.locator("#shield").get_by_text("785.50 CY", exact=True)).to_be_visible()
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
        select("Monthly commercial bids", "5–10")
        button("Request a consultation").click()
        expect(
            t.get_by_text("Demo form validated" if demo else "Consultation requested")
        ).to_be_visible()
        print(
            "Demo form validation passed"
            if demo
            else "Marketing and lead capture passed"
        )
    login("client")
    expect(t.get_by_text("New Bid Package")).to_be_visible()
    layout(t, "portal")
    t.get_by_text("New Bid Package").click()
    for key, v in [
        ("title", "Apex Logistics Warehouse"),
        ("gc", "Summit"),
        ("location", "Dallas, TX"),
        ("due", "2099-01-01T09:00"),
    ]:
        t.locator("[name=" + key + "]").fill(v)
    for zone in ["PST", "MST", "EST", "CST"]:
        select("US time zone", zone)
    layout(t, "intake")
    expect(button("Add documents")).to_be_enabled(timeout=20000)
    button("Add documents").click()
    button("Submit bid package").click()
    expect(t.get_by_text("Add the drawings and project manual PDFs.")).to_be_visible()
    button("Back").click()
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
    for width in widths:
        t.set_viewport_size(viewport(width))
        t.wait_for_function("document.body.scrollWidth === innerWidth")
        t.wait_for_function(
            "document.querySelector('canvas').getBoundingClientRect().width < innerWidth / (innerWidth > 1024 ? 2 : 1)"
        )
    layout(t, "workbench")
    button("Next page").click()
    expect(t.get_by_text("p. 2 / 6")).to_be_visible()
    button("Previous page").click()
    button("Zoom in").click()
    expect(t.get_by_text("125%", exact=True)).to_be_visible()
    button("Zoom out").click()
    t.keyboard.press("Meta+k")
    expect(t.get_by_label("Search workbench")).to_be_visible()
    t.keyboard.press("Escape")
    t.keyboard.press("Control+k")
    query = t.get_by_label("Search workbench")
    query.fill("03 30 00")
    expect(t.get_by_text("Citation", exact=True).first).to_be_visible()
    query.press("Enter")
    expect(t.get_by_text("Spec parameter matrix")).to_be_visible()
    button("Edit").first.click()
    button("Add another citation").click()
    button("Remove source").last.click()
    t.keyboard.press("Escape")
    t.locator("h1").first.click()
    t.keyboard.press("j")
    t.keyboard.press("k")
    t.get_by_role("button", name="Project Manual.pdf · 03 30 00").first.click()
    expect(t.get_by_text("p. 22 / 25", exact=True)).to_be_visible()
    print("PDF citation passed")
    act("risk", lambda: t.keyboard.press("d"))
    act("risk", lambda: t.keyboard.press("a"))
    for i in range(1, 4):
        act("risk", lambda i=i: button("Approve").nth(i).click())
    button("Generate Pre-Bid RFI Pack").click()
    expect(t.get_by_label("GC email text")).to_have_value(
        __import__("re").compile(".*RFI-001", __import__("re").S)
    )
    print("RFI email and keyboard triage passed")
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
    button("Generate Pre-Bid RFI Pack").click()
    expect(t.get_by_label("GC email text")).to_be_visible()
    button("Close RFI Pack").click()
    t.locator("input[name=marked]").set_input_files(root / "Marked Plans.pdf")
    t.locator("input[name=export]").set_input_files(root / "Bluebeam.csv")
    if auth:
        t.locator("input[name=waste]").fill("0")
    act("upload", button("Upload & recalculate").click)
    expect(t.get_by_text("SAFE INPUT CELL").first).to_be_visible()
    t.get_by_role("combobox", name="Measurement revision").click()
    t.get_by_role("option").nth(1).click()
    t.locator("input[name=export]").set_input_files(
        {
            "name": "Revised.csv",
            "mimeType": "text/csv",
            "buffer": (root / "Bluebeam.csv")
            .read_bytes()
            .replace(b"31962.6", b"34576.2")
            .replace(b"1420", b"1562")
            .replace(b"49700", b"53400"),
        }
    )
    act("upload", button("Upload & recalculate").click)
    for changed in ["+48.40 CY", "+142.00 SFCA", "+1.85 TONS"]:
        expect(t.get_by_text(changed, exact=True)).to_be_visible()
    print("Excel dry-run and Rev 0 delta passed")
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
    expect(t.get_by_text("Download ZIP bundle")).to_be_visible()
    layout(t, "delivery")
    benchmark(t)
    t.get_by_label("Search findings").fill("nonexistent concern")
    button("Clear filters").click()
    select("Filter by severity", "CRITICAL")
    button("Copy Pre-Bid RFI").first.click()
    t.wait_for_function(
        """async()=> (await navigator.clipboard.readText())===document.querySelector("article .grid p:last-of-type").innerText.split("Draft RFI · ")[1]"""
    )
    select("Filter by severity", "All risks")
    for label, magic in [
        ("Marked-Up PDF", b"%PDF"),
        ("Client Excel Workbook", b"PK"),
        ("1-Page Risk Report PDF", b"%PDF"),
    ]:
        with t.expect_download() as file:
            t.get_by_role("link", name=label, exact=True).click()
        assert file.value.path().read_bytes().startswith(magic)
    button("Generate Pre-Bid RFI Pack").click()
    with t.expect_download() as pack:
        t.get_by_text("Download RFI PDF").click()
    assert pack.value.path().read_bytes().startswith(b"%PDF")
    button("Create 7-Day Read-Only Share Link").click()
    url = t.get_by_label("Executive share link").input_value()
    external = b.new_page()
    external.set_default_timeout(35000)
    external.on("response", track)
    external.on("pageerror", lambda e: errors.append(str(e)))
    external.on(
        "console", lambda m: errors.append(m.text[:100]) if m.type == "error" else None
    )
    external.goto(url)
    expect(external.get_by_text("QA sign-off certificate")).to_be_visible()
    assert (
        not external.locator("main")
        .locator(
            'form,button:not([data-slot="accordion-trigger"]),input,select,textarea,[contenteditable]'
        )
        .count()
    )
    benchmark(external)
    layout(external, "share")
    external.close()
    button("Revoke link").click()
    expect(button("Revoke link")).to_have_count(0)
    print("Executive view in a separate browser context passed")
    with t.expect_download() as download:
        t.get_by_text("Download ZIP bundle").click()
    if os.getenv("CM_BUNDLE"):
        download.value.save_as(os.environ["CM_BUNDLE"])
    with ZipFile(download.value.path()) as archive:
        assert set(archive.namelist()) == {
            "01 Marked Plans.pdf",
            "02 Client Bid.xlsx",
            "03 Margin Shield.pdf",
            "04 Pre-Bid RFIs.pdf",
        }
        assert archive.testzip() is None
    assert not errors, errors
    print("All observed HTTP responses and browser console checks passed")
    print("Schedules, calibration, upload, release and client download passed")
