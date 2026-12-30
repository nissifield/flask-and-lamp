"""Synthetic document exchange rehearsal. See docs/workspace.md for dependencies and scope."""
import argparse
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.util import Inches


FILES = ("plan.docx", "trials.xlsx", "report.pptx")
TITLE = "Bridge study"
NOTES = "Presenter only: ask about the span."
MARKS = ("River edit", "Garden edit")


def require(ok, description):
    if not ok:
        raise ValueError(description)


def make_samples(folder):
    # Only synthetic data. Never copy external documents, templates or images.
    plan = Document()
    plan.core_properties.author = "Demo adult"
    plan.add_heading(TITLE, level=1)
    plan.add_paragraph("Paper & pencils").runs[0].bold = True
    table = plan.add_table(rows=2, cols=2)
    table.style = "Table Grid"
    table.cell(0, 0).text = "River"
    table.cell(0, 1).text = "Garden"
    plan.add_paragraph("Span in centimetres: ")._p.append(parse_xml(
        f'<w:sdt {nsdecls("w")}><w:sdtPr><w:alias w:val="Span"/><w:text/></w:sdtPr>'
        '<w:sdtContent><w:r><w:t>12</w:t></w:r></w:sdtContent></w:sdt>'))
    plan.save(folder / FILES[0])

    book = Workbook()
    book.properties.creator = "Demo adult"
    sheet = book.active
    sheet.title = "Trials"
    for row in (("Shape", "Pencils"), ("Flat", 2), ("Folded", 6), ("Total", "=SUM(B2:B3)")):
        sheet.append(row)
    chart = BarChart()
    chart.title = "Load by shape"
    chart.add_data(Reference(sheet, min_col=2, min_row=2, max_row=3))
    chart.set_categories(Reference(sheet, min_col=1, min_row=2, max_row=3))
    sheet.add_chart(chart, "A7")
    sheet.column_dimensions["A"].width = 20
    sheet.column_dimensions["B"].width = 20
    book.save(folder / FILES[1])

    slides = Presentation()
    slides.core_properties.author = "Demo adult"
    image = Image.new("RGB", (500, 180), "white")
    ImageDraw.Draw(image).line([(30, 150), (30, 60), (470, 60), (470, 150)], "#165e63", 18)

    picture = BytesIO()
    image.save(picture, format="PNG")
    for title in ("River", "Garden"):
        slide = slides.slides.add_slide(slides.slide_layouts[5])
        slide.shapes.title.text = title
        slide.shapes.add_picture(picture, Inches(1), Inches(2), width=Inches(8))
        slide.notes_slide.notes_text_frame.text = NOTES
    slides.save(folder / FILES[2])


def convert(files, folder, extension):
    executable = shutil.which("libreoffice") or shutil.which("soffice")
    require(executable, "Install LibreOffice first")
    subprocess.run([executable, "-env:UserInstallation=" + (folder / "profile").as_uri(),
                    "--headless", "--convert-to", extension, "--outdir", str(folder),
                    *map(str, files)], check=True, timeout=90, stdout=subprocess.DEVNULL)
    for path in files:
        require((folder / path.with_suffix("." + extension).name).is_file(),
                f"Missing {extension} output for {path.name}")


def check_field(fields):
    require(any("12" == "".join(field.itertext()).strip() and field.find(".//{*}text") is not None
                for field in fields), "Lost editable text field or value")


