"""Run the public site and estimator-tool acceptance checks with Playwright."""

import os
import shutil
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

base = os.getenv("APP_URL", "http://localhost:3000")
captures = os.getenv("CM_CAPTURE")
expect.set_options(timeout=30000)
with sync_playwright() as driver:
    browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(permissions=["clipboard-read", "clipboard-write"])
    page.set_default_timeout(60000)
    issues: list[str] = []

    def log(response):
        if response.status >= 400:
            issues.append(f"{urlsplit(response.url).path} {response.status}")

    page.on("response", log)
    page.on("pageerror", lambda e: issues.append(str(e)[:140]))
    page.on(
        "console", lambda m: issues.append(m.text[:140]) if m.type == "error" else None
    )

    def shot(name):
        page.wait_for_timeout(560)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
        if captures:
            page.screenshot(caret="initial", path=Path(captures) / f"{name}-{w}.png")

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def compare():
        button("Calculate change").click()
        expect(button("Copy calculation")).to_be_visible()

    for w, h in [(1440, 900), (768, 1024), (375, 812)]:
        page.set_viewport_size({"width": w, "height": h})
        page.goto(base + "/", wait_until="networkidle", timeout=120000)
        page.wait_for_timeout(980)
        shot("structure")
        page.get_by_role("radio", name="Blueprint").click()
        shot("blueprint")
        page.get_by_role("radio", name="Site view").click()
        button("Scroll to explore").click()
        expect(button("Show the quantity change")).to_be_visible()
        page.wait_for_timeout(830)
        shot("revision")
        button("Show the quantity change").click()
        expect(page.get_by_text("Try your own dimensions")).to_be_visible()
        page.wait_for_timeout(830)
        shot("impact")
        page.get_by_text("Try your own dimensions").click()
        expect(page.locator("#lab")).to_be_in_viewport()
        page.wait_for_timeout(700)
        if page.locator(".audit-dock").is_visible():
            button("Dismiss audit reminder").click()
        expect(page.locator(".calc-result")).to_contain_text("+48.40 CY")
        page.locator(".lab-card").evaluate("e=>e.scrollIntoView({block:'center'})")
        shot("calculator")
        slider = page.get_by_role("slider", name="Rotate slab")
        slider.press("ArrowRight")
        expect(slider).to_have_attribute("aria-valuenow", "35")
        button("Reset slab view").click()
        expect(slider).to_have_attribute("aria-valuenow", "34")
        page.get_by_label("Revised area").fill("324")
        page.get_by_label("Original thickness").fill("8 1/2")
        page.get_by_label("New thickness").fill("6")
        page.get_by_role("switch", name="Include 5% waste").click()
        compare()
        expect(page.locator(".calc-result")).to_contain_text("-2.63 CY")
        button("Copy calculation").click()
        page.wait_for_function(
            "async()=> (await navigator.clipboard.readText()).includes('-2.50 CY')"
        )
        with page.expect_download() as download:
            button("Export CSV").click()
        assert (
            "324,8.50,6.00,5,8.50,6.00,-2.50,6.30,-2.63"
            in download.value.path().read_text()
        )
        button("Reset sample").click()
        expect(page.locator(".calc-result")).to_contain_text("+48.40 CY")
        print(
            "Three chapters, 3D rotation, fraction, reduction, waste, export and clipboard passed",
            w,
        )
    page.goto(base + "/", wait_until="networkidle")
    page.evaluate("window.scrollTo({top:innerHeight*.9,behavior:'instant'})")
    expect(button("Show the quantity change")).to_be_visible()
    page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    expect(page.locator("h1")).to_be_visible()
    button("Skip animation").click()
    expect(button("Enable motion")).to_be_visible()
    assert page.evaluate(
        'document.querySelector(".hero-track").offsetHeight <= innerHeight'
    )
    button("Enable motion").click()
    expect(button("Skip animation")).to_be_visible()
    print("Reverse scroll and manual animation controls passed")
    page.emulate_media(reduced_motion="reduce")
    page.goto(base + "/", wait_until="networkidle")
    expect(button("Skip animation")).to_be_hidden()
    assert page.evaluate(
        'document.querySelector(".hero-track").offsetHeight <= innerHeight'
    )
    button("Scroll to explore").click()
    expect(page.locator("#lab")).to_be_in_viewport()
    page.goto(base + "/tools/slab-change", wait_until="networkidle")
    expect(page.locator(".calc-result")).to_contain_text("+48.40 CY")
    shot("standalone")
    assert not issues, issues
    print("Reduced motion, standalone calculator and console passed")
