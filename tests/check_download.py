"""Exercise the standalone desktop installer checker from file:// without a network."""
import hashlib
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = b"offline example\x00\xff"
EXPECTED = hashlib.sha256(PAYLOAD).hexdigest()


def fixture(name="review.deb", data=PAYLOAD):
    return {"name": name, "mimeType": "application/octet-stream", "buffer": data}


def test(page, url):
    errors, requests = [], []
    page.on("request", lambda request: requests.append(request.url))
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    chooser = page.get_by_label("1. Choose your installer")
    code = page.get_by_label("2. Paste the published SHA-256")
    check = page.get_by_role("button", name="Check download")
    clear = page.get_by_role("button", name="Clear")
    status = page.get_by_role("status")
    result = page.locator("code")
    expect(status).to_have_text("Not checked yet.")
    page.keyboard.press("Tab")
    expect(chooser).to_be_focused()
    page.keyboard.press("Tab")
    expect(code).to_be_focused()
    page.keyboard.press("Tab")
    expect(check).to_be_focused()
    page.keyboard.press("Enter")
    expect(chooser).to_be_focused()
    expect(chooser).to_have_attribute("aria-invalid", "true")
    for item, reason in [(fixture("source.zip"), "ending in .deb"), (fixture(data=b""), "empty")]:
        chooser.set_input_files(item)
        check.click()
        expect(status).to_contain_text(reason)
        expect(result).to_be_hidden()
    chooser.set_input_files(fixture())
    for value in ("", EXPECTED[:-1], EXPECTED + "f", "x" * 64, EXPECTED + "  review.deb"):
        code.fill(value)
        check.click()
        expect(status).to_contain_text("exactly 64")
        expect(code).to_be_focused()
        expect(result).to_be_hidden()
    code.fill("  " + EXPECTED.upper() + "\n")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(status).to_contain_text("Match.")
    expect(result).to_have_text(EXPECTED)
    for width, zoom in [(320, 1), (640, 2)]:
        page.set_viewport_size({"width": width, "height": 680})
        page.evaluate("zoom => document.documentElement.style.zoom = zoom", zoom)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    chooser.set_input_files(fixture("review.rpm"))
    check.click()
    expect(status).to_contain_text("Match.")
    chooser.set_input_files(fixture("copy.rpm", PAYLOAD + b"!"))
    expect(status).to_have_text("Not checked yet.")
    expect(result).to_be_hidden()
    check.click()
    expect(status).to_contain_text("Do not install")
    expect(result).to_have_text(hashlib.sha256(PAYLOAD + b"!").hexdigest())
    code.fill("0" * 64)
    expect(status).to_have_text("Not checked yet.")
    expect(result).to_be_hidden()
    check.focus()
    page.keyboard.press("Tab")
    expect(clear).to_be_focused()
    page.keyboard.press("Space")
    expect(code).to_have_value("")
    expect(chooser).to_have_value("")
    # Exercise file limits without allocating an oversized buffer.
    chooser.set_input_files(fixture())
    code.fill(EXPECTED)
    chooser.evaluate("e => Object.defineProperty(e.files[0], 'size', {value: 268435457, configurable:true})")
    check.click()
    expect(status).to_contain_text("exceeds 256 MiB")
    chooser.evaluate("e => delete e.files[0].size")
    page.evaluate("File.prototype.arrayBuffer = async () => {throw Error('private path')}; undefined")
    check.click()
    expect(status).to_contain_text("check failed")
    expect(status).not_to_contain_text("private path")
    expect(result).to_be_hidden()
    # A matching read finishing after a change must never approve the new input.
    page.evaluate("""File.prototype.arrayBuffer = () => new Promise(resolve => {
        window.finishRead = () => resolve(new Uint8Array([1,2,3]).buffer)
    }); undefined""")
    code.fill(hashlib.sha256(bytes([1, 2, 3])).hexdigest())
    check.click()
    expect(status).to_contain_text("Checking")
    clear.click()
    page.evaluate("window.finishRead()")
    expect(check).to_be_enabled()
    expect(status).to_have_text("Not checked yet.")
    expect(result).to_be_hidden()
    assert page.evaluate("localStorage.length + sessionStorage.length") == 0
    assert requests == [url], requests
    assert not errors, errors


if __name__ == "__main__":
    with TemporaryDirectory() as folder, sync_playwright() as pw:
        page_file = copyfile(ROOT / "docs/check-download.html", Path(folder) / "check-download.html")
        browser = pw.chromium.launch()
        context = browser.new_context(offline=True)
        test(context.new_page(), page_file.as_uri())
        unavailable = context.new_page()
        unavailable.add_init_script("Object.defineProperty(window, 'crypto', {value: undefined})")
        unavailable.goto(page_file.as_uri())
        expect(unavailable.get_by_role("status")).to_contain_text("cannot check")
        expect(unavailable.get_by_role("button", name="Check download")).to_be_disabled()
        browser.close()
    print("Offline download comparison, keyboard, zoom, privacy and error states passed")
