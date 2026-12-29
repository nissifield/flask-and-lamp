# Family preview checks · 29 December 2026

**Historical test results.** See the [maintainer handoff](handoff.md) for later checks. The local integration combined [#146](https://github.com/nissifield/flask-and-lamp/pull/146) at `52ad302` with [#154](https://github.com/nissifield/flask-and-lamp/pull/154) at `fd5c64f` on `52a6d72`. All checks used fictional entries. No household installation, real learner records or live school submissions were involved.

## What passed

- On Fedora 45 with rootless Podman, 31 suites ran in each of Chromium 161.0.8219.4, Firefox 162.0.1 and WebKit 27.2. The baseline covered starter and planner flows, teaching and marking, private transfers, evidence selection, sibling separation, review and print layouts, accessibility prompts and sign-out. All 93 runs passed.
- After the [private draft change](victoria-plan.html) at `c7c510f`, the Australian ZIP, linked evidence and Victorian plan checks passed in all three engines. The Victorian checks cover keyboard input at 320 pixels, zoom, an encrypted save and reopen, cancelling a replacement, wrong passphrase, damaged and oversized files, hidden answers, sibling isolation, leaving the page during a read and a browser without Web Crypto.
- The [optional VRQA subject template checked during the trial](https://www2.vrqa.vic.gov.au/develop-home-education-learning-plan) matched the reviewed blank. All three browsers produced a separate copy. The original and every ZIP member other than the document XML stayed unchanged. LibreOffice Writer 26.8.4.1 opened all three copies headlessly and produced six A4 pages each. Extracted text included the last area, all 60 repeated test sentences and Unicode. Child fields, school arrangements and two exempted answers stayed out.
- The backup, planner backup, family restore, interrupted setup and upgrade checks passed. A separate HTTPS rehearsal restored a fictional classroom in a new Podman project with the original issuer and matching planner. A coach saw the saved 50% score with the restored classroom isolated from the internet. The private timer rehearsal passed after browser runs finished and a shell-only file limit increase. An earlier run hit the host file-watch limit.
- Starter assessment, provider, family status, first-run, preflight, rights register and review inventory checks passed. The inventory verifies file consistency. Independent licensing and teaching reviews remain open.

## Limits for the next review

The protected planner download is separate from the classroom backups. Save one file per child and check the private copy before switching learners. Anyone with a readable export, including a Word file or printout, can read its contents.

Keep the release and independent recovery gates open. The exercise used one host. It does not establish recovery by a parent on replacement hardware. Screen readers, real phones, physical printing, Microsoft Word and independent layout review still need checks on a single candidate. The isolated tests do not validate household routers, Android controls or a general PDF editor.
