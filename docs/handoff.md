# Flask and Lamp pilot handoff



## Victorian subject plan · 29 December 2026

The [offline Word copy](australian-home-education.md#make-a-victorian-subject-plan-in-word) covers part of [#152](https://github.com/nissifield/flask-and-lamp/issues/152). The parent supplies the original blank DOCX. The kit includes no government template. The editor checks the exact file before reading the document. If the authority revises it, review the layout, field mapping, external links and archive format before accepting another edition.

- [Browser tests](../tests/victoria_plan.py) use an invented document in a temporary copy of the page. Run them alongside the Australian kit, linked evidence and evidence review checks. Use fictional data.
- The actual [VRQA subject template](https://www2.vrqa.vic.gov.au/develop-home-education-learning-plan) was also checked locally in Chromium, Firefox and WebKit. LibreOffice 26.8 opened and rendered all three copies. Checks covered a long answer, line breaks, accented characters, omitted areas, identity fields and preservation of the other document parts.
- Microsoft Word, real phones, assistive technology and physical printing still need checks. The copy cannot be loaded back into the planner. The PDF option prints the worksheet. Regional defaults and PDF form filling remain open under [#149](https://github.com/nissifield/flask-and-lamp/issues/149).

## Family Preview RC2 · 29 December 2026

- Follow the [candidate guide](release-candidate.md) for a tagged Git checkout. The detailed setup reference previously selected main. The launcher now warns before a new installation from an extracted folder because guided recovery needs the Git revision. All 19 setup tests and the capacity checks passed locally.
- A failed replacement used to clear the picture and description in the editing form. The offline Chromium regression reproduced the loss, then passed after the fix. A valid replacement requires a fresh description. The Australian kit contains the same organiser. Only that file changed inside the kit.
- On Fedora, the first disposable recovery trial hit container DNS timeouts alongside exhausted file watchers. Releasing temporary test agents and restarting the test portal restored service. The revised rehearsal only creates its test keyrings when needed and releases them before the restored classroom starts. A fresh unattended run verified the original HTTPS issuer, a fictional 50% score, the saved planner and an offline restored classroom. The host limits stayed unchanged.
- See the [RC2 release record](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc2) for checks on the published revision. Independent recovery, privacy review, signed upgrades, physical printing and assistive technology trials remain open.


## Start without sample lessons · 29 December 2026

[Use your own materials](own-materials.md) separates a blank Kolibri installation on `main` from the private weekly planner and pack importer in Family Preview RC2. The public demonstration pages remain available.

- In RC2, Chromium, Firefox and WebKit each saved an empty week, a manually entered task and a lesson from a new fictional JSON pack at 320 pixels. The saved plan contained only the two requested tasks. The existing provider tests also checked rejection, undo and sign-out.
- A disposable HTTPS classroom reached setup with no facilities, users or imported channels. Local Podman DNS failed to resolve the classroom by name. A temporary internal address let both HTTPS ports pass the smoke test before and after restart. No browser trust store was changed. The manual wizard and a third-party channel import were not completed in this check.


## HTTPS setup and certificate recovery · 29 December 2026

Use [the guided setup](first-run.md) for a new loopback classroom and [the LAN instructions](classroom-https.md) to change the binding. Keep the original project name and back up both volumes. An older LAN installation must include the HTTPS override when the portal is recreated. Existing running services do not change until upgraded.

- An isolated Podman installation started with both HTTPS ports. After a restart the guide verified the same public root and recognised the existing accounts. Chromium opened an embedded activity, a book and a quiz, then a separate coach session verified the result. Both sessions signed out.
- A temporary Android client on a physical Pixel 6 Pro trusted only the disposable classroom root. It reached both ports over USB forwarding. Caddy renewed the server certificates with an accelerated renewal window in the test configuration. The client accepted the new certificate on both ports. With the database restored under a different root the client rejected both connections. Restoring the matching database and certificate volumes restored access. The temporary client and port mappings were removed. System trust was unchanged.
- [Guard checks](../tests/https_guard.py) cover LAN HTTP refusal, missing overrides, renewal and restoration. [Name checks](../tests/classroom_names.py) used local resolution and a temporary certificate chain. Both named sites, IP and localhost worked in separate Podman trials.

### Assisted local setup · 29 December 2026

The [assistant guide](assisted-setup.md) and [setup prompt](../README.md#optional-setup-with-an-ai-assistant) use the same local installer as the menu. A new check can recommend an installation. Only an explicit creation command can start one. The returning check requires the existing public certificate and never offers an automatic retry. The owner handles browser trust and signs in privately.

- For #111, the [setup tests](../tests/start.py) cover both modes without terminal input, existing storage, stopped services, an interrupted import, changed trust, incorrect network bindings, missing tools, ambiguous choices and the original menu.
- Two temporary rootless Podman projects with separate test homes passed both HTTPS checks. Blank reached setup with no accounts, facilities or channels. Demo created three fictional accounts, four lessons and a six-question quiz. Rechecking worked and repeat creation stopped. The local container DNS service failed, so the disposable portals used an internal host entry and the demo classroom used the host’s resolver. No host network settings or browser trust stores changed.
- Still open under #111 and #31 are independent Ubuntu installation, a parent completing the trust and login steps, and returning to saved work after a physical reboot. No other device, hosted AI account, live records or network sharing were involved in the local rehearsal.

### Local wizard and USB rehearsal · #111, #162 and #173

The [parent launcher](parent-setup.md) uses the same preflight and HTTPS verification as assisted setup. The [kit](portable-kit.md) includes the launcher, committed files and images for a blank installation. Check the ZIP independently before running it. The optional workspace stays unavailable until the full stack has measured requirements.

- [Wizard checks](../tests/wizard.py) cover origin, session, expiry, duplicate clicks, existing storage, unreadable kits and safe retry. [Browser checks](../tests/wizard_browser.py) use a simulated installer on a 320-pixel viewport across Chromium, Firefox and WebKit.
- A disposable Linux x86-64 Podman project with a private test home passed a blank installation through the local setup endpoint and the HTTPS smoke test. The wizard recognised the running classroom and paused on a stopped classroom. After a manual restart the same certificate and both origins verified again.
- A desktop browser reuses accessible controls and the existing CLI without extra GUI dependencies. Compare it to a native launcher with an independent adult. Still needed are a verified distribution, dependency setup, independent USB and reboot trials, full replacement hardware recovery, screen-reader feedback and timing. No public kit or installer support claim.

### Further HTTPS checks

Check real household Wi-Fi, family browser trust setup, Docker Compose and renewal of externally supplied certificates independently. No public certificate was ordered or DNS changed. Use the [name guide](classroom-names.md) before adopting a domain.

## Partial days, independent practice and private evidence · 29 December 2026

The [family planner](parent-planner.md#plan-a-family-week) can reserve half a teaching day and record how much help an individual learner needs. Keep fixed times, capacity and independent alternatives under adult review. In the [weekly review](parent-planner.md#choose-what-to-practise-next-week), only confirmed practice becomes a new goal. Check any Kolibri observation against the original report. Existing plans load. Update other planner copies before moving plans that use the new fields.

The [Australian organiser](australian-home-education.md#keep-the-records-useful) can save an encrypted file for one learner with optional resized pictures. Store originals separately. Plain JSON still contains private text. Test reopening a copy before leaving the page. The A4 portfolio uses a fresh selection. The public kit includes the corrected Willow Bend question. The new practice examples and separate keys are in the development hub’s individual and custom sheets.

- Chromium, Firefox and WebKit passed weekly planning, day transfer, marking, selected evidence and project print tests with fictional records. Backup checks covered the wrong passphrase, damaged files, cancelled operations, picture descriptions and exclusion from print. The two-year planner backup also passed.
- Desktop Chromium and Firefox each produced 48 PDFs across four projects, two paper sizes and six layouts. All 2,200 pages per browser passed size, order, content and margin checks. The 51 published PDFs passed clearance checks across 336 pages. Check actual paper, browser headers, duplex ordering and large print with readers.
- A disposable local classroom retained a zero score through restart. The unsigned parent package passed its asset checks. A signed upgrade, phone storage and recovery, independent privacy review and family and educator trials remain open.

### Recovery across devices

In an offline test on a Pixel 6 Pro, Android WebView opened the public organiser from the verified kit. A fictional Firefox file failed with the wrong passphrase and opened with the correct one. The test saved the encrypted bytes in temporary app storage. The picture and its description returned with a fresh print selection on the phone and in all three desktop browsers. The temporary app had no network permission and was removed. This test bypassed the system file picker and browser Downloads. Check both separately before relying on phone recovery.

The [offline browser tests](../tests/evidence_review.py) now use a synthetic JPEG description, exercise 12 pictures, reject a thirteenth, keep the text-only option and check the file size before reading. Desktop text extraction also verified section order and found no local addresses or embedded links across the 96 test PDFs. Check the actual print dialog on each device.

## Verify the selected paper size · 29 December 2026

Firefox 162.0.2 on Linux produced A4 files for both paper choices in the four project packs. The page counts matched, so a count check missed the problem. The print styles now set the default page size from the selection as well as requesting a named page. This also applies to the optional planning sheet. The [size checks](../tests/paper_size.py) verify the selection in all three engines and measure the PDF page boxes in Chromium.

To repeat on desktop Firefox, select a learner activity, choose US Letter and save a PDF. Repeat with A4, then repeat both choices on the editable planning page. Use the PDF properties or `pdfinfo` to verify the stored dimensions. Expect 612 × 792 points for Letter and approximately 595 × 842 for A4. Check mobile print dialog settings separately. A page count alone cannot confirm the paper size.

## Android browser printing · 28 December 2026

On a disposable Android 15 emulator, Firefox 133.0.3 loaded Willow Bend week three from a loopback server. The emulator had no internet connection. After disconnecting the server, we used the page’s print button and the system PDF service. Monday, Tuesday, Wednesday and Friday made a four-page A4 learner pack. Wednesday alone made a one-page Letter replacement. This result covers the tested browser version only. Chrome 124 crashed before loading the lesson scripts on the same image. The separate physical Pixel check used an offline reader.

Firefox converted bold system labels to outlines. A font comparison reproduced the loss of searchable text. Selected handouts now use a serif face for those print labels in Firefox. The [browser regression](../tests/term_four.py) checks the print style and, with Chromium and Poppler, extracted content. For the Android retest, a temporary page script selected the same activities through the existing controls. We disconnected before saving each file. Text extraction recovered the codes in order, instructions, answer-space headings and return checklist. The two Wednesday tasks matched and teaching keys were absent.

Android defaulted to Letter even when the page requested A4. Firefox inserted a URL, date and page numbers near the edge. Both exports failed the 14-point clearance check for these browser additions. Follow the [paper instructions](curriculum.md#choose-a-week-on-paper) before sharing. Physical printer margins, spoken reading order and the Chrome failure remain open under #40.

The three desktop engines passed the offline exercises for marking, assessment, keyboard navigation, day sheets, regional drafts, reports, teaching weeks, term four and evidence transfer. A fresh isolated classroom also passed the interrupted import and duplicate setup checks. A 50% quiz result survived recreation and an adult could record the score once. The second matching observation was blocked.

## Prepare, teach and review a mixed paper week · 28 December 2026

- Use the [resource register](assessment.md#check-a-mixed-resource-pack-before-leaving) for a mix of original practice, manually confirmed attachments, alternatives and deferred work. Check the installed edition and rights before attaching anything. The pack does not retrieve the books. [Starter tests](../tests/assessment.py) exercise offline printing and incomplete matches.
- Match selected activity codes to the [year map](year-map.html). Forty-eight Chromium PDF exports covered all 200 activities in learner and adult formats on A4 and Letter. Checking extracted text exposed spaces inside large-print references. Normal letter spacing restored all codes in order. [A regression test](../tests/term_four.py) checks the loose bridge and exhibition sheets with Poppler when installed.
- The [week planner](parent-planner.md#plan-a-family-week) flags repeated supplies using the same label across separate sheets. Confirm quantities and times manually. The [regional planner](planning.md) compares edited headings against current prompts without replacing saved entries. Guidance still requires local verification.
- [Sequential review](parent-planner.md#review-several-submissions) keeps one learner and teaching period in view. [Tests](../tests/marking.py) compare the 40 guides and exercise failed saves and explicit reuse of feedback. The adult chooses each response. No automated assessment. Automated accessibility scans at 320 pixels found no flagged WCAG A or AA violations in the four views for record selection, the guide, mixed resources and prompt comparison. Spoken and physical checks remain outstanding.

## Check an unattempted quiz and a submitted zero · 28 December 2026

Two separate disposable Kolibri 0.19.5 classrooms displayed **Has not started** with a dash before any attempt. After submission one showed 0% and the other 50%. The learner and coach saw the expected result across a restart. Manual entry retained the score and stopped a second identical observation. A separate full rehearsal used 100%. These are fictional examples, with no automatic marking of work by an AI service.

Run `FLASK_LAMP_ENGINE=podman python3 tests/pilot.py --score 0` with the disposable pilot prerequisites. Repeat with `--score 50` for a partial result or omit the option for full marks. Each run creates a fresh isolated classroom. The score option changes the answers chosen in that test session. It cannot be used with the existing HTTPS classroom option.

The automated accessibility scan found a scrollable region without keyboard access in the short day preview. The preview now expands to its contents. The [regression check](../tests/day_sheet.py) covers the three-activity layout. Follow-up automated checks of the day sheet, full report, family summary, evidence index and regional planning page found no flagged WCAG A or AA violations in those views. Manual spoken review remains open.

## Teaching week, take-home pages and reusable reports · 28 December 2026

Start with the [private week planner](parent-planner.md#plan-a-family-week). [Swap and short sheet checks](../tests/day_sheet.py) cover two learners, fixed work, competing adult support, optional printing and undo. Typical three-task output fits one A4 page. Check long labels in print preview. The [dated report checks](../tests/period_report.py) now cover a family summary and selected evidence index with an optional subject label. The detailed report still includes the profile name and scores. Check the chosen copy before saving.

The [planning worksheet](planning.md#keep-an-editable-copy-for-later) has a separate private unencrypted working file. It includes all drafts and notes for the learner, even hidden fields. Start a new file for a sibling. [Recovery tests](../tests/planning.py) cover invalid files, cancellation and separate formats. The [take-home check](../tests/term_four.py) exercises the optional paper bridge observations, return checklist and print separation. Ask an independent adult to try an unbriefed paper day only after approval. No real contacts, data, release keys or household changes were involved.

## One learner from plan to review · 28 December 2026

Follow the [offline family guide](australian-home-education.md) with fictional work. The Australian ZIP has seven standalone pages, eight A4 term PDFs, a co-op guide and the year map. Rebuild it with `python3 tests/australia.py --refresh`. Run [the review inventory](pilot-review.md#check-the-candidate-files) after committing. The public branch carries the materials. The development branch also carries the planner, upgrade checker and automated tests.

- [Day rehearsal](../tests/day_evidence.py) takes an actual export from an isolated planner through two attempts, a parent judgement, one approved printout and a learning map. The day file has no learner identity. The adult must check this and correct the date. The organiser accepts original compact planner files. A device tick never marks a sample complete. Working files are private and unencrypted.
- [State and territory checks](../tests/state_review.py) cover seven registration and review pairs in addition to the Victorian tools. [The book rescue](learning-sequence.html) provides a five-day sample per group and includes adult answers in the HTML. Keep the parent guide private. Only share the intended printout. The [folder checks](../tests/australia.py) cover tutor print selection, clearing and assessment rescheduling. Confirm rights, consent, supervision and the current authority process independently.
- [The isolated classroom rehearsal](../tests/pilot.py) used temporary accounts, an offline learner quiz, sign-out, a recreated classroom and a coach report. A second observation of the same result was blocked in the planner. [Two-device checks](../tests/multi_router.py) covered per-profile controls, restart, independent resume and disconnect. Printed margin checks covered 51 PDFs and 336 pages. Physical collation, spoken accessibility and an independent family trial remain outstanding.
- The [Android comparison](android-upgrade.md) checks one signed candidate against one installed copy. Disposable package checks and simulated device reads are separate from the Pixel 6 Pro rehearsal of My Lamp with a test-only app. The latter passed and the test package was removed. The unsigned parent build passed the source asset check. No release signing, household upgrade or production pairing occurred. Verify compatibility and restoration on spare equipment before a live decision.

## Australian teaching folder and dated reports · 28 December 2026

For [#74](https://github.com/nissifield/flask-and-lamp/issues/74), extract the [offline kit](../materials/pilot/australia.zip) into a new directory. Follow the [two bridge trials](australian-home-education.md#follow-one-piece-of-work-from-plan-to-review). The kit now has five pages, the year map and eight A4 term PDFs including answers. Share only the intended pages. Rebuild with `python3 tests/australia.py --refresh`. The [card tests](../tests/teaching_links.py) check the lessons and page targets. Run with Poppler installed for title checks inside every PDF. Only 14 weeks have optional v9 examples. Educator review, physical printing and full curriculum alignment remain open.

The [evidence organiser](evidence-review.html) reads v1 or v2 records and saves v2 with individual rubrics. A fresh attempt requires new judgements. The [map rehearsal](../tests/area_review.py) uses a real fictional export. After explicit confirmation the map retains only dates, areas and paper references for comparison in memory. Label matching helps prevent mix-ups but cannot authenticate a learner. Map files and working evidence files are separate unencrypted downloads. Clear the folder between children. No automatic grading or file sharing.

The [private planner report](parent-planner.md#make-a-dated-progress-report) has [synthetic browser checks](../tests/period_report.py) for dates, selected follow-up, previous years, signed-out state and print privacy. Historical goals show the saved stage. Scheduled activities are only available from the current week. Check actual Android document saving, spoken accessibility and printer output separately. The unsigned parent build was checked locally. The dedicated My Lamp test app ran on a Pixel 6 Pro and was removed. No household pairing or deployment.

## Australian family rehearsal and My Lamp 0.2.3 · 28 December 2026

Start with [one fictional family week](australian-home-education.md) for [#74](https://github.com/nissifield/flask-and-lamp/issues/74). The public [offline folder](../materials/pilot/australia.zip) contains four standalone pages and the A4 year map. Extract it first. Use `python3 tests/australia.py --refresh` after editing a source file. Confirm every extracted file matches its source and repeat the [browser checks](../tests/browsers.sh). No network service receives these worksheets.

- The [Victorian plan](victoria-plan.html) and [evidence organiser](evidence-review.html) support separate tasks. Check the [VRQA planning guidance](https://www2.vrqa.vic.gov.au/develop-home-education-learning-plan) and [review guidance](https://www2.vrqa.vic.gov.au/understand-home-education-reviews) before use. Other states and territories have prompts and official links. They still require local verification and testing. Neither the family map nor the [Foundation–Year 10 pilot](australian-progression.md) establishes complete curriculum coverage.
- Test runs covered keyboard access, narrow screens, data separation, selections, date ranges, offline use and clearing drafts in Chromium, WebKit and Firefox. Chromium PDF checks covered page boundaries and private omissions. Save protected originals separately. JSON working copies include private text, exclude photos and are unencrypted. External review, physical printing and actual participation or reporting arrangements are outstanding.
- The [one-day handover](parent-planner.md#give-one-learner-a-day-in-my-lamp) uses a local file and a parent preview. The [browser test](../tests/my_lamp_day.py) checks selection, shared work, optional tasks, re-confirmation and sibling isolation. Run [LearningDayTest](../tests/LearningDayTest.java) for malformed inputs. Parent 0.2.7-pilot and My Lamp 0.2.3 were built with test inputs. An isolated Pixel 6 Pro on Android 17 ran [the rehearsal](../tests/child_device/run.sh) with a simulated document picker and provider, exercising task checks, background clearing and close. No live pairing or real learner files were used. Verify actual file pickers, spoken TalkBack, shared-device handling and signed upgrades independently.
- The roadmap keeps human assessment and deliberate sharing. No hosted service, network extension, managed-device enrolment or independent outreach was undertaken.

## My Lamp 0.2.2 · 28 December 2026

For #15 and #16, the child now sees an independent [request timer and sharing status](my-lamp.md), including when Android Usage access is missing. The gateway supplies only the remaining seconds for an active request. An older gateway keeps the original status behaviour. A new restriction requires a recent positive timestamp. Release still uses elapsed time.

- A Pixel 6 Pro on Android 17 ran the [separate test app](../tests/child_device/run.sh) with fictional replies. Repeated status checks after a lost response sent one request. The interface showed delayed approval, active extra time and a declined request. Offline expiry cleared stale controls. Classroom retry and close returned to My Lamp. Relaunching with saved choices and no permission showed sharing paused. Stopping cleared the selection.
- [Child gateway tests](../tests/child.py) check expiry, a scheduled approval and the absence of parent controls in the reply. [Timer tests](../tests/RequestClockTest.java) check minute boundaries and missing or invalid durations. [Policy tests](../tests/UsageDayTest.java) use simulated devices for clock skew and release recovery.
- The household app was left unchanged. The new Android package was built unsigned with a disposable public certificate. Test a signed update, background delivery, spoken accessibility, actual loss of access and reboot on appropriate spare hardware before release. No production enrollment or managed-device changes took place.

## Shared lessons and private review · 28 December 2026

These are internal rehearsals with fictional work. Keep #17, #18 and #57 on hold. No recruitment, release or efficiency claim follows from these results.

- **Starter review.** [Questions-only and 16-point printing](assessment.md#save-paper-or-enlarge-the-review) passed the offline browser checks. Chromium produced twelve A4 and Letter samples with backgrounds off. All 28 pages passed the [margin check](../tests/print_margins.py) and rendered on the Pixel in print mode. The temporary test app was removed.
- **One table, three tasks.** Use the [mixed-age bridge guide](mixed-age.md) with [individual planner records](../tests/mixed_week.py). The example covers one week. A temporary offline Pixel 6 Pro test app rendered all ten pages across four A4 and Letter PDFs. A 300 dpi Ghostscript check of all 336 pages across 51 PDFs found no blanks or marks within 14 points of the paper edge after correcting two starter sheets. Physical collation and independent teaching review remain open.
- **Compare two methods.** The [offline scorecard](pilot-scorecard.html) separates active work from waiting. [Browser checks](../tests/pilot_scorecard.py) use simulated intervals. Use the [weekly protocol](weekly-pilot.md) before collecting any observations.
- **Correct one edition.** The [publisher exercise](provider-pilot.md) covers selective import, correction, undo and a parent-led tutor question. Keep each original file and its matching private guide. [Upgrade every reader](upgrade.md) before saving a collection. The earlier reader at dbe6a96 rejected the new format. Check rights and publisher identity independently.
- **Keyboard and print.** [Planner tests](../tests/planner_access.py) reached milestone 46, switched profiles, protected a draft and checked the default print view in Chromium, Firefox and WebKit. In a separate Fedora Firefox session Orca announced the three starting links and the last milestone. A temporary Pixel WebView exposed the shortcut and current milestone to Android accessibility services. Sign-out removed the task from the accessibility tree. Both temporary apps were removed. A scan of 19 starting views with axe-core 4.14.1 found no flagged WCAG A or AA violations. Test full journeys with assistive technology users, including TalkBack, before making accessibility claims.
- **Recovery.** The [isolated timer rehearsal](recovery.md#rehearse-the-timer-without-a-household-installation) exercised accelerated systemd windows, encrypted backup, failure, a skipped window and recovery twice. A private notification receiver and a simulated volume kept the exercise isolated. Visible alerts and recovery on separate hardware still need verification.

## Teaching years and recovery · 28 December 2026

**Owner holds.** Keep #17, #18 and #57 in the backlog until the owner explicitly authorises each item. The [work list](issue-review.md) distinguishes independent review and physical tests from work completed on fictional profiles.

### Before changing years

Back up the [private planner](parent-planner.md#encrypted-planner-snapshot) separately from the [classroom](recovery.md). Follow the [compatibility and rollback rehearsal](upgrade.md) before the first transition. All readers must understand teaching periods, including the dashboard, phone gateway, Android planner assets and renewal workers. A pre-transition copy of the old plan will open on the old version. A saved history will not.

### Results and limits

- For #70 and #71, the [teaching-year exercise](../tests/year_plan.py) fills two successive 46-milestone periods with a February start, keeps the sibling and working week unchanged, corrects an earlier mark and checks each export. Cancellation, lost responses, storage limits and sign-out are covered. The repeat check at 320 px passed in Chromium, WebKit and Firefox. A stale draft that would remove an earlier year was refused through the local TLS phone gateway.
- A temporary, offline Pixel 6 Pro WebView using the packaged UI and a simulated save endpoint checked a 46-goal transition, interrupted save, retry, period switching and sign-out. The temporary app was removed. This exercise does not verify production device pairing. The unsigned parent package passed the asset check.
- For #25, a temporary offline learner opened a book and submitted the six-question quiz. The manually invoked scheduled command encrypted the stopped classroom under a public key. An unrelated key failed before volume creation. With the independent recovery key, a separate offline project restored the volume. The coach saw the same 100% result. Both projects were removed. The planner snapshot recovered both periods byte for byte. Check real timer firing, desktop notices and separate hardware independently.
- For #26, [the upgrade rehearsal](../tests/upgrade.py) checked a full disk, process exits around file replacement and the previous reader at `dbe6a96`. A rollback retained fictional records, approvals and shared key markers. Physical power loss, a signed device rollback and real household credentials were outside this test.
- Two corrections from the family walkthrough were retested. A period change warns about unsaved milestone edits. Earlier records no longer offer a next-step action that would fill a hidden form. No participant timings, independent educator review or release decision were recorded.

## Mountain Mail and first-use rehearsal · 28 December 2026

The [work order and outstanding checks](issue-review.md) cover #59–#70. Candidate `14dfd46` combines the development source `ffa83c9` with the public material set `f944faf`. It is an internal rehearsal candidate. The [review worksheet](pilot-review.md) and [support table](pilot-support.md) distinguish current evidence from pending independent checks.

### Start and upgrade

- Try [a picnic for everyone](start-here.html) without an account. For a new or returning default Linux classroom follow [first run](first-run.md). The offline kit in [materials](../materials/README.md) includes a lost worksheet and separate participant and facilitator copies.
- Update the portal, Caddy routes, planner validator, JavaScript and Android planner together. Back up the classroom and the private plan separately before upgrading. A previous planner may refuse plans with supply states or more than 36 goals. Restore the matching backup if reverting.
- Use `python3 classroom/week_templates.py` after editing lessons and `--refresh` to rebuild the index. Run the [map checks](../tests/year_map.py) and the [four-term plan test](../tests/year_plan.py) before distributing a new edition. The 40-week map identifies supplementary teaching needs.

### Internal checks with fictional data

- Guided setup fixtures included blank, stopped, ambiguous and interrupted states. The return path on an isolated rootless Podman project used a temporary project name and account directory, completed an empty starter, reopened it and refused duplicate setup.
- The independent disposable stack in `tests/pilot.py` repeated import after interruption. The offline learner opened a book and submitted the starter quiz. Two simulated clients checked local classroom access during a pause. After recreation the coach confirmed the score. The private comparison required explicit confirmation and blocked the duplicate. The planner never fetches a learner’s marks.
- Two synthetic teaching-week walkthroughs used Sam and Robin. They exposed missing links, a missing work date and ambiguous shared-device instructions. Rechecking covered the fixed appointment, material substitute, Wednesday change, replacement sheet, reviewed revision, unreturned work versus zero, scoped tutor copy and carry-forward. These were browser rehearsals. No family timing data was collected.
- A complete 36-milestone profile retained earlier reviews and evidence after a failed save, retry, two-week holiday and restart. A second learner started out of order and had 40 separate milestones. The year-end test kept an unreturned sheet and a draft private, exported one scored return and added a January milestone with no copied marks. At that revision a full profile could not take another term. The [new year workflow](parent-planner.md#start-the-next-year) now addresses this limit. Full-year teaching and real calendar changes still need observation.
- A disposable reader without network permission rendered all 100 pages of the 12 new PDFs on a Pixel 6 Pro and was removed. A4 and Letter exports and the browser print selection are digital checks. A physical printer and live screen reader remain untested.

## The Clockwork Fair and family review · 28 December 2026

Families can now plan [three ten-week projects](curriculum.md), prepare supplies and choose a fallback in the [weekly planner](weekly-pilot.md). A single offline index supplies each week’s activities and review objectives. The private learner view can hold all 30 milestones plus six individual goals. Work totals separate missing submissions, attempts without a mark and scores of zero. Check Kolibri reports by hand. Print only the selected portfolio or feedback slips.

Deploy the Caddy route and portal together. Refresh the index with `python3 classroom/week_templates.py --refresh` after editing weekly objectives, activity titles or supplies. Back up the private plan and update the validator, planner and Android assets together. Older validators can reject supply choices or more than 24 milestones. Keep the credentials and the plan outside the classroom volume.

- The disposable classroom smoke test, simulated router and phone recovery, synthetic filter, archive, setup and preflight checks passed. The planner test saved three sets of weekly dates alongside existing work and reopened the profile. Equipment changes support undo. See the [issue review](issue-review.md) for outstanding trials.
- A4 and US Letter workbooks each produced 21 pages. Each separate adult guide had 11 pages and ten worked examples. The 50 individual learner tasks matched their guides. A disposable reader without network permission rendered all 64 pages on a USB Pixel 6 Pro, decoded eight frames of the narrated walkthrough and detected the audio track. The reader was removed. Physical printing and independent classroom review are still outstanding.
- Both Android clients built with temporary routes and certificates. The generic parent package matched its assets and the private package failed the public package check as intended. No production pairing or change to a family router was needed.

## Harbour Lights and private review · 28 December 2026

See the [open issue review](issue-review.md) for outstanding work, including the hold on #57. This development copy adds [Harbour Lights](curriculum.md), a second ten-week term for ages 7–10. Both printable terms feed the private planner. Run `python3 classroom/week_templates.py --refresh` after changing a lesson title, week or materials, and rebuild the parent app. Deploy the updated Caddy route and portal together.

The planner can resume unfinished work and preview moving one learner’s flexible activities. Adult-entered references to AI use are private text only, with no external lookup or automatic assessment. Test a selected educator handover before sharing. Upgrade the validator, planner and gateway together. Back up the private planner independently before using declarations with existing records. Earlier builds may reject records with these fields.

### Checks on this copy

- All 39 runs of 13 browser suites in Chromium, Firefox and WebKit passed. The rehearsal included phone-width keyboard navigation, local-only invitations, separate regional drafts, isolated feedback, privacy on export and manual review. The Singapore and Philippine sources need direct confirmation. See [source notes](planning.md).
- Both Android clients compiled and passed alignment checks with temporary certificates. Parent assets matched, and the generic package test rejected a household build. The Pixel 6 Pro rendered all 36 pages of six new PDFs with a disposable Android PDF reader without network permission. No production pairing or printing was attempted. The reader was removed.
- The disposable x86-64 classroom stopped after import before generating logins, retried from the unconfigured state and refused a duplicate setup. The offline learner opened a book and submitted the quiz. A coach saw the saved result after recreation. Storage targets and ARM64 preflight behaviour used simulated data.
- Synthetic OpenWrt checks, two-learner filter and pause recovery, simulated gateway lifecycle, setup interruption, archive history and offline verification passed. Archive checks use disposable keys, including a wrong key and a mismatched checksum. No scheduled backup was enabled on either machine.

## Teaching week and provider pilot · 28 December 2026

The development branch includes the [four-day teaching week and pilot scorecard](weekly-pilot.md), [private work review and selected handover](parent-planner.md#return-paper-review-and-hand-over), [starter paper assessment](assessment.md), [educator publishing tools](provider-format.md) and [provider demonstration](provider-pilot.md). Start from the portal for blank sheets. Use the separate private planner for family records. Portal practice notes are publicly readable. Keep private marking guides and completed work off the portal.

The [co-op guide](../portal/coop.html) is served at `/coop.html`. For #55 use the [parent worksheet](family-conversation.html) and [invitation and forms guide](family-forms.md) privately. The final page records agreed actions only. The example forms require manual setup and a recipient check. No hosted forms, invitations, shared accounts or automatic contact were created.

### Verification

- All ten suites in `tests/browsers.sh` passed on Chromium, Firefox and WebKit. A fictional two-learner week covered four teaching days, a leap day, fixed events, movement, undo, filtered handouts and sign-out. During work review and export the browser test observed only requests to the local planner or local file data. Provider checks exercised invalid input, edition updates, undo and isolated print output.
- The classroom smoke test passed on a disposable rootless Podman stack. All 11 blank planning sheets fit a single A4 or US Letter page in Chromium. A low-ink A4 export of Willow Bend week three produced two learner pages, a separate teaching page and a separate feedback page. The co-op PDF has four pages and the parent conversation has three. Use single-sided printing to separate private notes from shared decisions.
- Unsigned parent and child Android builds with test certificates, dual-route builds, alignment and the Java checks passed. A separate offline WebView package without network permission on the Pixel 6 Pro exercised the Philippine planning example, provider worksheet, six questions and ten-week unit. It checked narrow layouts and was removed afterwards. This did not exercise the production pairing, biometric prompt or a physical printer.
- Backup and restore, gateway lifecycle, classroom network rehearsal with lessons, simulated OpenWrt checks and the local Python suites passed using fictional inputs. See the earlier checks below for remaining hardware and review limits.

### Before upgrading or inviting participants

Back up planner data separately. Older readers may reject weeks, work records and provider packs. Ship the planner, workers, Android assets and gateway together, including `classroom/provider.py` for library validation. Update the Caddy routes with the portal. Keep a matching prior version and backup for rollback.

The regional sheets need local review. The provider field is self-declared. No publisher verification, payment or booking system is included. No time savings have been measured with independent families. Obtain permission before recruiting participants. Review privacy, safeguarding, print rights, accessibility, hardware and the remaining curriculum gaps before wider release.

Work review remains manual. #56 records an optional future reference feature. No AI integration, automated grading or detection is authorised. #57 is strictly on hold until the owner explicitly requests it. Exclude it from autonomous issue work.

## Willow Bend and parent alerts · 28 December 2026

This candidate adds [ten weeks for ages 7–10](curriculum.md#term-one-for-ages-710). The public term includes teaching notes. Printed learner sheets exclude the key. The private planner previews ten review dates before saving. Test each profile independently. Keep the prior classroom and planner recovery steps in place. Deploy the updated Caddyfile with the portal and rebuild parent assets for Android.

### Checks completed

- Six browser suites passed in Chromium, Firefox and WebKit. New checks cover all 50 activities, the three print modes, keyboard navigation, narrow screens and private weekly review dates spanning a leap day. In Chromium the A4 family, learner and parent PDFs had 31, 21 and 11 pages. Extracted lesson and answer text matched across editions.
- A separate disposable Android test package on a Pixel 6 Pro used the parent connection and listener with its own key storage. An isolated HTTPS gateway accepted a single-use invitation, refused reuse, opened a saved pairing and signed out. A synthetic pending request produced a generic private notification. An interrupted connection removed it. The prior build failed to restore it. The updated listener restored the pending notification, cleared it after resolution and stopped after revocation. A JVM test separately covers dismissed alerts.
- The Android test used a test activity, generated invitation, USB loopback and temporary notification permission. It did not exercise the production scan or authentication screens. Existing app pairings stayed separate. The simulated gateway lifecycle covered connection loss and recovery. The Pixel had no ready SIM for a genuine mobile-data rehearsal.
- A fresh classroom with fictional accounts passed the simulated LAN and tailnet HTTPS rehearsal. Both certificates, an embedded activity, a book, quiz submission, coach report and sign-out were checked.

### Still needed

Use the [attended checks](android.md#attended-pixel-6-pro-check) for the actual parent unlock and QR flow. Verify an independent off-home network and a managed spare device before making enforcement claims. Seek educator and independent family review before treating the project as a complete curriculum. The new term does not automatically record scores in Kolibri.

## Family roadmap candidate · 28 December 2026

The candidate starts from public commit `d34c8e5`. The earlier Android working copy differs in the README and separate media. The older desktop checkout lacks dozens of newer files. Keep both intact. The candidate omits unpublished film sources, household routes, keys, device records and data. Review [upgrade, privacy, rights and independent pilot requirements](review.md) before release.

| Open issues | Rehearsed with fictional data | Further checks |
| --- | --- | --- |
| #13–14 | Scoped custom, Social and NSFW lists, combined resolver, separate device approval, exceptions, unaffected clients, restart, extra time and removal on disposable OpenWrt. Separate Unbound listeners tested with synthetic feeds. | Review restricted keys and listener access on supported hardware. An older key can require re-pairing to use new modes. |
| #15–18 | Separate Pixel 6 Pro test packages on Android 17. The learner saw pause, a single request and approval through a test gateway, signed into a restored HTTPS classroom and returned to a blank login after closing it. The parent rejected an invalid invite and returned from the Family Link guide. Java recovery fixtures cover lost replies and failed release queries. Simulated gateway and classroom network recovery passed. | No real parent credential or biometric unlock, managed enrollment or independent mobile-data route. IPv6 DNS and a separate resolver both answered a synthetic site the router blocked on IPv4. The planner checklist explains coverage. Encrypted DNS and real dual-stack enforcement remain open. |
| #19–22 and #33 | [Five-day unit and learning progression](curriculum.md), private milestone revision, per-profile export, restart, sign-out and a coach review of a saved quiz. | Full year-by-year lessons, independent educator review, broader assessments and classroom report integration remain open. |
| #23–27 | [First-run walkthrough](first-run.md), x86-64 rootless Podman install, second install refused, [encrypted recovery](recovery.md), wrong key, altered archive and existing volume rejection. The coach saw the same score on a restored copy through baseline, candidate and rollback. | This tested the portal with unchanged classroom image versions. Rehearse interrupted migrations, signing continuity and device rollback separately. Verify Raspberry Pi hardware and scheduled recovery in a real maintenance window. |
| #28–32 | [Review worksheet](review.md), packaged Android notice comparison, planner keyboard and narrow view checks, enlarged text, browser sign-out and isolated learner checks. | Independent security and rights review, owner licensing decision, screen readers, family consent and a pilot remain outstanding. No distribution decision made. |

For repeatable checks use `tests/browsers.sh` in the pinned image, `python3 tests/backup.py` with rootless Podman and GnuPG, and the network rehearsals below. Keep the gateway, browser assets and worker versions together. Run the classroom and the parent planner as separate services. The backup tool covers the classroom volume only.

## Parent 0.2.6 and My Lamp 0.2.1 · 28 December 2026

[Dual access](android.md#enable-both-connections) preserves existing phone credentials. Home Wi-Fi works without Tailscale. The parent planner and alerts, enrolled child and [HTTPS classroom](classroom-https.md) can use Tailscale away from home. Build and distribute the household APKs privately. Keep enrollment of a new child on home Wi-Fi. Unlock the planner again or reopen the lesson if the network changes mid-session.

The isolated gateway lifecycle rehearsal verified both certificates, connection loss, restoration, peer-bound sessions, revocation and invitation scoping. Child tests covered denied enrollment from the tailnet, device isolation, extra time, stale credentials and duplicate credentials. Both Android route tests check fallback and prevent duplicate submissions. A physical child phone reached the home gateway and classroom sign-in over Wi-Fi. Separate TLS checks verified both classroom origins and gateway admission over the LAN and tailnet. A physical off-home phone session and parent unlock remain to be checked.

## Parent 0.2.5 and My Lamp 0.2.0 · 27 December 2026

The parent app includes an optional [Google Family Link guide](android.md#use-google-family-link-alongside-the-planner). A simulated Android host covers installed and missing apps, offline and unsupported cases, and cancellation. On Android 15, the guide preserved an unfinished fictional invitation after cancellation and browser handoff. No live Google account, managed phone or biometric enrollment was used.

Run `FLASK_LAMP_ENGINE=podman python3 tests/hagezi_router.py` with the router test prerequisites below. The disposable OpenWrt test compares both devices’ approved policies during manual, scheduled, overlapping and budget pauses, early resume, expiry, midnight rollover and approved extra time. It probes DNS and internet traffic separately and verifies classroom access. A synthetic upstream represents the HaGeZi list. Only the planner clock advances artificially. The regression passed with no change to the router implementation.

The [captioned demo and transcript](demo/README.md) use invented profiles. CI uses the pinned Playwright Python image for Chromium, Firefox and WebKit so that browser system dependencies are available before the tests start. All 18 browser and suite combinations passed locally.

## My Lamp 0.2.0 and parent 0.2.4 · 27 December 2026

Update the gateway and worker source before the two apps. Preserve the original signing keys, pairing records and certificates. This version adds [unlock options and request notifications](android.md#unlock-options), [device activity and schedules](parent-planner.md#daily-budgets-bedtime-and-school-hours) and [optional child sharing](my-lamp.md#share-screen-time). Neither the child interface nor the child gateway responses disclose website settings. No managed-device enrollment is performed.

The isolated OpenWrt rehearsal in `tests/multi_router.py` paired a simulated child, paused internet for 30 minutes, requested time and approved from the parent browser with another device selected. Traffic recovered only for the intended child. DNS filtering, adult access and the local classroom remained available. Both deadlines were checked using timestamps. The lab used a synthetic peer address and timer.

On a disposable Android 15 emulator, the parent app paired using a phone credential, paused and resumed the simulated device, refreshed leases, signed out and reconnected. A separate app PIN was confirmed twice. A wrong PIN was rejected and the correct PIN opened the planner.

The temporary TLS gateway, Chromium at 320 px, Java PIN and usage fixtures, mock suspension recovery, 20 family schedule and permission cases, and a disposable classroom smoke test passed locally. Real biometric enrollment, app suspension under owner authority, background timing under power saving and physical handset delivery require device verification. Keep server and client clocks aligned. The first report after permission withdrawal removes usage totals. Check enforcement status separately from a saved rule.

## My Lamp 0.1.0 and parent 0.2.3 · 27 December 2026

The first child pilot used a separate package and LAN credential. It exercised classroom sign-in, a manual pause, a 30-minute request, an approved extension and access recovery. The parent browser ran with synthetic records. The current gateway limits child replies further and supports optional request notifications.

Run `python3 tests/child.py`, `python3 tests/phone.py` and the Playwright suite `python3 tests/requests_browser.py` for permission boundaries, stale decisions, failure recovery and the parent UI.

## 0.2.2 pilot · 27 December 2026

[HaGeZi NSFW](parent-planner.md#block-adult-sites-with-hagezi-nsfw) is an optional per-profile website filter. The original host signed version code 4 and the USB test phone accepted the in-place update. The deployed resolver passed private access, forwarding, domain and subdomain tests with 315,077 validated entries. The refresh service reloaded the list successfully. The household plan, pairing and router settings were preserved. The recipient phone installation and live enforcement on a household device remain unverified.

Run `python3 tests/hagezi.py` for synthetic parser and recovery checks. With the same rootless Podman and Playwright setup as the router rehearsal, run `FLASK_LAMP_ENGINE=podman python3 tests/hagezi_router.py` for the isolated OpenWrt test. The fixture checks a managed list alone, custom exceptions, manual blocks, draft isolation and removal. It uses a synthetic upstream. The full Unbound feed runs separately on the server.

## 0.2.1 pilot · 27 December 2026

**Home pilot deployed.** The original host signed the APK for an in-place update. The Pixel 6 Pro accepted the update from 0.2.0. Both versions have the same signing certificate. The installed 0.2.1 package matched the signed artifact byte for byte. The workstation's test signer is different. For future updates, use [the original signing host](android.md#build-and-test).

**Classroom.** The [HTTPS override](classroom-https.md) protects both classroom origins. Private CA material stays on the server. The public certificate is needed on each client. Chromium on a disposable stack verified sign-in, Secure cookies, the embedded activity, a PDF, a full quiz, the coach report and sign-out. Recreated stacks retained their respective CAs. The live checks used public pages and synthetic unauthenticated requests without submitting learner work.

**Restart and recovery.** The pre-update backup passed archive checks, eight database checks and ten file checks. The TLS volume was backed up separately. After the Ubuntu VM rebooted, the rootless Docker classroom and portal recovered automatically. The scheduler, loopback sockets and both phone listeners returned. The saved household pairing, planner, certificates and lease access matched the pre-update checksums. Both listeners rejected invalid credentials. The mobile data repeat remains deferred.

**Spare Pixel on OpenWrt.** A separate test plan and temporary combined device key exercised the real router after reboot. Direct IPv4 DNS queries to the router blocked one example domain on the phone and resolved the other. The one-minute scheduled pause blocked new IPv4 connections to the allowed site's HTTPS port. Internet access returned automatically while filtering stayed active. The phone could still open the TLS classroom, and the independent laptop retained both DNS answers, internet access and classroom access. Removing both controls restored both answers. The router key file matched its original checksum, the test tables and DNS directory were gone, and the household plan stayed unchanged. The test used the server pairing API and a short polling interval in an isolated worker. It did not exercise encrypted DNS or a cellular connection.

| Family task | Result on Fedora x86-64 |
| --- | --- |
| Sign out on a shared device | A delayed save previously put the cleared plan back in memory. The client now ignores late results. A test holds a save until after sign-out and checks that the plan, leases and pairing list stay cleared. |
| Navigate by keyboard | Device assignment, list editing, device management and sign-out retain a useful focus target. The parent guide names its privacy and sign-out sections. Automated axe scans reported no violations across eight tested views at 320 px in Chromium. |
| Recover the phone listener | A recreated Linux interface left the original socket listening on an obsolete interface index. The gateway now checks that binding and retries independently of the LAN. The [namespace rehearsal](android.md#check-gateway-recovery-locally) passed delayed startup, interface replacement with an active session and process restart with a saved pairing. |
| Use the updated app | Android 15 emulator paired over a loopback gateway, paused a test tablet, preserved adult and classroom traffic, resumed, refreshed leases, signed out and returned with the saved pairing. Local signed, unsigned and separate test variants passed alignment and asset checks. Both signed builds passed signature verification. |
| Control two devices | Dropbear, nftables and dnsmasq in rootless Podman verified independent website lists, key reuse in both orders, simultaneous pauses, missing and returning leases, independent resume, focus after Manage, and cleanup. The full ten-minute trial expired without manual intervention. Both 90-second timeouts and renewal by a transient user timer after sign-out passed. |
| Teach offline and recover progress | A clean classroom imported seven resources and four lessons. The learner opened a book and scored 100% on six questions with the classroom offline. The coach saw the result after recreation and in a separate volume restore. Eight nonempty SQLite databases and ten stored files passed integrity checks. Static lessons stayed available during a backend interruption. |

The weekly, filters, pairings, gateway, Pixel and simulated NextDNS suites passed 54 distinct tests. The Family hub, private planner, launcher and simulated DNS browser checks passed in Chromium, Firefox and WebKit. WebKit used temporary Ubuntu libraries on Fedora, with Playwright's distribution check skipped. The Android emulator used software OpenGL after startup crashes with SwiftShader. Neither adjustment changed the app.

The workflow now checks Java address parsing, the unsigned APK and all three browser engines. Hosted CI, ARM64, a physical host power cycle, screen reader use and simultaneous enforcement on multiple physical devices remain unverified. The current router controls cover IPv4 only. Use the HTTPS override for encrypted LAN access.

## Tailscale Android pilot · 27 December 2026

The [Android 0.2 pilot](android.md#pair-over-tailscale) can pair directly over Tailscale. For a remote pairing, leave the phone's VPN on at home too. Installing the optional listener preserves the LAN certificate and shares the single phone slot. Only the private planner gains a listener. The classroom stays on the LAN.

The weekly, filter, pairing and gateway suites passed 36 tests. The Java address checks passed. The updated APK passed alignment and signature checks with the same signer as 0.1. On a disposable planner reached over the actual tailnet, a non-Android TLS client verified the invitation fingerprint, paired, rejected invitation reuse, opened the planner, signed out, reconnected and confirmed revocation. Both live listeners verified their certificates and refused invalid credentials. No live device was enrolled for that test.

A physical phone paired over Tailscale, opened the planner and refreshed devices. The model was unverified in that session. The [Pixel rehearsal](#android-01) below used a separate LAN gateway. The mobile data repeat was deferred. The later local gateway test covers interface replacement and process restart. A physical host reboot remains unverified.

<a id="android-01"></a>
### ANDROID-01 · Automate the parent planner on a Pixel 6 Pro

**Passed on the isolated LAN pilot · 27 December 2026**

The [attended runner and recovery guide](android.md#attended-pixel-6-pro-check) use Fedora, USB ADB and UI Automator. The Pixel 6 Pro reported Android 17. The installed 0.2.0 pilot matched the signed download, whose signer matched 0.1. The phone started without the app. The owner scanned the private test QR code and authenticated on the phone. The secure WebView exposed the planner controls.

| Check | First run | Second run |
| --- | --- | --- |
| Open and refresh | Passed with a new test pairing | Passed with the saved pairing |
| Sign out and confirm the locked screen | Passed | Passed |
| Relaunch, authenticate without another scan and refresh | Passed | Passed |
| Drop the test gateway connection and show an interruption | Passed | Passed |
| Retry with a fresh snapshot and sign out | Passed | Passed |

Four sessions produced six fresh snapshots and two expected connection errors. The last screen offered **Unlock planner**. USB stayed available throughout. The test listener closed and no invitation remained. The lab keeps its own certificate and pairing for repeat tests. The live phone slot and router settings were untouched.

The weekly, filter, pairing and phone suites passed 36 checks. Seven offline Pixel safeguards and the Java address checks passed. A fresh loopback Podman Compose project passed `sh tests/smoke.sh` and was removed with its volume. The lab uses fictional leases. The household mode, physical router enforcement from the Pixel and unattended authentication were outside this rehearsal.

### ANDROID-02 · Check the Pixel over mobile data

**Deferred at the owner’s request · 27 December 2026**

The [separate Tailscale test](android.md#separate-tailscale-test-on-the-pixel) preserves the LAN pilot pairing. Both installed APKs matched their respective files on Fedora. The separate build passed signature and alignment verification. The DEX, HTML, JavaScript and CSS checked against the signed pilot were identical. The normal signed and unsigned builds still produced the original package. Nine offline runner tests passed.

The test listener bound to the real `tailscale0` device and refused a LAN peer in a local admission check. A separate loopback TLS rehearsal simulated the remote interface and exercised single-use pairing, refresh, interruption, retry, sign-out and reuse of the saved pairing after a gateway restart. The fixture refused writes and router actions. No real remote phone exchange took place in these checks.

The owner reported previous successful remote use and deferred repeating this test. The existing Pixel test packages are still on 0.2.0. Keep each matching APK for future attended runs. Distinguish hotspot access from the Pixel's own cellular service.

## Multi-device and Android pilot · 25 December 2026

The [planner](parent-planner.md#manage-several-devices) now supports several devices. Existing single-purpose keys retain their permissions. New devices may opt into one key for both types of control. Each control requires its own confirmation. The first record retains the original filename. Additional records have a generated suffix. Combined controls use separate hard links to one private key. Before switching machines, disconnect both controls for each device and revoke the phone separately.

- Run `python3 tests/pairings.py` to exercise selection, stale tags, legacy state and shared keys. Run `python tests/multi_router.py` with the pilot dependencies for two learners and an unassigned adult. Dropbear and nftables verified distinct filters, simultaneous pauses, independent resume, loss and return of one lease, control reuse in both orders and full removal. The test uses a disposable OpenWrt lab with simulated netifd. Physical multi-device testing is outstanding.
- [Android setup and testing](android.md) covers the signed pilot build, service installation and revocation. `python3 tests/phone.py` uses temporary TLS credentials and a real dashboard process. It checks origin and host handling, certificate verification, invitation expiry and reuse, sign-out, revocation and contention with the laptop. The Android 15 emulator paired by pasting the invitation. The app paused an isolated tablet, preserved LAN and adult internet access, resumed, refreshed leases and reconnected with its stored pairing. In a separate run the signed APK scanned an invitation from the emulator camera, opened the planner and refused a new session after server-side revocation. The later [Pixel rehearsal](#android-01) confirmed physical QR pairing.
- The server timer was upgraded while no live schedules or website filters were configured. The Android gateway is opt-in. The pilot used a loopback gateway and fictional data. Keep private certificates, phone tokens, invites and signing files out of source control.

## Reproduce the family pilot

On 23 December 2026 the clean Docker pilot passed. The offline learner scored 100% and the coach saw the saved result after container recreation. The paused test client reached both the local lesson and Kolibri while the adult client retained external access. Separate runs passed both 90-second expiry checks, UDP and TCP website filtering, and concurrent renewal by a temporary systemd timer after sign-out. The existing classroom passed read-only smoke checks. This rehearsal left the household router unchanged. The later physical trial is recorded below.

Use a local Linux x86-64 engine, OpenSSH client tools, curl, Python 3.10+ and Chromium. The test imports books from the network, creates a separate project, publishes the classroom only on 127.0.0.9 ports 8080 and 8081, and removes its own volume on exit. The router containers use NET_ADMIN and NET_RAW in their own namespaces. The SSH test endpoint binds to an ephemeral loopback port. Keep production data and router keys outside this test.

For rootless Podman, install the Compose provider in the test environment so the YAML reader and command are both available. With Docker Compose, set `FLASK_LAMP_ENGINE=docker` instead. The tests default to Docker for existing test hosts.

```sh
python3 -m venv /tmp/lamp-browser
. /tmp/lamp-browser/bin/activate
python -m pip install playwright==1.66.1 podman-compose==1.6.0
python -m playwright install --only-shell chromium
export FLASK_LAMP_ENGINE=podman
python tests/pilot.py
python tests/multi_router.py
```

To repeat the cross-browser checks, start the [local classroom](first-run.md#choose-a-classroom-path) first. Use the same virtual environment, with the Playwright system libraries available.

```sh
python -m playwright install --only-shell chromium firefox webkit
for browser in chromium firefox webkit; do
  for suite in family parent launcher dns; do
    LAMP_BROWSER="$browser" python "tests/$suite.py" || exit 1
  done
done
```

The pilot checks a fresh install and removes the classroom backend’s default route. Only Caddy retains a second network to publish its loopback ports. The browser blocks nonlocal requests. A fictional learner opens a Book Dash PDF on a narrow screen, answers six questions, checks the score and signs out using keyboard navigation. The test connects this disposable portal to the router lab so the paused client can request both a lesson and Kolibri over the LAN. The browser uses the loopback proxy. The tablet and adult clients generate separate packet traffic. The final coach session checks the persisted learner result after container recreation.

- Run `python3 tests/filters.py` for policy precedence, restricted key size, review, renewal isolation and recovery. The default [local website filter](parent-planner.md#filter-websites-locally) works with ordinary OpenWrt DNS. The router test checks plain UDP and TCP queries, exceptions, surrounding domains, edits, listener failure, lease conflicts, disable and disconnect. Existing client-specific upstream policies need separate verification on physical hardware.
- Run `LAMP_FULL_TIMERS=1 python tests/trial.py` for the full ten-minute trial plus both 90-second expiry checks. Run `LAMP_CHECK_OFFLINE=1 python tests/trial.py` to wait through both actual 90-second timeouts. Run `LAMP_SYSTEMD_TEST=1 python tests/trial.py` on a disposable Linux test host with a user systemd manager to test concurrent renewals after sign-out. This variant uses a transient timer, private test home and disposable router. The standard run checks disconnect and key cleanup instead.
- `python tests/launcher.py` checks a temporary Linux application shortcut, an actual dashboard process and Chromium. SSH and xdg-open are simulated.
- During a quick exit from the PDF viewer, one run logged a null sendWithPromise error. The pilot waits for a second page before navigating away. At phone width the swipe area intercepted a center click on the navigation menu. The pilot uses Enter to open it. Touch behavior still needs a physical check.

## Follow-up testing · 25 December 2026

A clean Docker pilot repeated the offline learner quiz, restart and coach report. The two-client lab passed manual pause, early resume, expiry, weekly scheduling, a changed lease, DNS filtering and removal. A separate Dropbear check exercised a short-lived key restricted to two example sites with a normal port 53 redirect already present. Both clients retained unrelated traffic and classroom access. Only the assigned client lost access to the two test domains. Cleanup restored the original table inventory. The launcher, private planner, simulated NextDNS, weekly and local filter suites also passed.

On the household network the assigned phone matched the current OpenWrt lease and Wi-Fi neighbour. A temporary browser check received responses from the local lesson and an external control site. The unassigned server independently verified local classroom access, UDP and TCP DNS and IPv4 HTTPS to the example sites. A browser response alone cannot distinguish a block page from ordinary content.

The physical router accepted the temporary two-domain key, validated the rule, confirmed activation and then confirmed removal. The unassigned server retained UDP and TCP DNS and IPv4 HTTPS for both example domains and the control site during activation. The local lesson was reachable. In a second run on the assigned phone, both example.org and example.com became unreachable while example.net and the local lesson continued responding. The router confirmed removal. Four seconds after the filtered reading, the phone could reach all four destinations again. The unassigned server retained DNS and HTTP 200 responses throughout this run. The temporary test listener was stopped and the server-side test key deleted. The owner can remove the matching temporary public entry in LuCI. The trial used a fixed two-domain key and left no ongoing filter pairing.

## Fedora laptop pilot · 23 December 2026

- On a physical Fedora 45 KDE laptop, desktop validation and menu discovery passed. KDE launched the installed shortcut twice using an existing SSH host alias, the real SSH server and xdg-open. An isolated Brave profile opened the workspace. The private link disappeared from the address bar. The layout fit 320, 375 and 1280 CSS pixels. Keyboard sign-out closed the loopback tunnel and removed the temporary handoff file. The everyday browser profile was left alone.
- Across household Wi-Fi, the read-only smoke test passed on both classroom ports. Brave opened the family hub, guide, preview, five keyboard-operated lesson sections and the Kolibri sign-in screen. No learner submission was made.
- A read-only OpenWrt lease check matched the laptop’s current Wi-Fi address and IPv4 address. The router was the laptop’s gateway and DNS server. UDP and TCP lookups of `example.org` succeeded, as did a fresh external IPv4 HTTPS request. The server timer was enabled and active with linger enabled. No schedule or filter was paired.
- The owner confirmed Deco Access Point mode and opened both an external site and the local homepage on a spare phone before the trial. The planner assignment, OpenWrt lease and Wi-Fi neighbour matched. The owner reported blocked traffic. The ten-minute rule reached zero with 499 rejected packets and the planner cleared its temporary key. The adult laptop kept external IPv4, DNS and classroom access. The phone remained reachable over Wi-Fi.
- Still to confirm on the phone are local lesson access during a pause and fresh external access after expiry. Remove the matching temporary public entry in LuCI. The separate website filtering trial passed on 25 December. The household has no ongoing pairing from this trial.

## Reusable manual pauses

Use [Pause and resume on demand](parent-planner.md#pause-and-resume-on-demand) to pair without activating draft hours. Manual pauses use the existing timer and restricted weekly key. The worker reads the saved deadline across restarts. Existing weekly records without a manual deadline remain valid. Sign out and reopen an older planner session to load the new controls.

The disposable router rehearsal covers cancelled confirmation, keyboard pause and resume at narrow widths, renewal by a fresh worker, and release after advancing the test deadline. The weekly unit tests also check exact expiry, overlapping hours, stale device and pairing data, timer outages, and preservation of extra time when the router rejects a pause. The physical ten-minute trial used its own temporary key. The reusable controls still need a separate hardware trial.

## Private family planner

The [planner](parent-planner.md) runs on demand outside the public site. It uses a single owner session over loopback or SSH. It supports manual addresses, snapshots and on-demand DHCP refresh using an optional restricted key. A separate temporary test key is scoped to one MAC and IPv4 address. The browser receives only its restricted public line. No private key is sent to the browser.

- Run `python tests/parent.py` with the same Playwright environment as the hub tests. It uses an isolated home directory. Checks include origin and host handling, link reuse, sign-out, five viewport widths, overnight rules, shared lists, file import, disabled downloads, unique assignments, snapshot deletion, persistence and restart.
- A disposable OpenWrt 25.12.7 filesystem parsed three disabled entries with UCI. Enabling them in that disposable copy rendered the expected weekday, following morning and weekend ranges in firewall4. That export test had no netlink access. The separate live trial rehearsal below exercises packet forwarding.
- Run `python tests/trial.py` on a disposable Linux Docker host with Chromium and Playwright. Four temporary containers use NET_ADMIN. Two private networks simulate a learner, an adult and an external site behind OpenWrt. Dropbear, nftables, routing and ICMP are real. A stub supplies interface names because the container has no netifd. Tests verified refusal after a lease change, dry-run key validation, selective rejection, local connectivity, manual resume, original table inventory and kernel expiry. The default run shortens the expiry check. Use `LAMP_FULL_TIMERS=1` for the full ten-minute trial and 90-second interruption. The hardware trial and its remaining checks are recorded in the Fedora laptop pilot above.
- A live read-only lease import and a loopback sign-in succeeded on the classroom host. The planner owner selected a device and the live lease check succeeded. The lease check did not change household rules. Verify the actual Wi-Fi address on the device before any trial. Physical multi-device testing, remote subscriptions and classroom account linking remain future work.

## NextDNS and backlog

- The planner supports local list review and optional session-only API access. It creates a dedicated NextDNS profile, checks for outside edits, publishes the selected domains, verifies the result and offers one previous version. Existing router mappings stay untouched. See [NextDNS setup](parent-planner.md#publish-custom-lists-to-nextdns).
- Run `python tests/dns.py` in the Playwright environment. Seven checks use a simulated account and HTTP responses. An additional interactive rehearsal verified that a dummy key was neither echoed nor present in the browser or saved state. The public API rejected an unauthenticated request as expected. No authenticated NextDNS write or NextDNS routing change was tested.
- **Backlog** includes IPv6 enforcement. Current tests cover IPv4 only. Other remaining work includes NextDNS profile routing and subscription updates.

## Weekly schedule checks

On 22 December 2026 the isolated ten-minute trial kept the test client paused at 30, 150, 300, 450, 570 and 590 seconds. At each check the adult client still had external access and the learner could reach the LAN. Access returned after 600 seconds. A separate run confirmed recovery after 92 seconds without a weekly renewal. A clean classroom stack passed the smoke test before and after restart. All 11 weekly unit tests and the browser suites passed.

- `python3 tests/weekly.py` covers calendar boundaries, Melbourne daylight-saving transitions, clock skew, draft isolation, missing assignments and failure recovery. Run it with the standard Python library and time zone data.
- The isolated Docker rehearsal in `tests/trial.py` also checks the weekly key, real IPv4 web requests, a local lesson, controlled renewal, the extra-time override, disable, reactivation and a changed lease. The regular run invokes the worker directly with an isolated home and simulates timer availability. Set `LAMP_CHECK_OFFLINE=1` to wait for real 90-second expiry.
- A separate temporary user timer fired at 30-second intervals while the test planner was closed. The learner lost external access at the start, stayed paused through renewal and regained access at the end. The second device and LAN path remained reachable. The rehearsal used synthetic clients, real Dropbear and nftables, and simulated netifd interface lookup. Persistent scheduling on the physical network and a full host reboot remain unverified.
- Follow the [installation and recovery instructions](parent-planner.md#run-a-weekly-schedule-on-one-device). The service runs independently of the classroom containers. Disable the timer before restoring private state. Keep test credentials outside the repository.

## Family hub and hardware pilot

See [the pilot guide](family-appliance.md) for the device boundaries, kit design, credits and release checks. The hub serves public static files. It holds no router credentials or device inventory. Keep real device identifiers out of screenshots, logs and Git.

- Validated Caddy and restarted only the portal. Both loopback and LAN smoke checks passed. Signed in and out of the three starter roles. The hub links opened the coach dashboard, classes and device settings with the appropriate roles.
- Run `python tests/family.py` with Playwright 1.66.1 and Chromium installed against the local stack. Set `PORTAL_IP` to exercise a LAN address. The checks cover keyboard focus, five widths from 320 to 1440 px, all downloads, invalid inputs, reset and no network requests during edits. Both addresses passed locally.
- An isolated Firefox installation accepted the generated classroom-only policy. Classroom sign-in and the resource port were reachable, while a different host returned `NS_ERROR_BLOCKED_BY_POLICY`. AdGuard Home 1.0.3 in a disposable container matched the sample subdomain for the selected IPv4 client and left the second client unaffected in its rule checker.
- OpenWrt 25.12.7 x86-64 in an isolated container parsed the disabled download with UCI. Enabling it inside the disposable configuration produced the expected firewall4 output for two sample addresses, weekday hours and rejection toward WAN. The container lacked ubus and netlink access. No kernel rules were applied, and no household router, DNS or browser settings changed.
- Physical OpenWrt checks covered leases, ordinary DNS, a one-device pause and temporary website filtering on one phone. Pi hardware, scheduled enforcement and persistent website filtering on the home router remain untested. Inspect the ARM64 and x86-64 Podman jobs on each release. Keep active control and owner pairing out of the HTTP preview.

## Podman deployment

Use rootless Podman with `podman-compose` 1.6.0. The services need separate network namespaces because they both listen on ports 8080 and 8081. The site files are mounted read-only with shared SELinux labels. Use the explicit Compose provider so Docker Compose cannot take precedence on hosts with both installed.

The [Podman rehearsal](https://github.com/nissifield/flask-and-lamp/actions/runs/50985848944) started the services, checked the routes, installed the Python starter and restored a full Podman volume into a new project. Sign-in returned after restore, with three accounts, seven resources, four lessons and a six-question quiz. The Docker fallback also passed a fresh installation and smoke checks in a disposable project. The earlier browser results below used Docker. The live server was not migrated. A Docker-to-Podman transfer and automatic startup after a reboot still need separate verification.

## Prototype walkthrough · 22 December 2026

The [16-screen tour](../portal/preview/index.html) uses a fresh test install with fictional accounts. Its screenshots are public, so keep live classroom screens and credentials out of this directory. Open the tour through the portal at `/preview/`. The actual classroom uses `/redirectuser/`.

| Check | Observed result |
| --- | --- |
| Fresh installation | Created three roles, two channels, four lessons and one quiz. The installer refused a second run. |
| Learner | Opened each self-check and completed the three HTML activities and three 18-page books. All four lessons showed Completed. Five correct answers out of six gave 83%. |
| Coach | Saw the same 83% and four completions. Hiding the Bible lesson removed it from the learner’s class. Restoring visibility brought it back. |
| Administrator | Viewed channels, settings, users and classes. Created a second test class. The original coach still saw only Family. |
| Sign-out and small screens | Back after learner sign-out returned to sign-in. At 375 px, the signed-in math activity fit, expanded and allowed sign-out through keyboard navigation. Public pages passed keyboard, touch or mouse and overflow checks at 320, 375, 768, 1024 and 1440 px. |
| Recovery | Stopped the disposable server, archived its volume and restored it into an empty project with no external route for Kolibri. A new browser session reopened the science book and Bible lesson. Both the restored copy and restarted original retained all four completions and the same quiz score. Removed both trial projects and volumes. |
| Deployment | A separate Docker bridge client reached both LAN ports. The initial live backup passed archive integrity checks, SQLite integrity and foreign key checks on 16 databases and 10 file checksum checks. The live classroom was not restored over or used for test submissions. |

The PDF viewer sometimes logged a null `classList` error while constructing the accessibility tree. The pages still rendered. Fast scrolling left the first book at 13 of 18 pages. Revisiting the missing pages and allowing progress to save corrected it. No screen reader, physical Fedora client, cross-host restore or full machine reboot was tested.

Guest access and self-registration are disabled in the starter classroom. A client on the network could still retrieve activity files and the quiz package directly with their exact resource URLs. Treat this as a family practice quiz. The assigned-only setting controls what learners see in the interface and does not make content files confidential.

## Starter classroom

The optional [installer](../classroom/install.py) targets the pinned Kolibri 0.19.5 image. It packages three illustrated HTML5 lessons from the portal and six original Perseus questions as a local schema 5 channel, imports three Book Dash titles and provisions the Family class. It requires a fresh classroom. Editing the practice pages does not change previously imported copies. A later release should version the channel and test updates with existing learner records.

Two disposable projects exercised installation. Chromium confirmed that a learner could open the Bible lesson, submit the review and see 100% for six correct answers. The class coach saw the score and completion. The first run exposed an issue with the embedded completion button. After switching to the parent frame’s SCORM API, a fresh installation showed **Resource completed** and **Move on** opened the illustrated book. Practice pages passed keyboard and viewport checks from 320 to 1280 CSS pixels.

On the configured server, all three roles reached their respective pages and signed out. The test quiz attempts stayed on the disposable installations. Host checks passed for both the LAN address and loopback, including port 8081 and rejection of unknown hosts. The later Fedora pilot confirmed direct access from a second physical device. The optional `compose.lan.yaml` permits a loopback Host header when a separate host forwarder is in use. It does not create that forwarder. Keep machine addresses, login details and host service settings outside Git.

The portal, parent guide and three starter activities run with Kolibri 0.19.5. Follow the [quick start](../README.md) to start a fresh classroom. No real accounts or classroom data are included.

## Evidence at this checkpoint

- Ran the official amd64 containers. Completed group setup with a temporary administrator in Chromium. Recreated both containers and confirmed a new browser reached sign-in with the existing volume.
- Checked the home page, keyboard expansion of activities, guide and classroom sign-in at 320, 375, 768 and 1280 CSS pixels. These were browser viewports on one host.
- The smoke test covers public pages, classroom routing, both ports and rejection of unknown hostnames. The agent team reviewed the platform choice, family workflow and deployment.

## Two-household exercise

- Used a disposable Compose project with one fictional facility, an administrator and two classes. Created one class coach and one learner per class using Kolibri's management shell. Used the built-in import commands for the Book Dash channel and one English PDF, *Sbu’s Special Shoes* (747 KB with thumbnail). No book or account data belongs in Git.
- In Chromium, the first coach created a lesson, added the book and saved it. The learner initially saw no assignment. Enabling visibility made the lesson appear. Reading all pages yielded **Completed by 1 of 1** in the class lesson report. Each coach saw only their own class in the tested views. Back after sign-out returned to sign-in. These are ordinary interface checks, not an authorization audit.
- With guest access off, the other learner could still see the shared library channel. The administrator selected [assigned materials only](https://kolibri.readthedocs.io/en/latest/manage/device.html). Library then showed classes for that learner, with no assignment. The restriction applies device-wide.
- Stopped the original before [restoring a full archive](recovery.md) into a fresh Compose volume. Kolibri had no external route. A fresh browser context allowed localhost requests only. The original learner reopened the PDF and the first coach saw the saved completion. The second coach created a new visible lesson offline. The other learner finished it and the second report showed **Completed by 1 of 1**. Restarting the original preserved its first report without the trial changes.
- At 375 CSS pixels, the slide-out menu's swipe zone intercepted a center click. The button's right edge and keyboard activation worked. Fast scrolling through the PDF could miss pages. Zooming in and revisiting pages completed it. The updated guide fit 320, 375, 768 and 1280 CSS pixels with visible keyboard focus. The smoke test checks guide text and routing. Classroom interactions were tested separately.

## Family Preview RC2 guide checks

The [family guides](guides/README.md) follow [RC2 at f7996e8](https://github.com/nissifield/flask-and-lamp/tree/f7996e8a39aa0852b915c875a5f8f1baf1b741df). Keep the version visible when sharing them. Check the release links, screen labels, working files and recovery steps again before adapting them to a different build.

The picnic lesson and private backup passed in Chromium, Firefox and WebKit. A fictional planner week was saved and changed at 320 CSS pixels in Chromium. Setup, assessment, provider, linked evidence and planner upgrade checks passed. The local Podman DNS service could not start when the host ran out of file watchers. In a disposable test network with a fixed internal address for Kolibri, the HTTPS smoke test, learner and coach sign-out, planner comparison and offline restore of a fictional 50% quiz score passed. The default network setup still needs a repeat on this host. No change to the published build or household settings was required.

Physical printing, screen readers, phone use, manual browser certificate import and independent recovery on replacement hardware still need a walkthrough with these guides.

## Next session

1. Repeat the family walkthrough on a physical phone. Check touch targets, sign-out, zoom, assistive technology and translated guidance. Verify importing through the administrator interface.
2. Before using personal data, test encrypted access, protected backup storage and recovery on a separate host. Review privacy defaults. Check [project terms and contributor permissions](permissions.md) before accepting contributions.
3. With families, decide which parental controls are useful, including resource approvals, schedules and individual guardian access. Keep learners informed about what adults see.
4. For redundancy, define acceptable downtime and data loss. Test recovery to a replacement host before adding automatic failover. Simulate a failed primary and a network partition. Verify only one writer, content availability, progress integrity and safe return of the original host.

Additional parental controls and automatic failover remain planned. The current deployment has one server and one persistent classroom volume.

## Family workflow review · 29 December 2026

This development work uses fictional data. It does not change either published preview.

- **Recovery (#107).** [Compare 13 separate results](recovery-check.md) with the original list. [Recovery tests](../tests/family_restore.py) passed with disposable encrypted copies. A missing original, missing key, stale planner, wrong quiz result or interrupted checklist keeps the result incomplete. Only the adult can confirm a match. Independent recovery without access to the original computer is still open.
- **Private handover (#28, #30).** [Clear copy draft](parent-planner.md#prepare-an-educator-handover-without-sharing-a-login) keeps saved work. [Keyboard tests](../tests/planner_access.py) cover cancellation, confirmation and focus return. [Transfer checks](../tests/adult_transfer.py) cover the private file preview. A downloaded copy survives sign-out. Independent privacy and spoken-feedback checks remain open.
- **Lesson packs (#43, #54).** [Plan this lesson](parent-planner.md#use-a-provider-pack) now retains the original title and edition when an adult selects one learner. The [two-profile test](../tests/providers.py) reproduced the cleared title before the change. It now checks that private edits and support choices stay out of a sibling’s task. No activities are added before the adult confirms.
- **Before downtime (#26).** [Compare trusted releases](upgrade.md#compare-two-releases-without-stopping-the-classroom) before stopping any service. [Upgrade checks](../tests/upgrade.py) covered local changes, revision and disk mismatches, interrupted saves and rollback with fictional files. The source check cannot authenticate a release or verify a running service. The complete host and signed Android upgrade trials remain open.
- **Test environment.** A local portal and classroom passed the smoke test in a disposable project with a temporary internal address for Kolibri because local container DNS was unavailable. The automated tests do not cover an independent family, a physical printer or a production deployment.
- **Separate RC2 phone check (#15, #79).** On [f7996e8](https://github.com/nissifield/flask-and-lamp/tree/f7996e8a39aa0852b915c875a5f8f1baf1b741df), the permission-free [child rehearsal](../tests/child_device/run.sh) passed on a Pixel 6 Pro with Android 17. It covered a simulated picker, invalid file, cancelled choice, hidden checklist, request expiry, offline classroom and accessibility controls. The temporary package was removed. Live pairing, the actual picker and TalkBack still need separate tests. Keep this result separate from the RC1 tasks in #131.
