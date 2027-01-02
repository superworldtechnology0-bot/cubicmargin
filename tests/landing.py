"""Exercise the public landing page and account-free training intake with synthetic files."""

import os
import shutil
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

base = os.getenv("APP_URL", "http://localhost:3000")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which("chromium"))
    p = b.new_page(permissions=["clipboard-read", "clipboard-write"])
    expect.set_options(timeout=20000)
    p.set_default_timeout(60000)
    errs: list[str] = []
    p.on("pageerror", lambda e: errs.append(str(e)))

    def record_console(message):
        if message.type == "error":
            errs.append(message.text)

    def record_response(response):
        if response.status >= 400:
            errs.append(f"{response.status} {response.url.split('?')[0][:60]}")

    p.on("console", record_console)
    p.on("response", record_response)

    def shot(name, delay=380):
        p.wait_for_timeout(delay)
        assert p.evaluate("document.documentElement.scrollWidth") == w, (
            name,
            w,
            p.evaluate("document.documentElement.scrollWidth"),
        )
        if os.getenv("CM_CAPTURE"):
            p.screenshot(
                caret="initial", path=Path(os.environ["CM_CAPTURE"]) / f"{name}{w}.png"
            )

    def go(path):
        p.goto(base + path, wait_until="networkidle", timeout=120000)

    for w, h in [(1440, 900), (768, 1024), (375, 812)]:
        p.set_viewport_size(dict(width=w, height=h))
        go("/")
        p.locator("img.scene-image").evaluate_all(
            "(images)=> Promise.all(images.map(img=>img.decode()))"
        )
        shot("site", 1250)
        if w >= 1024:
            p.get_by_role("button", name="Services").click()
            expect(p.get_by_role("menuitem", name="Concrete scope")).to_be_visible()
        else:
            p.get_by_role("button", name="Open navigation").click()
            expect(
                p.get_by_role("dialog").get_by_text("Concrete scope")
            ).to_be_visible()
        p.keyboard.press("Escape")
        p.get_by_role("radio", name="Blueprint").click()
        shot("plan", 750)
        p.locator("#faq").evaluate("(a)=>a.scrollIntoView()")
        shot("faq")
        for x in p.locator("#faq button").all():
            x.click()
            p.wait_for_timeout(180)
            print("faq", w, x.text_content(), x.get_attribute("aria-expanded"))
            expect(x).to_have_attribute("aria-expanded", "true")
        dock = p.locator(".audit-dock").bounding_box()
        assert dock and dock["x"] >= 0 and dock["x"] + dock["width"] <= w
        p.get_by_role("button", name="Dismiss audit reminder").click()
        for key in ["shield", "deliverables", "how", "scope", "pricing", "request"]:
            p.locator("#" + key).evaluate("(a)=>a.scrollIntoView()")
            shot(key, 750 if key in ["shield", "how"] else 240)
        p.locator('a[href="/shadow-audit"]').first.click()
        p.wait_for_url("**/shadow-audit")
        expect(p.get_by_text("Submit shadow audit")).to_be_enabled()
        expect(p.get_by_text("synthetic", exact=False).first).to_be_visible()
        shot("audit")
        p.get_by_text("Review confidentiality terms").click()
        expect(p.get_by_role("dialog")).to_be_visible()
        p.keyboard.press("Escape")
        for name, val in dict(
            name="Jane Example",
            email="test@example.test",
            company="Apex",
            role="Estimator",
            project="Warehouse",
            due="2099-01-01T09:00",
        ).items():
            p.locator("#" + name).fill(val)
        p.locator("#bids").click()
        p.get_by_role("option", name="1–4", exact=True).click()
        expect(p.get_by_text("Retainers are designed", exact=False)).to_be_visible()
        p.locator("#zone").click()
        p.get_by_role("option", name="PST").click()
        for cat, f in zip(
            ["DRAWINGS", "SPEC_BOOK", "ADDENDUM", "CLIENT_TEMPLATE"],
            [
                "Drawings.pdf",
                "Project Manual.pdf",
                "Addendum 01.pdf",
                "Bid Template.xlsx",
            ],
        ):
            p.locator("input[name=" + cat + "]").set_input_files(Path(".data/apex") / f)
        p.get_by_text("Submit shadow audit").click()
        expect(p.get_by_text("Please acknowledge", exact=False)).to_be_visible()
        p.locator("#nda").click()
        shot("files")
        p.get_by_text("Submit shadow audit").click()
        expect(p.get_by_text("Track audit status")).to_be_visible()
        shot("receipt")
        p.get_by_text("Track audit status").click()
        expect(p.get_by_role("heading", name="Intake", exact=True)).to_be_visible()
        shot("tracker")
        print("OK audit and tracking", w, errs)
    assert not errs, errs
