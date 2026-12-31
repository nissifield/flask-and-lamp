"""Use only disposable small files to check the offline guide in a browser."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "installer"))
import usb_kit as usb


def exercise(engine, folder):
    browser = engine.launch()
    page = browser.new_page(offline=True, viewport={"width":320, "height":720})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
    page.goto((folder / "START-HERE.html").as_uri())
    file, check = page.locator("#candidate"), page.locator("#check")
    system, status = page.locator("#system"), page.locator("#status")
    expect(check).to_be_disabled()
    page.locator("summary").press("Enter")
    for os_name, installer, wrong in [("ubuntu", usb.UBUNTU, usb.FEDORA), ("fedora", usb.FEDORA, usb.UBUNTU)]:
        system.select_option(os_name)
        expect(page.locator("#install")).to_be_hidden()
        expect(check).to_be_disabled()
        for candidate in [folder / wrong, folder / "changed" / installer, folder / "short" / installer]:
            file.set_input_files(candidate)
            check.press("Enter")
            expect(status).to_have_attribute("data-state", "stop")
            expect(page.locator("#install")).to_be_hidden()
        file.set_input_files(folder / installer)
        check.press("Enter")
        expect(status).to_have_attribute("data-state", "match")
        expect(page.locator("#method")).to_contain_text(installer)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    browser.close()
    print(engine.name, "offline guide accepted only the correct file and reset after OS change")


with TemporaryDirectory() as tmp:
    base = Path(tmp)
    for variant in ("changed", "short"):
        (base / variant).mkdir()
    for file in (usb.UBUNTU, usb.FEDORA):
        (base / file).write_bytes(b"good")
        (base / "changed" / file).write_bytes(b"fake")
        (base / "short" / file).write_bytes(b"x")
    with patch.object(usb, "read_metadata", side_effect=[("a"*64,"inventory"), ("b"*64,"inventory")]):
        try:
            usb.build(base/usb.UBUNTU, base/usb.FEDORA, base/"kit", "A"*40)
        except ValueError as error:
            assert "same classroom" in str(error)
        else:
            raise AssertionError("Accepted mismatched installers")
        assert not (base / "kit").exists()
    (base / "START-HERE.html").write_text(usb.guide(base, "B"*40, "a"*64))
    with sync_playwright() as pw:
        exercise(pw.chromium, base)
        if "--firefox" in sys.argv:
            exercise(pw.firefox, base)