def check_samples(folder, edited=False, check_field=check_field):
    plan = Document(folder / FILES[0])
    require(plan.paragraphs[0].text == TITLE and plan.paragraphs[0].style.name == "Heading 1",
            "Lost heading or heading style")
    require(plan.paragraphs[1].text == "Paper & pencils" and plan.paragraphs[1].runs[0].bold,
            "Lost special characters or emphasis")
    table = plan.tables[0]
    require(len(table.rows) == 2 and [c.text for c in table.rows[0].cells] == ["River", "Garden"],
            "Changed table")
    with ZipFile(folder / FILES[0]) as archive:
        xml = ElementTree.fromstring(archive.read("word/document.xml"))
        check_field(xml.findall(".//{*}sdt"))
    if edited:
        require(tuple(c.text for c in table.rows[1].cells) == MARKS, "Missing document edits")

    trial = load_workbook(folder / FILES[1])["Trials"]
    require(trial["B4"].value == "=SUM(B2:B3)", "Changed total formula")
    require([trial[key].value for key in ("A2", "B2", "A3", "B3")] == ["Flat", 2, "Folded", 6],
            "Changed source data")
    with ZipFile(folder / FILES[1]) as archive:
        charts = [item for item in archive.namelist() if item.startswith("xl/charts/chart")
                  and item.endswith(".xml")]
        require(len(charts) == 1, "Lost or duplicated chart")
        chart = ElementTree.fromstring(archive.read(charts[0]))
        require(chart.find(".//{*}barChart") is not None, "Changed chart type")
    if edited:
        require((trial["A5"].value, trial["B5"].value) == MARKS, "Missing spreadsheet edits")

    report = Presentation(folder / FILES[2])
    require(len(report.slides) == 2, "Slide count changed")
    for index, slide in enumerate(report.slides):
        expected = MARKS[index] if edited else ("River", "Garden")[index]
        require(slide.shapes.title.text == expected, "Changed slide title or order")
        pictures = [shape for shape in slide.shapes if getattr(shape, "image", None)]
        require(len(pictures) == 1, "Lost or duplicated image")
        image = pictures[0]
        position = (image.left, image.top, image.width, image.height)
        require(all(abs(value - Inches(target)) <= Inches(.05)
                    for value, target in zip(position, (1, 2, 8, 2.88))), "Changed image layout")
        require(slide.shapes.title.top + slide.shapes.title.height <= image.top, "Overlapping title")
        require(slide.has_notes_slide and NOTES in slide.notes_slide.notes_text_frame.text, "Lost notes")


def check_print(folder, edited=False):
    cases = [("plan", 1, [TITLE, "Paper & pencils", "12"]), ("trials", 1, ["Total", "8", "Load by shape"]),
             ("report", 2, list(MARKS if edited else ("River", "Garden")))]
    for name, pages, labels in cases:
        output = subprocess.check_output(["pdftotext", str(folder / (name + ".pdf")), "-"],
                                         timeout=15).decode()
        require(len([p for p in output.split("\f") if p.strip()]) == pages, f"{name}: page count")
        text = " ".join(output.split())
        require(all(label in text for label in labels), f"{name}: expected PDF text missing")
        require(NOTES not in text, "Presenter note leaked into printout")
        if edited:
            require(all(mark in text for mark in MARKS), f"{name}: missing edits on paper")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--prepare", type=Path, help="Write fresh fictional samples to a new folder")
    action.add_argument("--check-edits", type=Path, help="Read back a trusted test export as described in the guide")
    args = parser.parse_args()
    if args.prepare:
        args.prepare.mkdir(mode=0o700)
        make_samples(args.prepare)
        check_samples(args.prepare)
        print("Three synthetic files ready. Use test accounts only.")
        return
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        if args.check_edits:
            source = args.check_edits.resolve()
            check_samples(source, edited=True)
        else:
            source = work / "input"
            source.mkdir()
            make_samples(source)
            check_samples(source)
        for name in FILES:
            convert([source / name], work, Path(name).suffix[1:])
        check_samples(work, edited=bool(args.check_edits))
        require(load_workbook(work / FILES[1], data_only=True)["Trials"]["B4"].value == 8,
                "Total did not recalculate")
        convert([work / name for name in FILES], work, "pdf")
        check_print(work, edited=bool(args.check_edits))
        print("Local round trip passed for DOCX, XLSX, PPTX and four PDF pages.")


if __name__ == "__main__":
    main()
