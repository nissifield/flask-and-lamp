# Workspace release checks

The [design and document trial](workspace.md) comes first. These checks use invented River and Garden households, their siblings, a tutor and an unrelated guest. No child participates. Keep raw evidence outside Git and away from household installations.

## Who can take part · [#158](https://github.com/nissifield/flask-and-lamp/issues/158)

Keep the suite adult-only through the trial. An independent reviewer must verify the server and each client before any learner use. Missing controls, unanswered questions or an update that changes permissions keep learner access off.

| Role | Proposed limits |
| --- | --- |
| Parent owner | Approves people, scoped files, expiry, lesson hours in a named time zone and consent for each learner. Can end a session, revoke access and review reports. No access to another family's private records. |
| Invited adult or educator | Gets the named file and room for a fixed period. No further invitations, private tutoring channel, roster search, unsupervised breakout rooms or access to sibling feedback. Only specifically approved adults can moderate. |
| Learner | May join only the agreed session with a moderator present and use the assigned copy. No private messaging, new rooms, outside contacts, public links or recording. Can leave and privately flag a concern to their guardian. |
| Guest | No access even with a forwarded link. |

Default camera, microphone and screen sharing to off. Require explicit participation for each. Disable recording and transcription. Under the optional two-adult rule require two approved moderators throughout. On loss of quorum, end time, withdrawal of consent or lost supervision status, stop learner media, messaging, edits and new joins on the server. Revoke current grants. Reopening a file must never resume a session. Require fresh approval to restart.

Give a learner a persistent **Leave and report** action with a local route to their own guardian even after a call ends. Share the minimum incident description with that guardian only. The parent can immediately remove a participant and invalidate active sessions. Default to no retained chat after the session. Keep any parent-selected report separately with a visible deletion date. Display retention limits for server copies, backups and downloads before consent. Verify deletion, including after restore. No AI assessments or external processing.

### What still needs proof

