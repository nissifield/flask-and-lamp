# A paper review for the starter lessons

This exercise demonstrates paper and digital review with fictional records. Use the classroom portal while the server is running, or [prepare a matching offline pair](#keep-a-matching-key) before leaving.

To try the recorded quiz in the Ubuntu app, choose [Try a fictional example](live-demo.md). A blank family classroom has no assigned starter quiz. Printing the sample sheet does not create one.

## Choose the right paper copy

| What you need | What to open |
| --- | --- |
| A fresh practice copy | On the portal choose **Print starter review → Readings, review and answer sheet**. This includes two readings, six questions and a blank answer sheet. |
| A copy without the readings | Choose **Questions and answer sheet**. For another answer page choose **Blank answer sheet only**. |
| A recorded quiz result | Choose **Open classroom** and sign in as the learner to submit the assigned quiz. Sign out. As the coach, check the class and learner under **Coach → Quizzes**. Keep reports private. |

The paper questions match the starter exercise when it is built. A coach can later edit or reorder an assignment. Compare the edition and questions before marking. Paper work never submits a Kolibri attempt. [Record it privately](parent-planner.md#return-paper-review-and-hand-over) with the date, edition, support and next step. Leave missing work unscored. Keep a later digital attempt separate.

The disposable classroom reported Kolibri 0.19.5 on 28 December 2026. See [Kolibri’s coach guide](https://kolibri.readthedocs.io/en/latest/coach/quizzes.html#print-and-export-coach-reports) for printing or exporting results as PDF or CSV where available.

## Save paper or enlarge the review

If the learner has read both stories, choose **Questions only**. Use an exercise book for the edition code, six numbered answers and working. Choose **Larger type** to enlarge the activity on screen and use 16-point body text on paper. Choose **Print or save PDF**. Select A4 or US Letter and portrait in the print dialog. Disable browser headers, footers and background graphics. Use black and white. Check the edition and the final question in preview before making copies.

| Selection | Standard pages | Larger pages |
| --- | ---: | ---: |
| Readings, review and answer sheet | 3 | 5 |
| Questions only | 1 | 2 |
| Offline alternatives as supplied | 1 | 2 |

These counts use Chromium with the supplied text on either size. The page requests 15 mm margins for the activity. Page numbers appear where the browser supports margin boxes. Fonts, printer settings and custom replacements can change the count. If an Android viewer cannot print, open a saved PDF on a computer. Check the page order and avoid shrinking the enlarged text. A Pixel 6 Pro rendered all 28 pages in the twelve sample PDFs with Android’s print renderer. Printer services, hardware margins and paper feed remain untested.

## Keep a matching key

On the adult’s computer, from the project folder, run this before the first print of each edition.

```sh
python3 classroom/assessment.py
```

1. Open the folder shown in Terminal under `~/.local/share/flask-and-lamp/assessments/`. Keep the folder private. Both files work offline.
2. Share only **learner.html** or its printed sheets. On the adult’s device, open **guide.html** separately. Enter the code from the learner sheet. Wait for **Edition matches** and check the code on every sheet. Stop on a mismatch.
3. For a reprint, open the original edition’s folder. The generator preserves existing files. Earlier copies may lack newer print options. Use the current portal only if the edition matches.

The code checks which questions belong together. Anyone who can open the guide can read its contents. Keep guides and marked work off shared devices.

## Check the three extra readings

The companion books from Kolibri remain in the classroom. Choose **Offline alternatives only** before printing. Each book has an original alternative. Use a permitted copy of the book separately if available. Adjust the activity for the learner’s needs or mark it deferred. A learner who has compared plant measurements on paper still needs the original resource to read the book itself. Custom replacements stay in the page until navigation. Save the resulting PDF before closing it.

## Check a mixed resource pack before leaving

Choose **Mixed pack · all sheets and resource list**. Read the register and the three companion choices before printing. Use the pack without a connection by opening a newly generated **learner.html** from the private edition folder. The six questions and their edition are unchanged. An older archived page may lack the register. The generator preserves existing files, so use the current portal or generate a fresh pair in a separate private workspace. Do not discard an earlier key.

1. Match each original to your assignment by title, channel, node and content. The register shows version 1 of the project channel and the paper edition. Compare the content too. Node identifiers alone cannot detect a teacher’s edits. For *Pack a lunch* the paper equivalent covers grouping. The learner cannot demonstrate operating Kolibri on paper.
2. Check for an existing permitted printable resource first. To match another resource by hand choose **Add a resource**, describe its type, record a stable ID or title and edition, and note the creator and permissions. Use neutral references only. Entries appear on paper. No file picker, upload, link lookup or automatic permission check is involved.
3. Choose **Attach a permitted print copy**, enter the matching page or file label and confirm that the edition, permission, credits and physical availability have been checked. Changing the match requires confirmation again. Bring the permitted sheet separately. This tool prints only the reference. Keep attribution, permission terms and any change notices on the attachment.
4. Choose **Use alternative** for a supplied task or **Write an alternative** for your own. A fictional cloud video could become a comparison of two observed cloud shapes. Record seeking through a video as a deferred skill. Use only material you are entitled to reproduce. Check replacements yourself, as the original guide covers only the supplied tasks.
5. Choose **Defer** for unclear or unavailable work. Review the counts, read each label, check the deferred skills and attach every listed copy before distributing the pack. An incomplete match stays deferred even through the browser’s print menu. With no additions, standard text in Chromium produced five pages on A4 and US Letter. The page count varies with entries. **Offline alternatives only** omits the register and any manually added resources. Save the mixed PDF before leaving the page.

**Companion credits.** The register uses the three installed node references from `classroom/install.py`. The imported channel version and the licence version of each installed file are unverified. [Book Dash’s general policy](https://bookdash.org/who-we-are/open-content-partners/) and its credits for [Zenande’s helping hands](https://bookdash.org/books/zenandes-helping-hands/), [Zanele sees numbers](https://bookdash.org/books/zanele-sees-numbers/) and [A Tiny Seed](https://bookdash.org/books/a-tiny-seed/) were checked on 28 December 2026. See the [creator roles](family-appliance.md#book-dash-credits) and [rights review](review.md#source-and-rights-inventory). Verify your actual edition, illustrations, language, rights and intended use separately. The companion text and pictures are absent from this pack.

## Maintaining the starter

The learner page uses the same question definitions as the starter Perseus exercise. After changing the readings or questions, run `python3 classroom/assessment.py --refresh`, inspect the changed learner sheet, then run `python3 tests/assessment.py`. Run the same test with `LAMP_BROWSER=chromium` and Playwright installed to check offline operation and edition mismatch. New packs do not update an existing Kolibri installation.

With Poppler and Ghostscript installed, run `python3 tests/print_margins.py` to scan the published PDFs at 300 dpi. It flags blank pages and marks within 14 points of a paper edge. Use `pdftotext` with the Chromium test to check that each question and all its choices appear together. Inspect one physical proof before a print run.
