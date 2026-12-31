# Optional collaboration trial

## Try Office files offline

In the desktop app choose **Office files**. Select a document, spreadsheet or presentation, then **Save a blank file**. Find the numbered file in **Home → Flask and Lamp Office**. Rename it in Files and keep the extension. Edit the saved copy in your usual app and reopen it to check your changes. This works without a classroom, planner or internet connection.

To practise recording an attempt, choose **Try a fictional example** or **Reopen fictional example**, then switch to the planner tab. If you have the extracted source folder, start with [the short family guide](office-start.html). Use invented records and keep the private planner running. You need no shared workspace, internet connection or subscription. Live editing is a separate trial for adults. Chat, video and learner access remain unavailable. No minimum or recommended hardware for the complete suite has been established.

1. Use a separate test account. Back up existing plans first. RC4 and earlier cannot open plans with Office records. In the [private planner](parent-planner.md#open-a-private-session), choose one fictional learner and a milestone. In the example, Alex already has a paper bridge milestone.
2. Go to **Record work → Work with a document, spreadsheet or presentation**. Choose a blank file or use a copy of an existing DOCX, XLSX or PPTX. Use your usual editor. Save a new copy for each attempt. Print from the editor for a paper lesson.
3. Choose the saved copy in the planner. The browser calculates a fingerprint on this device. Check the work date, the task reference and the status. Choose **Assigned** for planned work. Review what the learner actually did before recording an attempt or mark. Select **Save record**.
4. Choose **Edit record** and select a copy to compare it. Even resaving the same words can change the file. A match identifies identical bytes only. Use **Record submission** or **Record another attempt** for revisions.
5. Keep the original and each edited file in your private backup. The planner saves your entry, the file format and a fingerprint. It cannot recover the file. If a workspace goes offline you can still match local copies, teach, print and record work.

For a report, use a short reference and reviewed wording. Keep names of other learners, private comments and document links out. The organiser receives only the selected record data. Check the exact preview before export. A shared Office file might include speaker notes, hidden cells and revision history. Do not attach the group original to a learner’s report.

The browser checks basic packaging and size up to 16 MiB. Only use trusted documents. The browser reads the chosen file on this device to calculate its fingerprint. It does not display or upload the document. Printing and editing require your own editor. The Android planner can record a reference manually.

## Separate adult trial

The [workspace programme](https://github.com/nissifield/flask-and-lamp/issues/156) is experimental. Keep trials local, with adults operating fictional accounts only. No off-home access, hosted service or federation is in scope.

A helper must [prepare the isolated Linux test computer](workspace-runtime.md) first. Open **Office files**, select a file type and tick **Show optional two-adult trial**. Choose **Check local setup**. If the tools are ready, select **Try editing together** and read the warning. Choose **Start trial** only for a disposable exercise. Wait for **River and Garden are connected** in the Office files window. Close either browser to discard the session.

A helper can also use these commands in the trial environment. Installing the classroom does **not** start these services. You can skip them entirely.

```sh
python workspace/try_office.py --check
python workspace/try_office.py --try docx
```

1. Read the check first. This looks for local tools and downloads already on the computer. It cannot establish how many people the computer can support.
2. Choose `docx`, `xlsx` or `pptx`. Type `TRY` in the terminal to open two temporary adult views of a blank file. Leave the terminal open. Check that both people are connected before typing. Never use real records.
3. Try an edit in each window. Press Enter in the terminal to finish. Closing a window, a detected connection loss or the 15-minute limit also ends the session. **The trial discards all files and accounts.** If either writer disconnects, stop even if the editor says it saved. Check the cleanup instructions before starting again.

The trial starts with a blank file and has no automatic transfer to the planner. Use the private desktop workflow above for a file you want to keep. Test results and formatting limits are in the [operator notes](workspace-runtime.md) and [compatibility issue](https://github.com/nissifield/flask-and-lamp/issues/227).

**Storage example.** The three local Linux x86-64 image sizes reported by Podman added up to 4.3 GiB before shared layers. Download size, actual disk use, browser files, room for updates and backups are separate. This one measurement cannot establish a minimum.

## Decision for [#157](https://github.com/nissifield/flask-and-lamp/issues/157)

**Proposed design.** Test a separately managed workspace with Nextcloud Files and Talk plus **one** editor. The current trial covers file editing only. Open the selected file or room in a separate browser tab. A separate sign-in adds a step but lets families keep teaching during upgrades. Embedding the suite and sharing sign-in would couple classroom availability, browser cookies and identity recovery to another application. Defer both. A link to a manually administered server would leave parents to manage accounts, updates and recovery themselves. Reject that as a turnkey installation.

```text
Browser ── classroom HTTPS ── portal ── Kolibri ── classroom volume
        ├─ private planner and offline files under the parent's control
        └─ optional workspace HTTPS on a separate origin
              ├─ Files, accounts, versions and access rules ── private database and files
              ├─ editor ── temporary access to one approved file
              └─ Talk ── room membership, retained messages and local media paths
Parent selects one revision → local preview → private evidence copy
```

Proposed boundaries build on [the existing stack](../compose.yaml), #111 and #28.

* A separate rootless project owns its network, storage, resource limits and secrets. No classroom volumes, shared login cookies, public document paths or container socket in a service. Provision local identities with a one-use setup credential. Delete it after setup. Keep admin privileges out of the browser integration.
* Use a trusted private certificate per origin and validate both directions of editor callbacks. Restrict callbacks to the configured suite and editor. Reject expired grants. Never put credentials, names or document titles in launch links, diagnostics or public resources. Report component status and error codes only.
* The parent chooses an activity, file, role and expiry. Files owns revisions. No automatic planner uploads. Evidence is a separate, selected copy after previewing and removing hidden comments, speaker notes, authors and other learners' data. Explain downloaded copies cannot be recalled.
* Keep calls on the local network. Check [Talk media requirements](https://nextcloud-talk.readthedocs.io/en/latest/quick-install/) and verify operation with external access blocked. Reject default external relays, remote processing, mandatory paid features and cloud identities.

### Walkthroughs to verify with River and Garden

| Situation | Expected parent experience | Proof required |
| --- | --- | --- |
| River starts or upgrades | “Add collaborative documents, chat and video” stays unchecked. Show measured minimum and recommended requirements alongside the choice. Unknown or inadequate hardware leaves the core available. | Compare downloads, accounts, ports and startup dependencies with the base install. No workspace side effects. No automatic opt-in by helpers. |
| River opts in later | Show space needed and progress. Create the owner and a private example. Invite Garden's adult only. Offer retry or cancel if provisioning stops. | Before showing Ready, verify TLS, an authorised save and reopen, denied guest access and a moderated test call. Check the original classroom report. |
| Editor or rooms fail | “Workspace unavailable. Continue with your lesson or print an activity.” Flag unsaved work. Never show a failed save as completed. | Interrupt startup and an active edit separately. Reopen a Kolibri lesson, planner and printable with the suite down. Restore service and compare versions before retry. |
| River disables or removes it | Offer export, stop access and keep files. Re-enable after verification. Permanent deletion requires a separate confirmation and inventory. | Revoke sessions, invites and links. Remove private routes and services. Check classroom progress and evidence remain. Check stored data survives disable and re-enable. |

**Baseline check** · Inspected the base Compose file and LAN and HTTPS overrides at `d775286`. They declare only Kolibri and the portal, with classroom and certificate volumes. The simulated installation checks in `python3 tests/preflight.py` passed. The four transitions above still need a working integration for runtime testing.

### A restore can reinstate a removed tutor

In a [local Nextcloud Files test](workspace-validation.md#nextcloud-files-recovery-lab), the old backup brought back the tutor's read access. Require a parent to review current permissions **before** re-enabling access. Never assume an older copy knows about a later removal. This finding applies to the tested file shares. Editor and room selection stays open.

### Removing a file share and ending a session are separate actions

The [HTTP session trial](workspace-validation.md#nextcloud-files-http-sessions) found that two active tutor clients immediately lost the shared file when River removed the grant. The tutor could still use the account. Require separate controls for **Stop sharing this file** and **Remove this person**. The second must remove all grants in scope, end the relevant sessions and prevent new access outside the remaining approved roles. Explain which other activities or households remain accessible before confirming. Keep the workspace unavailable during recovery until current permissions are checked and old sessions are invalidated.

Nextcloud Files remains a candidate for an isolated local workspace. These checks cover the server response to file access and session changes. They leave integration with the classroom, role setup, trusted HTTPS, assisted recovery, moderated calls and device-specific sign-out open. Keep learner access off.

## Candidate trials for [#159](https://github.com/nissifield/flask-and-lamp/issues/159)

| Candidate | Install and readiness trial | Open release questions |
| --- | --- | --- |
| Nextcloud Office with Euro-Office | Try first. Use [signed production builds](https://github.com/nextcloud-releases/Office-DocumentServer/releases), enable the connector and verify a trusted round trip. [Upstream](https://github.com/Euro-Office/DocumentServer#readme) separates community test images from signed builds. | [Install guide](https://nextcloud.com/blog/how-to-install-euro-office/) lists amd64 and arm64. Prove a maintainable rootless package and review AGPL terms including additional conditions. |
| ONLYOFFICE Docs Community | Pair a [pinned Document Server](https://helpcenter.onlyoffice.com/docs/installation/docs-community-install-docker.aspx) and [Nextcloud connector](https://github.com/ONLYOFFICE/onlyoffice-nextcloud). Use a private per-install signing secret. Check an authenticated callback, edit and reopen on x86-64 and ARM64. | [Version 9.4 removed the old connection cap](https://www.onlyoffice.com/blog/2026/12/onlyoffice-in-2026). Verify actual image, signature, licence, branding, connector compatibility and capacity. |
| Collabora CODE | Test a separate CODE service with the Nextcloud Office connector. Restrict [WOPI file access](https://docs.nextcloud.com/server/latest/admin_manual/office/configuration.html) to the configured host. Verify discovery, file lock, save and release. | [CODE 26.04](https://forum.collaboraonline.com/t/introducing-code-26-04/4728) targets small teams and experimentation. Verify available architectures, release signatures, support period, limits and redistribution terms. |

For **each** candidate pin the server, connector, database, Files and Talk versions and verify release provenance before installation. Record support windows, source, notices and licence obligations under [#116](permissions.md). A Docker guide alone leaves Podman support unverified. Before upgrade, drain edits and take the encrypted snapshot described below. Rehearse migration on a clone. Roll back the matching software, configuration and data together on failure. For removal, revoke connector secrets and access, then follow River's removal path. Reject suites needing routine manual administration.

Score each editor separately for fidelity, privacy, moderation, measured load and unattended setup. Use **untested**, **failed**, **passed with a documented limitation**, or **passed**, with build and evidence references per score. The [Euro-Office trial](workspace-runtime.md) found limitations in a Word field and a spreadsheet chart. File permissions and session checks cover only the specific steps tested. The complete privacy, moderation, capacity and installation criteria remain open. The other editors are untested here. Data loss, unsafe access, unclear distribution rights or failed recovery block selection regardless of other scores. If none qualifies, keep the existing offline workflow.

## Reproduce the file checks

Use a disposable local test machine with LibreOffice, Poppler's pdftotext and a Python virtual environment. These packages are only for the lab. Run from the checkout. Use only trusted synthetic exports in the converter.

```sh
trial=$(mktemp -d)
python3 -m venv "$trial/venv"
. "$trial/venv/bin/activate"
python -m pip install python-docx==1.2.0 openpyxl==3.1.5 python-pptx==1.0.2 Pillow==12.3.0
python tests/workspace_office.py
python tests/workspace_office.py --prepare "$trial/input"
mkdir "$trial/returned"
```

Two approved adult testers should edit each file concurrently. River enters **River edit** and Garden enters **Garden edit**.

| File | River | Garden | Check on return |
| --- | --- | --- | --- |
| plan.docx | Bottom left table cell | Bottom right cell | Heading, emphasis, editable span field with value 12, table |
| trials.xlsx | A5 | B5 | Formula still sums 2 and 6, total 8, chart |
| report.pptx | Replace first slide title | Replace second slide title | Slide order, image placement, private presenter notes excluded from print |

Export all three under their original names into the returned directory. Run the check below.

```sh
python tests/workspace_office.py --check-edits "$trial/returned"
```

Repeat on desktop and mobile during a call. Test reconnect, conflicting edits to one cell, revision recovery, document chat, keyboard, zoom and screen reader use. Inspect fonts, chart labels, field editing (#152 and #153), images and actual printouts. Compare the suite's own PDF with the local render. Open in Microsoft Office where available. Log differences and unavailable checks separately.

**Local result** · LibreOffice 26.8.4.1 preserved the checked properties and rendered four PDF pages across three files. A second run used edits written locally by Python. Removing the heading style, replacing the formula with a constant or deleting speaker notes each failed validation. These were the initial local checks. The [two-adult trial](workspace-runtime.md) also tested simultaneous edits and reopened the downloaded copies. Full visual fidelity, physical printing and Microsoft Office remain unverified.

See [the safety, capacity and recovery checks](workspace-validation.md) before any pilot.