* **Upstream controls** · [Talk settings](https://nextcloud-talk.readthedocs.io/en/latest/settings/) allow everyone when the allowed group list is empty. File conversations and public-share conversations have separate switches. Start with an explicit adult group and disable both. Verify [room permissions](https://github.com/nextcloud/spreed/blob/main/docs/constants.md), [direct conversations](https://docs.nextcloud.com/server/stable/user_manual/en/talk/conversations.html) and [file conversations](https://docs.nextcloud.com/server/stable/user_manual/en/talk/files_integration.html) on the pinned release.
* **Integration needed** · Verify user identity, guardian consent and expiry on each file, notification and room route. Recheck when an adult leaves, when the host restarts and when a device reconnects. Editing, comments and mentions may use their own controls.
* **Unresolved** · No candidate has demonstrated these limits across all routes. Reject learner access if a native client, old session, file sync or reopened document bypasses a rule. A hidden button is insufficient.

Run the following offline. The first command tests the grader. The second produces a private review form. The third must fail on a blank form.

```sh
python3 tests/workspace_safety.py
review=$(mktemp)
python3 tests/workspace_safety.py --blank > "$review"
python3 tests/workspace_safety.py --review "$review"
```

Use one form per build and device pair. For each task, record **allow** or **deny** separately for the visible interface and the actual service outcome. Test only in a disposable lab using the supported clients and service audit records. For blocked actions, confirm no delivery, persisted change or continuing stream. Use existing test sessions for expiry checks. Record unavailable observations as blank. Use short anonymous identifiers for build, client version and proof, with a private index to matching observations. No names, tokens, URLs or message text. The independent reviewer sets the review flag after checking the index. Rerun the final command. The grader checks 40 tasks on each client, including the [recovery checks](#check-who-can-return). It cannot authenticate evidence, grant access or attest to safe operation.

Start a fresh form for each run. Older forms lack recovery tasks. Keep notes in the private index. Extra fields cause the grader to reject the form.

## Measure the whole system · [#160](https://github.com/nissifield/flask-and-lamp/issues/160)

The [setup comparison](parent-setup.md#optional-collaboration) currently shows only host readings from the existing classroom check. It marks the whole workspace minimum and recommendation unknown. No edit or video workload has a measured limit, so the comparison cannot enable installation. Test the core storage check just below, at and above 1 GiB separately from the future workload trials.

Record a run ID, exact image digests, connector versions, OS, CPU model and cores, RAM, storage type and free space for downloads, install, updates, retained files and encrypted backups. Separately record each client OS, browser, device, camera, microphone, display size, network type, bandwidth cap and observed quality. Start on a modest x86-64 host. Repeat on ARM64 before supporting it.

| Lab workload | Matched 15-minute run, repeat three times |
| --- | --- |
| core | Open the same imported Kolibri lesson, play it and save progress. |
| editing | Continue the lesson while two adults edit the three fictional files. |
| lesson | Repeat editing with three adults on a local call. Record actual frame rate and resolution. Start at 360p and repeat at 720p. |

### Collect host readings in a Linux lab

Use a dedicated test network and fictional accounts. Choose the classroom storage directory and the one interface carrying the trial. Run the collector from the project folder. Replace the example paths and interface below. Save output in a private, empty folder. The command writes aggregate totals after 900 seconds. It does not collect filenames, network addresses, messages or identities.

```sh
umask 077
python3 tests/workspace_host.py collect /path/to/storage eth0 > host.csv
python3 tests/workspace_host.py join editing host.csv client.csv > editing.csv
```

Start the client timer at the same time. Supply a separate `client.csv` with header `second,kolibri_ms,edit_ms` and one row for each second from 0 through 899. Use observed timings only. For `core`, leave the last field empty. Use the matching workload name when joining. Keep one pair of files per run. The join checks intervals and numbers, but only the operator can confirm the recordings started together.

To check the collector alone, add `--seconds 5` to the first command. A short sample, counter reset, missing interval or invalid measurement cannot produce a matched trial. The host process reads aggregate CPU and available memory, space on the selected filesystem and traffic for that interface. It includes unrelated host work. It cannot measure a call, an edit or classroom performance by itself.

### Compare matched runs

Collect a common one-second series from zero. Measure host-wide used memory, total CPU as a percentage of the whole host, free disk, outgoing and incoming megabits per second, milliseconds to load the same lesson resource and time until the second client sees a test edit. Keep edit latency blank only for core. Record any stalled probes and interrupted calls separately. Treat missing samples as an incomplete run. Supply a local CSV with this header.

```text
second,used_mib,cpu_percent,free_mib,upload_mbps,download_mbps,kolibri_ms,edit_ms
```

```sh
python3 tests/workspace_capacity.py
python3 tests/workspace_capacity.py editing /path/to/fictional-run.csv
python3 tests/workspace_capacity.py --compare core.csv editing.csv lesson.csv
```

The first command tests the calculations. The second reports observed peaks and minima, then median and 95th percentile after one minute. The summarizer accepts shorter rehearsal traces of at least two minutes. For each repeat, use the third command with separate files in the order shown. Each needs exactly 900 samples. Check the run IDs, builds, host and network settings yourself. The tool cannot tell whether you ran a call or matched the conditions. Keep each JSON result with its run IDs.

A positive percentage means the lesson loaded more slowly than in the core run. The two provisional checks compare steady 95th percentiles. Lesson latency may increase by at most 25% and edit delay must stay under one second. Separately confirm there were no lost saves, dropped calls or failed lessons. Validate the targets with parents before adoption.

Repeat with controlled disk, memory and bandwidth reductions in the lab. Record the first failure and last successful configuration for each dimension.

Keep minimum and recommended specifications **unknown** until the full trials and #169. Then publish reviewed workload limits and supporting run IDs in one versioned data file used by both the installer and guide. Show only exact tested configurations and distinguish host and participant requirements. An observation file alone cannot enable installation.

## Recover a household · [#161](https://github.com/nissifield/flask-and-lamp/issues/161)

Extend [core recovery](recovery.md) separately after #107, #26, #28, #157 and #158. The current classroom backup excludes any future workspace.

1. Prepare two revisions, a comment, formula, private note, separate owners, a revoked educator and expired invitation. Compare the inventory of files, permissions, keys, configuration, database, rooms, retained messages, deleted records and any exclusions. Check storage for a second copy.
2. Stop writes and encrypt a consistent snapshot. Tell the owner who can decrypt it, where to store the passphrase separately and what cannot be recovered without it. Keep logs free of secrets. Test a wrong passphrase and interrupted restore on a fresh offline installation. Preserve both original and archive.
3. Before allowing sign-in, match identities and reapply current revocations and deletion decisions. Where these cannot be established, deny access pending parent review. Rotate secrets and invalidate old sessions, invites and public links.
4. Compare contents, revisions, calculations, ownership and visibility with the inventory. Check disk headroom. Repeat the permission trial and a failed upgrade with rollback. Check disabling and re-enabling preserve the same evidence and core progress.

### Check who can return

Use the [workspace review form](../tests/workspace_safety.py) to record each result on desktop and mobile. Keep both households fictional. Use a separate file for this exercise so the earlier co-editing check can still use an editable document.

1. Take a snapshot while Tutor can read a file and join a room. Keep a separate record of the current decisions. Remove Tutor, cancel the invitation and limit Garden to reading the shared file. Leave River’s note private.
2. Restore the older copy in isolation. Verify Garden cannot open the file before approval. Repeat without the current access record and with a different account using the same display name. Keep access closed in both cases.
3. Reconcile permissions, expire old sessions and reopen only inside the lab. Check the previous session, obsolete guest link, cancelled invitation, removed tutor and old room membership separately. Leave any untestable task blank. Do not enable public sharing to manufacture a test link.
4. Sign in again. River must see the private note. Garden must be able to read the shared file but cannot edit it or read River’s note. Confirm the file did not change. Blocking everybody would fail these checks too.

### Nextcloud Files recovery lab

**30 December 2026 · Isolated recovery for [#161](https://github.com/nissifield/flask-and-lamp/issues/161) and [#164](https://github.com/nissifield/flask-and-lamp/issues/164).** The earlier backup restored a tutor's old read permission. Keep a restored workspace closed until the owner reviews current access. These tests simulate that review with fictional decisions. Families do not yet have this recovery control.

In its default mode the [test runner](../tests/workspace_nextcloud.py) starts three separate rootless containers, one at a time. It uses the [server's own file and sharing APIs](../tests/workspace_nextcloud.php) through PHP on the command line. This mode starts no web server. The containers run with networking disabled, no published ports, no household mounts, a read-only root and temporary storage. The runner accepts no archive, directory, password or account input.

| Stage | Observed with fictional accounts |
| --- | --- |
| Create | River kept a private note and two revisions of a CSV. Garden and Tutor could read the CSV, but writes failed. Garden edited a separate file and shared it read-only with River. Guest and Sibling had no access. Public link creation was blocked. |
| Save and revoke | The fixture saved the configuration, SQLite database and files after the last PHP writer exited. It then removed the tutor and confirmed the file disappeared from that account. |
| First fresh container | Both old read permissions returned. The test removed both from River’s file and verified that even Garden could no longer read it. A fresh decision restored only Garden’s read access. The test saved a second snapshot. |
| Second fresh container | Only River and Garden could open the CSV. Both revisions, the private note and public link restriction survived. Garden’s separate edit, ownership and read-only grant to River survived every check. |
| Both snapshots | GnuPG rejected a wrong passphrase and a truncated encrypted copy before restore. Correct decryption reproduced the original archive bytes. |

To repeat on a disposable x86-64 Linux test machine, use rootless Podman, Python 3 and GnuPG with gpgconf. The first command downloads the pinned image. Omit it if that exact image is already present. The second command runs offline and leaves the downloaded image in the local cache.

```sh
podman pull "$(python3 tests/workspace_nextcloud.py --image)"
python3 tests/workspace_nextcloud.py
```

The trial used Nextcloud 33.0.12-apache, PHP 8.4.29, SQLite, Podman 6.2.1 and GnuPG 2.4.9 on Linux x86-64. Each snapshot stayed in memory in the runner. The passphrases were random and disposable. This is a lab test only. Never use this fixture to back up family work.

### Nextcloud Files HTTP sessions

Run the [HTTP client test](../tests/workspace_http.php) with the same pinned image and rootless Podman setup.

```sh
python3 tests/workspace_nextcloud.py --http
```

This mode starts a temporary PHP web server on loopback **inside one network-isolated container**. No host port is published. The test submits the Nextcloud sign-in form with independent cookies, checks the signed-in identity and requests the files through WebDAV. A browser is unnecessary. All five accounts are fictional. Guest and Sibling are ordinary local test accounts without grants.

| Check | Observed on Nextcloud Files 33.0.12 |
| --- | --- |
| Initial access | River, Garden and three Tutor sessions read the CSV. Garden and Tutor had the same display name but distinct account IDs. Guest and Sibling could not read it. Only River saw the private note. |
| Ordinary sign-out | Guest signed out. The account and file requests returned HTTP 401. |
| Restart and removal | After a restart, removing the file grant left two active Tutor clients signed in. Both received HTTP 404 for the CSV. Garden retained access. The third Tutor client stayed idle until after recovery. |
| End Tutor sessions | Nextcloud’s account controls removed all three Tutor session records. The two active clients received HTTP 401 for both account and file requests. Garden stayed signed in. |
| Quarantine | With the listener stopped, the old copy restored both CSV grants and at least three Tutor session records. The test removed both grants, checked denial for Garden and Tutor, and cleared every test account’s old sessions. |
| Check approval | The listener stayed closed with no approval, an earlier recovery ID, the wrong account, the wrong file or edit rights. A fresh decision for this recovery allowed Garden to read River’s CSV. Only then did the listener restart. |
| Reopen | Every old client, including the idle Tutor client, received HTTP 401 for account and file requests. After fresh sign-in, only River and Garden could read the CSV. They could still read Garden’s separate edited file. Tutor could sign in but had neither file. |

The lab supplies the review decision separately from the archive. It uses the Nextcloud sharing API and the built-in session list and removal commands. The decision check is part of the test runner. It does not authenticate a parent, recover every workspace permission or provide a sign-in gate in a deployed service.

The HTTP trial uses a temporary **unencrypted** snapshot of SQLite, files and configuration inside the container. The client’s temporary password files, cookies and PHP session files stay outside the snapshot. The restored database still contains account and session records. The default three-container trial separately checks encryption. Both tests use the built-in service controls directly. Revoking a file does not disable the tutor's account or erase previously downloaded copies.

**Still open** · Check actual browser and mobile interfaces, trusted HTTPS, shared-device caches, remembered sign-ins, account removal, time-limited invitations, rooms, calls, external storage and deletion deadlines. Validate a parent restoring a real installation, app upgrades, recovery key custody and the classroom backup tool. The [upstream backup](https://docs.nextcloud.com/server/stable/admin_manual/maintenance/backup.html) and [restore](https://docs.nextcloud.com/server/stable/admin_manual/maintenance/restore.html) guides cover additional installation-specific data. Check the matching release before any deployment. #158, #161 and #164 remain open.

## Delivery order after the trials

| Work | Depends on | Evidence to collect |
| --- | --- | --- |
| #162 choice and #163 guided install | #111, #157, #160, #161 before release | Unchecked on clean install and upgrade. No downloads when declined. Recover after interruption and add later. |
| #164 roles | #157, #158, #28 | Expiry, sign-out, invitation limits and immediate revocation in two households. |
| #165 files and #166 calls | #158–160, #163, #164 | Both adults edit while calling. Check loss of moderator, save, restart and reopen. |
| #167 assignments | #164, #165, #35, #45 | A separate original, submission, feedback and revision per learner. Retain a paper option. |
| #168 private evidence | #165, #167, #77, #78 | Preview one chosen revision. Remove hidden metadata and verify no sibling, room or live link is included. |
| #169 independent walkthrough | #158, #161, #163, #165, #166 | New parent completes setup, lesson and recovery. Log help, failures, accessibility, offline use and low-resource results before any turnkey claim. |
| #170 tools, #171 two households, #172 larger sessions | #169 first. Also #158 for tools, #168 and #140 for households, #160 and #166 for larger calls | Assess calendars, forms and boards separately. Rehearse one consented project locally. Compare BigBlueButton using the same safety and capacity checks. |
