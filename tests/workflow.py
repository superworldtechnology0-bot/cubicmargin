"""Run with Python Playwright and Chromium against a guest build, or --emulators on local dev."""

import argparse, secrets, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

args = argparse.ArgumentParser()
args.add_argument("base")
args.add_argument("--emulators", action="store_true")
opt = args.parse_args()
base = opt.base.rstrip("/")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    t = b.new_page(accept_downloads=True)
    t.set_default_timeout(30000)
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))

    def click(text):
        t.get_by_role("button", name=text, exact=True).click()

    def goto(url):
        t.goto(base + url, wait_until="domcontentloaded", timeout=90000)
        t.wait_for_timeout(500)

    def check(s):
        expect(t.locator("main")).to_contain_text(s, timeout=30000)

    def field(n, value):
        t.locator(f'input[name="{n}"]').fill(str(value))

    def save(name, photo=False):
        click("Save scenario")
        t.get_by_placeholder("Ceramic mug · small box").fill(name)
        if photo:
            t.locator("input[type=file]").set_input_files(
                str(Path(__file__).parents[1] / "public/carton.webp")
            )
        if photo:
            expect(t.get_by_text("Replace photo")).to_be_visible()
        click("Save to library")
        t.wait_for_url("**/saved")
        check(name)

    goto("/")
    check("Know your margin")
    if opt.emulators:
        assert base == "http://localhost:3010"
        email = "case" + secrets.token_hex(5) + "@example.com"
        password = secrets.token_urlsafe(20)
        goto("/account")
        click("Create account")
        field("email", email)
        field("password", password)
        click("Create account")
        check("Sign out")
        print("Registered on emulator")
    goto("/calculator")
    check("$17.00")
    expect(t.get_by_role("button", name="Save scenario")).to_be_enabled(timeout=30000)
    t.get_by_role("tab", name="cm / kg").click()
    expect(t.locator("[name=divisor]")).to_have_value("5000")
    click("Reset")
    field("divisor", 0)
    expect(t.get_by_role("button", name="Save scenario")).to_be_disabled()
    click("Reset")
    save("Standard", not opt.emulators)
    t.reload()
    check("Standard")
    if not opt.emulators:
        expect(t.get_by_alt_text("Product")).to_be_visible()
    t.get_by_text("Duplicate", exact=True).click()
    expect(t.get_by_role("button", name="Save scenario")).to_be_enabled()
    field("height", 6)
    check("$24.50")
    save("Short")
    print("Saved, reloaded, duplicated")
    with t.expect_download() as dl:
        click("Export CSV")
    assert "Short" in dl.value.path().read_text()
    goto("/compare")
    check("Short earns $7.50 more per order.")
    for width in [320, 390, 768, 1440]:
        t.set_viewport_size(dict(width=width, height=910))
        assert t.evaluate("document.body.scrollWidth") == width
    if opt.emulators:
        goto("/account")
        click("Sign out")
        check("Sign in")
        goto("/saved")
        check("Save your first scenario")
        goto("/account")
        field("email", email)
        field("password", password)
        click("Sign in")
        check("Sign out")
        print("Signed out and back in")
    goto("/saved")
    check("Standard")
    t.get_by_role("link", name="Edit").first.click()
    click("Save changes")
    t.get_by_placeholder("Ceramic mug · small box").fill("New name")
    click("Update scenario")
    t.wait_for_url("**/saved")
    check("New name")
    for name in ["New name", "Standard"]:
        click("Delete " + name)
        click("Delete")
        expect(t.get_by_role("dialog")).not_to_be_visible()
    check("Save your first scenario")
    assert not errors, errors
    print("CSV, comparison, edit, delete passed on", base)
