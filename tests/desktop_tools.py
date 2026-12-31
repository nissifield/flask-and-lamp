"""Use only staged, disposable offline resources. No classroom or network."""
from pathlib import Path
import sys
import tempfile
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "classroom"))
import desktop_browser as desktop


def main():
    files = {str(p.relative_to(ROOT)): desktop.demo.portable.checksum(p)
             for name in ("docs", "materials") for p in (ROOT / name).rglob("*") if p.is_file()}
    files.update({"private.html": "", "docs/../../private.html": "", "docs/.secret": ""})
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        home = Path(folder)
        url = desktop.learning_pages(home, {"files": files})
        assert not (home / "resources/private.html").exists()
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width": 320, "height": 600})
        page.goto(url)
        expect(page.locator("h1")).to_have_text("Learning tools")
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        links = page.locator("a")
        expect(links).to_have_count(12)
        for a in links.all():
            dest = urlsplit(a.evaluate("a => a.href"))
            path = Path(unquote(dest.path))
            assert dest.scheme == "file" and path.is_relative_to(home) and path.is_file(), dest
            if path.suffix == ".pdf":
                assert path.read_bytes().startswith(b"%PDF-")
        page.keyboard.press("Tab")
        expect(links.first).to_be_focused()
        page.locator('a[href="evidence-review.html"]').press("Enter")
        expect(page.locator("h1").first).to_be_visible()
        browser.close()
    with tempfile.TemporaryDirectory() as folder:
        try:
            desktop.learning_pages(Path(folder), {"files": {"docs/desktop-tools.html": "0" * 64}})
        except ValueError as error:
            assert "changed" in str(error)
        else:
            raise AssertionError("Unexpected file accepted")
    print("PASS offline learning tools, keyboard, narrow display, links and file integrity")


if __name__ == "__main__":
    main()
