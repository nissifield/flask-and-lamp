# Design learning packs for paper and screen

Give families a paper option whenever it helps them learn. A parent should be able to take a permitted printout to the kitchen table, put the device away and know what to do next. For longer answers, a notebook is often more useful than extra printed pages.

This guide is for educators, volunteers and co-ops publishing their own resources. It covers **Family Preview RC2** and the development preview. Families download packs manually. A repository can be as simple as a folder with a short guide and clearly named files. Families with a printed copy need no app, account or internet.

## Choose the right format

Start with one question. **What should the learner be able to show at the end?**

| If the learner needs to… | Offer… |
| --- | --- |
| Write, sketch, calculate, annotate or compare | A printable task with space to work or clear notebook instructions. Put the prompt and the information needed to answer it together. |
| Build, observe, practise or discuss | A short activity card with materials, steps and any supervision needed. Accept a demonstration, drawing or spoken explanation when it shows the same skill. |
| Listen, watch or use a digital tool | A short paper companion for predictions, notes or reflection if it helps. Say when a device is needed and whether the media can be prepared offline. |
| Demonstrate a skill that depends on sound, timing or interaction | Keep that part digital. Explain what the learner must do on the device. A written description alone may not demonstrate the skill. |

**No printer?** Make the instructions short enough to read aloud or copy once. Tell the family what to record, which reference to use and when to return to the screen. Avoid making a connection, QR code or photograph the only way to finish a paper task.

## Write the learner copy

Use the same core task for the screen and the printed page. In the pack, use plain text. Each field takes a single line of text or a list of single-line entries.

- **Title and objective** — Use a recognisable title and one observable goal. Describe what the learner will make, explain or demonstrate.
- **Materials** — Give quantities, everyday alternatives and anything an adult must prepare. Flag hazards and supervision before the task begins.
- **Instructions** — Put short actions in order. Say where to write or draw, what to keep and how to tell when the task is complete. Label any supplied example data so it cannot be mistaken for an observation.
- **Assessment** — Ask only for evidence of the goal. Each prompt gets limited writing space. Direct longer work to a notebook. Keep answers, marking notes and personal information out of the pack.

Keep type readable and use high contrast. Pair colour with labels. Avoid ink-heavy backgrounds. If a diagram or large writing grid is essential, supply a clearly named, permitted companion sheet and a text description. The importer accepts text packs. It cannot embed a PDF, image, link or video.

## Tell families what to download

Put a short **Start here** section in the repository README. Answer these five questions for each pack. Keep this information on the listing page. Extra fields in the JSON will fail validation.

- **Who is it for?** — Title, publisher, language, starting skills, goal, approximate time and any faith-specific material.
- **What will we need?** — Supplies, adult help, device or internet needs, printable pages and a no-printer option.
- **Which file should I open?** — Identify the learner PDF or HTML, the planner JSON and any companion sheet. Explain how an authorised adult obtains the separate guide.
- **What can I do with it?** — State the price or membership terms, permitted household or group copies, reprinting, adaptation, attribution and what families may keep offline.
- **What changed?** — List the version, date, correction notes and a way for adults to report a problem without sending learner records.

Keep private answers, private drafts, credentials and family work out of the repository and its history. Arrange restricted access or payment separately. An accessible download alone does not establish permission to copy it.

## Prepare the files

Use the [RC2 publisher instructions](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/provider-format.md) to check the format, build the pack and prepare the adult guide. In a development checkout, see `docs/provider-format.md`.

A collection’s `publication.print` setting applies to a whole unit. Separate units with different printing permissions. When set to `false`, the tools disable sheet printing, sheet downloads, guide generation and scheduling for that unit. Standalone packs have no such switch.

To try the existing demonstration, open the extracted [RC2 source](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc2) or development project folder in a terminal with Python 3.10 or newer. Run these lines in order.

```sh
work=$(mktemp -d)
python3 classroom/provider.py inspect portal/sample-provider.json
python3 classroom/provider.py worksheet portal/sample-provider.json "$work/learner.html"
printf '%s\n' "$work/learner.html"
```

Copy the last line shown in the terminal into your browser’s address bar. The publisher worksheet contains every lesson in the pack or selected unit. Use the browser to print selected pages or save a permitted PDF. For a collection, specify the unit with `--unit` and its ID. Keep the learner copy and adult guide in separate locations.

For the **adult copy**, generate a blank template, fill the marking notes privately and build the guide from the same edition. Match the edition codes on the publisher worksheet and adult guide. These codes identify the content. Confirm the publisher separately.

## Test before publishing

- [ ] **Try it offline.** Give another adult just the permitted learner files and listed supplies. Disconnect the internet. Can they start, finish and explain what to keep? Try the notebook route too.
- [ ] **Check the paper.** Preview A4 and US Letter. Check a greyscale copy. Check margins, page breaks, response space and the final prompt. Print a physical copy where possible. Record which sizes and printers you actually tested.
- [ ] **Check the planner.** In a test planner, choose **Provider library → Preview pack**, review the edition and rights, confirm and **Save pack locally**. Under **Saved packs**, open one lesson in a browser. **Print learner sheet** prints that lesson. **Save learner sheet** downloads text. Check the IDs and version. These copies omit the publisher worksheet’s edition code.
- [ ] **Check privacy.** Open the final files separately. Look for answers, private comments, names, file paths, document metadata and browser headers. Keep adult pages out of the learner print job.
- [ ] **Check corrections.** Keep stable IDs, increase the version and describe what changed. Regenerate matching copies and retain previous editions privately for permitted reprints. The planner keeps one edition per pack ID.

Record actual work separately. Printing or planning a lesson does not mark it complete. The included samples demonstrate the software and are not intended for teaching or grading.
