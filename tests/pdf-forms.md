# Practise with a fillable PDF offline

## Fill the practice record in Flask and Lamp

Open [the offline PDF editor](../docs/pdf-practice.html) from a trusted copy of the project. Use fictional details. No account or installation is needed.

1. Choose **A4** or **US Letter**. You can also check one of the exact blank editable files made here or by the generator below. The editor compares the bytes locally. It never runs actions from your PDF.
2. Enter an alias, a date and an activity. Tick **Reviewed together** if appropriate. Choose **Preview answers**. Correct any highlighted field. The alias accepts up to 24 characters with basic Latin letters, common Western European accents and limited punctuation. Unsupported characters and impossible dates stop the download.
3. Check all four answers. Choose **Save editable copy** and use a new file name in private storage. The file is unencrypted. Open it in a local PDF reader to check the exact page layout and make further edits.
4. Check the paper size and print preview in the reader. Keep the editable PDF separately. **Clear for another learner** removes the current answers and download link from the page. Remove unwanted downloads separately.

Only the original blank practice record is supported. Changed, filled, flat, signed, encrypted and other PDFs fail the same exact match. Files over 4 KiB are rejected before reading. The editor cannot identify why a file differs, fill an official form, pull in a plan, sign or submit anything.

## Using a local reader instead

Use a trusted local PDF reader with form support, such as the built-in viewer in desktop Firefox. These practice files use invented details.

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

With Playwright and matching browsers installed, also run the offline browser checks. The last command needs the Poppler tools above and pypdf in the same Python environment.

```sh
for engine in chromium firefox webkit; do
  LAMP_BROWSER="$engine" python3 -B tests/pdf_practice.py
done
python3 -B tests/pdf_forms.py --browser --independent
```

The browser checks use a narrow window, compare downloaded blanks byte for byte with the generator, reject unsupported files and input, check focus and clear the page between learners. The combined test reopens Chromium downloads in Poppler and pypdf, saves an edited copy through Poppler and checks printed answers.

The original test generates fresh forms in a temporary folder and fills four copies
using Poppler. It checks that the original is unchanged, two fictional learners
stay separate, accented names and dates survive, and each saved choice and
checkbox reopens correctly. The independent check also reads the saved fields
with pypdf. The print check creates fixed PDFs at the original page size,
checks the answer text and inspects the visible tick area. It uses no printer.

### Rehearsal results and limits

The earlier reader-only Linux test passed in a network namespace with no external connection using
Poppler 26.08 and pypdf 7.4.2. Separately, desktop Firefox 162.0.2 opened
the A4 and Letter samples offline in temporary profiles. The first Tab moved
from the alias to the date. All four answers survived changing the viewer zoom
to 200% at browser widths of 1366 and 500 pixels. The date field silently
discarded extra characters after the tenth. That test could not confirm a saved download from Firefox’s own PDF viewer. The separate Flask and Lamp page downloaded editable copies in Chromium, Firefox and WebKit.

Still open are human checks of error messages, screen-reader output, mobile
readers, physical printing, visual clipping checks, shared-device clearing and
testing files from other publishers. The editor only checks an exact match against the known blank files.
No plan data is imported, assessed, signed or submitted.
