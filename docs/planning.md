# Make a paper plan for one learner

Use one tab per fictional learner. Choose either route.

- On the running classroom’s home page, choose **Plan my week**.
- In the [private browser planner](parent-planner.md#open-a-blank-worksheet), choose **Where do you need to prepare paperwork? → Family week · all examples**. Keep the planner running. This route works without the classroom or internet.

Both routes open the same worksheet. **There is no automatic save.** The worksheet cannot read or update a learner profile. To keep a working schedule in the private planner, [plan a family week](parent-planner.md#plan-a-family-week) there instead.

1. Under **Planning format**, choose **Family week** or an optional regional example. No location is detected. Keep names, personal work, comments and results off the sheet.
2. Add a topic or week heading. Open **Reuse a topic and week across plans** for the goal, shared task, teaching days, language or year level and a neutral folder reference. These entries print across examples except the tutoring enquiry.
3. Open **Set this sheet’s schedule and labels** for review dates and roles. Under **Edit, add or omit prompts**, change the six headings, add up to four or untick any you want to leave out. Leave lines blank to write by hand. The reminder stays off the printout.
4. Check **Preview below**. Choose A4 or US Letter and select **Print or save PDF**. Confirm the same size in the print dialog, turn off headers and footers and check for extra pages. Without JavaScript the portal can print a blank family sheet. You can also copy the headings by hand.

## Keep an editable copy for later

Open **Save or reopen an editable copy** before leaving, reloading or signing out.

- **Save.** Choose **Save all drafts for this learner** and confirm. This downloads a readable, unencrypted JSON file with **every** visited format, even hidden entries, unticked answers, reminders and tutoring drafts. Store it privately. Share only the checked printout or PDF.
- **Reopen.** Choose **Open a planning copy** and select a trusted file up to 128 KiB. Check the saved format and edition against the current ones. Confirming replaces **all** drafts in this tab. Save any work you need first, or cancel. Unknown fields, invalid dates and incompatible formats are rejected before replacement.
- **Check headings.** Saved wording and entries stay intact. Under **Edit, add or omit prompts**, choose **Compare with the current example** when headings differ. You can edit a heading without replacing its answer. Differences can come from your edits or a revised example. Official links come from the current page and require internet.
- **Reset one example.** **Reset this example** clears that format’s entries, schedule and reminders. Both Philippine copies reset together. Shared fields and paper size stay.
- **Change location.** Switching formats keeps shared entries. For a fresh start, save the old file, check it opens, select the new format and choose **Start a separate blank copy in this format**. Confirming clears every draft and shared field in the tab.
- **Change learner.** Save and check the first learner’s work. Choose **Clear all drafts** and confirm. Downloads and print jobs remain. Remove any unwanted copies separately.

New files use format 2. Keep the original for older software. A format 1 file stays marked **edition unknown** even after editing and saving. An edition identifies the project’s prompts. Check local requirements separately. Preparing a draft never books an assessment or submits a report.

## Try a fictional bridge project

Two learners share a paper bridge experiment on Thursday. One will compare two pencil counts. The other will describe what changed when the paper was folded. Print each learner’s sheet separately. Keep observations and work samples in each learner’s own folder. Use blank folder references where a reviewer can later locate selected work.

**Singapore primary example.** Start with the language, learning objective, materials and teaching arrangement for one subject. Repeat for further subjects. Mark what still needs coverage. A co-op project can contribute to the week. Check the individual instructions before including any assessment. Select only an applicable checkpoint and enter a confirmed date and family preparation reminder. Moving the Thursday co-op changes the calendar only. Untick the checkpoint to omit it from this copy. Discuss individual arrangements privately without entering medical information.

**Philippine school example.** Use a school outline or your own plan. Try “Compare two designs using a fair test” as the competency. Choose weekly, then prepare a take-home checklist for a sketch, a demonstration and an observation. Adapt the labels in English or Filipino. Switch to **Portfolio index** and choose quarterly only if that is the agreed review period. The competency follows both views. They share the period and review settings, with separate prompts, entries and reminders. On paper, point to the original sketch in folder B, note the adviser’s request to label the folds and keep the revision in folder C. Add any school-confirmed assessment arrangement separately. Check with the school before assuming where or how an assessment may take place.

## Which prompts should I keep?

These are design examples for discussion with families and local educators. They do not determine eligibility, certify compliance or set submission dates. Singapore, the Philippines and Victoria were rechecked on **30 December 2026**. The other examples retain their **28 December 2026** checks. Local parent and educator review remains outstanding for every example. The editor flags the references for a fresh check after six months. That interval is a project reminder.

| Scope and official reference | Reuse from the shared week | Optional detail and question to check locally |
| --- | --- | --- |
| Singapore · [MOE](https://www.moe.gov.sg/primary/compulsory-education/exemptions) and [Exemption Order](https://sso.agc.gov.sg/SL/CEA2000-OR1) | Language, subject and teaching rhythm | Check this learner’s teaching arrangements, curriculum and dates with MOE. We checked an [excerpt of the Order](paperwork-sources.md#singapore-primary-education). The MOE application page stopped at an access check. |
| Philippines · [DepEd Order 001, s. 2022](https://www.deped.gov.ph/wp-content/uploads/2022/01/DO_s2022_001.pdf#page=11) | Competency, materials and tasks | Ask who reviews the portfolio and arranges assessments. We checked [excerpts of the planning and calendar orders](paperwork-sources.md#philippine-school-programme). Confirm the school’s forms and dates. |
| Australia, Victoria · [VRQA plans](https://www2.vrqa.vic.gov.au/develop-home-education-learning-plan) and [reviews](https://www2.vrqa.vic.gov.au/understand-home-education-reviews) | Link one project to maths and science | Choose planning or review first. Check the [current form list](victoria-resource-review.md) and ask which samples to include. |
| United States, New York · [NYSED home instruction](https://www.nysed.gov/nonpublic-schools/home-instruction-questions-and-answers) | Subjects, time and activity | Check the individual plan and quarterly reporting period with the district. Only indexed text from NYSED was available. |
| United States, Texas · [Texas Education Agency](https://tea.texas.gov/about-tea/contact-us/complaints/information-about-homeschool) | Activity and resources | What does the family wish to record? A New York period does not carry over. |
| United Kingdom, England · [GOV.UK](https://www.gov.uk/home-education) | Interests and shared experiences | What narrative explains progress? No curriculum code is requested. |
| Canada, Alberta · [Alberta home education](https://www.alberta.ca/home-education) | Goal and activity | Is the arrangement supervised or notification only? Add the educator handover prompt only when wanted. |
| New Zealand · [Ministry of Education](https://www.education.govt.nz/parents-and-caregivers/schools-year-0-13/home-education/apply-home-educate-your-child) | The same weekly rhythm and project | What starting point, programme and sample describe each individual learner? |
| South Africa · [Department of Basic Education](https://www.education.gov.za/Informationfor/Parents/HomeSchooling/tabid/406/Default.aspx) | Learning area, task and time | Confirm the phase and provincial process. Keep attendance, support and evidence references private. |

## Reproduce the browser check

With the disposable classroom running locally, run `python3 tests/planning.py` in the Playwright environment. Set `LAMP_BROWSER` to `chromium`, `firefox` or `webkit`. The test uses invented examples, switches the browser offline after loading and checks the narrow screen, print view, copy round trip, cancellation and invalid imports. Use `python3 tests/teach_week.py` for the separate private week workflow.
