# Make a paper plan for one learner

Open **Plan my week** at `/planning.html`. Start with **Family week**. Every regional example is optional. The browser uses the format you select. It does not look up your location or learner records.

1. Give this copy a topic or week heading. Keep names, private work, comments and results off the public page. Add them in your own folder after printing.
2. Open **Reuse a topic and week across plans**. The learning goal, shared task, teaching days, language or year level and an optional evidence reference print across planning examples. Use a neutral folder label and keep the original work separate. The tutoring enquiry stays separate.
3. Choose a review period, date format, programme or reviewer role only if useful. Edit the six prompts, add up to four custom fields or untick the ones you want to leave out. Each can have a short entry or a blank line for handwriting. A reminder under the prompts stays off the printout. Your heading, prompt changes and schedule stay with the selected example while this page is open.
4. Check **Preview below**. Choose A4 or US Letter, confirm the paper size in the browser and check for extra pages after long edits. Print or save a PDF before leaving. Without JavaScript you can print a blank family sheet. Without a printer, copy the headings by hand.
5. **Reset this example** restores its prompts and schedule. The five shared fields and paper size stay as they are. **Clear all drafts** resets everything. Use it before preparing a second learner’s sheet.

## Keep an editable copy for later

Open **Save or reopen an editable copy**. Confirm **Save all drafts for this learner** to download an unencrypted JSON file. This includes every visited format, hidden and unticked entries, local reminders and the tutor draft. Anyone with the file can read it. Use protected storage on a trusted computer. For sharing, preview and print just the intended sheet.

To resume, open the planning page and select a trusted JSON copy. Check the format shown in the confirmation. Continuing replaces every draft in this tab. Cancel to keep the current work. Save that work first if you need both. The editor rejects unknown fields, invalid dates, incompatible versions and files over 128 KiB before replacing anything. Reopening keeps the saved headings and entries even if the example wording changed. Official links and guidance always come from the current page. Under **Edit, add or omit prompts**, open **Compare with the current example** when headings differ. Compare just the headings, including your own additions. You can change a heading manually without replacing its answer. Differences may reflect family edits or an updated example. They do not establish which version is correct. After six months the source reminder asks you to recheck the example. Confirm local instructions before relying on it.

The planner shows the saved format and worksheet edition beside the current format before replacing any drafts. Older format 1 files did not record an edition. Their earlier prompts stay marked **edition unknown**, even if you edit and save again. An edition identifies project prompts only. Check current requirements separately. New downloads use format 2. Keep the original if you also use an older planner.

After a move, save your old work, select the new format and choose **Start a separate blank copy in this format**. Confirm only after checking the download. This clears every format, shared field and reminder in the tab. Simply switching formats keeps the shared topic and week.

The browser never saves automatically. Closing, leaving or reloading discards unsaved changes. Clearing the tab leaves downloaded files and printer queues intact. Remove those separately. Official links open in another tab and require internet access. Preparing a draft does not request an external page, update the private planner, book an assessment or submit a report.

## Try a fictional bridge project

Two learners share a paper bridge experiment on Thursday. One will compare two pencil counts. The other will describe what changed when the paper was folded. Print each learner’s sheet separately. Keep observations and work samples in each learner’s own folder. Use blank folder references where a reviewer can later locate selected work.

**Singapore primary example.** Start with the language, learning objective, materials and teaching arrangement for one subject. Repeat for further subjects. Mark what still needs coverage. A co-op project can contribute to the week. Check the individual instructions before including any assessment. Select only an applicable checkpoint and enter a confirmed date and family preparation reminder. Moving the Thursday co-op changes the calendar only. Untick the checkpoint to omit it from this copy. Discuss individual arrangements privately without entering medical information.

**Philippine school example.** Use a school outline or your own plan. Try “Compare two designs using a fair test” as the competency. Choose weekly, then prepare a take-home checklist for a sketch, a demonstration and an observation. Adapt the labels in English or Filipino. Switch to **Portfolio index** and choose quarterly only if that is the agreed review period. The competency follows both views. They share the period and review settings, with separate prompts, entries and reminders. On paper, point to the original sketch in folder B, note the adviser’s request to label the folds and keep the revision in folder C. Add any school-confirmed assessment arrangement separately. Check with the school before assuming where or how an assessment may take place.

## Which prompts should I keep?

These are design examples for discussion with families and local educators. They do not determine eligibility, certify compliance or set submission dates. The source check below was attempted on **28 December 2026**. Local parent and educator review remains outstanding for every example. The editor flags the references for a fresh check after six months. That interval is a project reminder.

| Scope and official reference | Reuse from the shared week | Optional detail and question to check locally |
| --- | --- | --- |
| Singapore · [MOE](https://www.moe.gov.sg/primary/compulsory-education/exemptions) and [Exemption Order](https://sso.agc.gov.sg/SL/CEA2000-OR1) | Language, subject and teaching rhythm | Which conditions apply to this learner and which dates are confirmed? Both source texts were unavailable during this check. |
| Philippines · [DepEd Order 001, s. 2022](https://www.deped.gov.ph/wp-content/uploads/2022/01/DO_s2022_001.pdf#page=11) | Competency, materials and tasks | Who reviews the portfolio and arranges assessments? The linked PDF could not be verified during this check. Ask for the current school instructions. |
| Australia, Victoria · [VRQA plans](https://www2.vrqa.vic.gov.au/develop-home-education-learning-plan) and [reviews](https://www2.vrqa.vic.gov.au/understand-home-education-reviews) | Link one project to maths and science | Which learning areas and sample should this copy include? |
| United States, New York · [NYSED home instruction](https://www.nysed.gov/nonpublic-schools/home-instruction-questions-and-answers) | Subjects, time and activity | Check the individual plan and quarterly reporting period with the district. Only indexed text from NYSED was available. |
| United States, Texas · [Texas Education Agency](https://tea.texas.gov/about-tea/contact-us/complaints/information-about-homeschool) | Activity and resources | What does the family wish to record? A New York period does not carry over. |
| United Kingdom, England · [GOV.UK](https://www.gov.uk/home-education) | Interests and shared experiences | What narrative explains progress? No curriculum code is requested. |
| Canada, Alberta · [Alberta home education](https://www.alberta.ca/home-education) | Goal and activity | Is the arrangement supervised or notification only? Add the educator handover prompt only when wanted. |
| New Zealand · [Ministry of Education](https://www.education.govt.nz/parents-and-caregivers/schools-year-0-13/home-education/apply-home-educate-your-child) | The same weekly rhythm and project | What starting point, programme and sample describe each individual learner? |
| South Africa · [Department of Basic Education](https://www.education.gov.za/Informationfor/Parents/HomeSchooling/tabid/406/Default.aspx) | Learning area, task and time | Confirm the phase and provincial process. Keep attendance, support and evidence references private. |

## Reproduce the browser check

With the disposable classroom running locally, run `python3 tests/planning.py` in the Playwright environment. Set `LAMP_BROWSER` to `chromium`, `firefox` or `webkit`. The test uses invented examples, switches the browser offline after loading and checks the narrow screen, print view, copy round trip, cancellation and invalid imports. Use `python3 tests/teach_week.py` for the separate private week workflow.
