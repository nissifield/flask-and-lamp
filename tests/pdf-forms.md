# Practise with a fillable PDF offline

Flask and Lamp does not fill an existing PDF in this preview. Use a trusted
local PDF reader with form support, such as the built-in viewer in desktop
Firefox. These practice files use invented details. They are not school forms.

1. Keep the blank original. On a private computer, save a separate working
   copy outside shared or synced folders. Disconnect from the internet.
2. Open the working copy in your local reader. If there is a **Show Forms**
   button, choose it. Press **Tab** to move between fields. Type an alias and
   a date like **2028-02-29**. Check **Reviewed together** and choose **Reading**.
3. Check every answer. Zoom in and look for missing letters, a cut-off date,
   invisible ticks or a choice that has changed. A field can stop accepting
   characters without telling you. A date box can accept an impossible date.
4. Use **Save As** or the viewer's download button to save a **new** PDF with
   changes. Close the reader and reopen that file. Check that your answers
   are present and still editable. Start from the blank original for each learner.
5. For paper, choose the matching paper size and check the print preview.
   **Print to PDF** may make a fixed copy that loses editable fields. Keep the
   editable copy separately. Check the printed answers and tick marks too.
6. Treat every saved copy as private and potentially unencrypted. On a shared
   computer, close the document and remove unwanted downloads, print files and
   practice copies. Closing a tab does not remove saved files.

If there are no controls, try the blank paper copy and write by hand.
If the original is locked, signed, damaged, unexpectedly large, asks to run
actions or displays an unsupported form message, stop. Ask the issuer for an
accessible blank alternative. Avoid uploading private records to a converter.

## Preparing practice files

From the repository root, a helper can create a new folder using Python 3.
The generator takes no input files. It creates blank A4 and US Letter versions,
each with an editable and a paper-only layout.

```sh
python3 -B tests/pdf_forms.py --make-samples practice
```

## Repeating the checks for issue #153

Use system Python with PyGObject and Poppler, plus the Poppler utilities
`pdftocairo`, `pdftotext` and `pdftoppm`. The optional second reader uses
pypdf. These are test tools only. No PDF reader is shipped with the project.

```sh
python3 -B tests/pdf_forms.py
python3 -B tests/pdf_forms.py --independent
```

The test generates fresh forms in a temporary folder and fills four copies
using Poppler. It checks that the original is unchanged, two fictional learners
stay separate, accented names and dates survive, and each saved choice and
checkbox reopens correctly. The independent check also reads the saved fields
with pypdf. The print check creates fixed PDFs at the original page size,
checks the answer text and inspects the visible tick area. It uses no printer.

### Rehearsal results and limits

The Linux test passed in a network namespace with no external connection using
Poppler 26.08 and pypdf 7.4.2. Separately, desktop Firefox 162.0.2 opened
the A4 and Letter samples offline in temporary profiles. The first Tab moved
from the alias to the date. All four answers survived changing the viewer zoom
to 200% at browser widths of 1366 and 500 pixels. The date field silently
discarded extra characters after the tenth. The headless Firefox test could
not confirm a saved download. Saved-file checks above use Poppler.

Still open are accessible error messages, screen-reader output, mobile
readers, physical printing, visual clipping checks, shared-device clearing and
testing files from other publishers. This rehearsal neither opens arbitrary
PDFs for inspection nor checks for active content, signatures or encryption.
No plan data is imported, assessed, signed or submitted.
