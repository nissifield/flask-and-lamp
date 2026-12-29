"""Synthetic AcroForm rehearsal. No input PDF, official forms or family files."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

SIZES = {"a4": (595, 842), "letter": (612, 792)}
LEARNERS = [("Renée", "2028-02-29", True, 1), ("José", "2028-03-01", False, 2)]
LABELS = {"learner": "Learner alias", "day": "Day (YYYY-MM-DD)",
          "reviewed": "Reviewed together", "activity": "Activity"}
CHOICES = ("Choose one", "Reading", "Drawing")


def stream(content, settings=""):
    return f"<< {settings} /Length {len(content)} >>\nstream\n{content}\nendstream"


def sample(width, height, *, flat=False):
    # Emit just this known, one-page layout. Object numbers are fixed below.
    # Keep the controls in reading order, with visible labels and accessible names.
    paint = ["BT /Helv 20 Tf 64 710 Td (Practice record) Tj ET",
             "BT /Helv 12 Tf 64 678 Td (Fictional exercise only. No real learner details.) Tj ET"]
    widgets = []
    controls = [
        ("/Tx", "/MaxLen 24"),
        ("/Tx", "/MaxLen 10"),
        ("/Btn", "/V /Off /AS /Off /AP << /N << /Off 10 0 R /Yes 11 0 R >> >>"),
        ("/Ch", "/Ff 131072 /Opt [" + " ".join(f"({s})" for s in CHOICES) + "] /V (Choose one)"),
    ]
    for index, ((name, label), (kind, options)) in enumerate(zip(LABELS.items(), controls)):
        y = 590 - index * 100
        span = 24 if kind == "/Btn" else 380
        title = label.replace("(", r"\(").replace(")", r"\)")
        paint.append(f"BT /Helv 13 Tf 64 {y + 33} Td ({title}) Tj ET")
        paint.append(f"0.5 w 64 {y} {span} 24 re S")
        widgets.append(f"""<< /Type /Annot /Subtype /Widget /F 4 /P 3 0 R
            /FT {kind} /T ({name}) /TU ({title}) /Rect [64 {y} {64 + span} {y + 24}]
            /DA (/Helv 12 Tf 0 g) {options} >>""")
    fields = "[6 0 R 7 0 R 8 0 R 9 0 R]"
    resources = "<< /Font << /Helv 4 0 R >> >>"
    form = "" if flat else f"/AcroForm << /Fields {fields} /DR {resources} /DA (/Helv 12 Tf 0 g) >>"
    annotations = "" if flat else f"/Annots {fields} /Tabs /R"
    objects = [
        f"<< /Type /Catalog /Pages 2 0 R {form} >>",
        "<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        f"""<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}]
            /Resources {resources} /Contents 5 0 R {annotations} >>""",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        stream("\n".join(paint)),
    ]
    if not flat:
        objects.extend(widgets)
        appearance = "/Type /XObject /Subtype /Form /BBox [0 0 24 24] /Resources << >>"
        objects.extend([stream("q Q", appearance), stream("2 w 4 12 m 10 6 l 20 19 l S", appearance)])
    data = bytearray(b"%PDF-1.7\n")
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(f"{len(data):010} 00000 n \n")
        data.extend(f"{number} 0 obj\n{obj}\nendobj\n".encode("ascii"))
    start = len(data)
    size = len(objects) + 1
    data.extend(f"xref\n0 {size}\n0000000000 65535 f \n".encode())
    data.extend("".join(offsets).encode())
    data.extend(f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    return bytes(data)


def write_samples(folder):
    for size, dimensions in SIZES.items():
        for flat in (False, True):
            name = "paper" if flat else "editable"
            with (folder / f"{name}-{size}.pdf").open("xb") as target:
                target.write(sample(*dimensions, flat=flat))


def check(folder, independent, browser=False):
    import gi
    gi.require_version("Poppler", "0.18")
    from gi.repository import Poppler

    def open_form(path):
        doc = Poppler.Document.new_from_file(path.as_uri(), None)
        assert doc.get_n_pages() == 1 and doc.get_page(0).get_size() == dimensions
        return doc, {m.field.get_name(): m.field for m in doc.get_page(0).get_form_field_mapping()}

    if browser:
        from pdf_practice import exercise
        exercise(folder)
    for size, dimensions in SIZES.items():
        assert not open_form(folder / f"paper-{size}.pdf")[1]
        source = folder / f"editable-{size}.pdf"
        original = source.read_bytes()
        for name, day, reviewed, choice in LEARNERS:
            doc, fields = open_form(source)
            assert {k: f.get_alternate_ui_name() for k, f in fields.items()} == LABELS
            assert not fields["learner"].text_get_text() and not fields["day"].text_get_text()
            assert fields["learner"].text_get_max_len() == 24 and fields["day"].text_get_max_len() == 10
            assert not fields["reviewed"].button_get_state()
            assert fields["activity"].choice_is_item_selected(0)
            fields["learner"].text_set_text(name)
            fields["day"].text_set_text(day)
            fields["reviewed"].button_set_state(reviewed)
            fields["activity"].choice_select_item(choice)
            copy = folder / f"saved-{size}-{choice}.pdf"
            if not browser:
                saved_ok = doc.save(copy.as_uri())
                assert saved_ok
            assert source.read_bytes() == original
            saved_doc, saved = open_form(copy)
            assert saved["learner"].text_get_text() == name
            assert saved["day"].text_get_text() == day
            assert saved["reviewed"].button_get_state() == reviewed
            assert saved["activity"].choice_is_item_selected(choice)
            if independent:
                from pypdf import PdfReader
                reader = PdfReader(copy, strict=True)
                assert list(reader.get_fields()) == list(LABELS)
                assert reader.get_form_text_fields() == {"learner": name, "day": day}
                values = reader.get_fields()
                assert values["reviewed"]["/V"] == ("/Yes" if reviewed else "/Off")
                assert values["activity"]["/V"] == CHOICES[choice]
            if browser:
                # One correction in the editor must keep the other three answers intact.
                if choice == 2:
                    edited_doc, corrected = open_form(folder / f"edited-{size}.pdf")
                    assert corrected["learner"].text_get_text() == "Edited"
                    assert corrected["day"].text_get_text() == day
                    assert corrected["reviewed"].button_get_state() == reviewed
                    assert corrected["activity"].choice_is_item_selected(choice)
                # Re-edit a download in a different application. Never alter the original.
                before = copy.read_bytes()
                saved["learner"].text_set_text("Revised")
                revision = folder / f"revised-{size}-{choice}.pdf"
                assert saved_doc.save(revision.as_uri())
                revised_doc, revised = open_form(revision)
                assert revised["learner"].text_get_text() == "Revised"
                assert revised["reviewed"].button_get_state() == reviewed
                assert copy.read_bytes() == before
            printed = folder / f"print-{size}-{choice}.pdf"
            subprocess.run(["pdftocairo", "-pdf", "-origpagesizes", str(copy), str(printed)], check=True)
            assert not open_form(printed)[1]
            text = subprocess.check_output(["pdftotext", str(printed), "-"], encoding="utf-8")
            for answer in (name, day, CHOICES[choice]):
                assert answer in text, (answer, text)
            # Sample the box interior only, excluding its border. A saved
            # checkbox value can exist even when no mark is visible on paper.
            pixels = subprocess.check_output([
                "pdftoppm", "-singlefile", "-gray", "-r", "72", "-x", "66",
                "-y", str(dimensions[1] - 412), "-W", "20", "-H", "20", str(printed)])
            assert pixels.startswith(b"P5\n20 20\n255\n")
            assert (sum(p < 128 for p in pixels[-400:]) > 20) == reviewed
            for other, other_day, _, _ in LEARNERS:
                if name != other:
                    assert other not in text and other_day not in text
        print(f"{size}: separate editable copies and flattened print previews passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--make-samples", type=Path, help="Create a new folder with blank practice files.")
    options.add_argument("--independent", action="store_true", help="Also reopen copies with pypdf.")
    parser.add_argument("--browser", action="store_true", help="Verify the offline editor’s downloads.")
    args = parser.parse_args()
    if args.make_samples and args.browser:
        parser.error("Choose --browser or --make-samples separately.")
    if args.make_samples:
        args.make_samples.mkdir(mode=0o700)
        write_samples(args.make_samples)
    else:
        if not __debug__:
            parser.error("Run without -O so the checks are enabled.")
        with TemporaryDirectory() as temp:
            write_samples(Path(temp))
            check(Path(temp), args.independent, args.browser)
