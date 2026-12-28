"""Verify the selected print format independently of activity and page counts."""
import re


def check_paper_size(page, engine, size, pdf=None):
    # Firefox can ignore the named page on the worksheet. Its default page
    # needs to see the same choice, including after switching back to A4.
    override = page.evaluate(
        "getComputedStyle(document.documentElement).getPropertyValue('--print-paper').trim()")
    assert override == ("letter" if size == "letter" else ""), (engine, size, override)
    if engine != "chromium":
        return
    if pdf is None:
        pdf = page.pdf(prefer_css_page_size=True, print_background=False)
    # Chromium writes one explicit MediaBox in points per page.
    boxes = re.findall(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", pdf)
    assert boxes and len(boxes) == len(re.findall(rb"/Type\s*/Page\b", pdf)), size
    width, height = (612, 792) if size == "letter" else (595, 842)
    for w, h in boxes:
        assert abs(float(w) - width) < 2 and abs(float(h) - height) < 2, (size, w, h)
