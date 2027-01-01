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

Use one form per build and device pair. For each task, record **allow** or **deny** separately for the visible interface and the actual service outcome. Test only in a disposable lab using the supported clients and service audit records. For blocked actions, confirm no delivery, persisted change or continuing stream. Use existing test sessions for expiry checks. Record unavailable observations as blank. Use short anonymous identifiers for build, client version and proof, with a private index to matching observations. No names, tokens, URLs or message text. The independent reviewer sets the review flag after checking the index. Rerun the final command. The grader compares entered results with the 28 tasks on each client. It cannot authenticate evidence, grant access or attest to safe operation.

## Measure the whole system · [#160](https://github.com/nissifield/flask-and-lamp/issues/160)

Record a run ID, exact image digests, connector versions, OS, CPU model and cores, RAM, storage type and free space for downloads, install, updates, retained files and encrypted backups. Separately record each client OS, browser, device, camera, microphone, display size, network type, bandwidth cap and observed quality. Start on a modest x86-64 host. Repeat on ARM64 before supporting it.

| Lab workload | Matched 15-minute run, repeat three times |
| --- | --- |
| core | Open the same imported Kolibri lesson, play it and save progress. |
| editing | Continue the lesson while two adults edit the three fictional files. |
| lesson | Repeat editing with three adults on a local call. Record actual frame rate and resolution. Start at 360p and repeat at 720p. |

Collect a common one-second series from zero. Measure host-wide used memory, total CPU as a percentage of the whole host, free disk, outgoing and incoming megabits per second, milliseconds to load the same lesson resource and time until the second client sees a test edit. Keep edit latency blank only for core. Record any stalled probes and interrupted calls separately. Treat missing samples as an incomplete run. Supply a local CSV with this header.

```text
second,used_mib,cpu_percent,free_mib,upload_mbps,download_mbps,kolibri_ms,edit_ms
```

```sh
python3 tests/workspace_capacity.py
python3 tests/workspace_capacity.py editing /path/to/fictional-run.csv
```

The first command tests the calculations. The second reports observed peaks and minima, then median and 95th percentile after one minute. The summarizer accepts shorter rehearsal traces of at least two minutes. A release run needs all 900 samples. Repeat with controlled disk, memory and bandwidth reductions in the lab. Record the first failure and last successful configuration for each dimension. Proposed trial targets are no lost saves, dropped calls or failed lessons, steady 95th percentile edit delay under one second and lesson latency within 25% of the matched core baseline. Validate these targets with parents before adoption.

Keep minimum and recommended specifications **unknown** until the full trials and #169. Then publish reviewed workload limits and supporting run IDs in one versioned data file used by both the installer and guide. Show only exact tested configurations and distinguish host and participant requirements. An observation file alone cannot enable installation.

## Recover a household · [#161](https://github.com/nissifield/flask-and-lamp/issues/161)

Extend [core recovery](recovery.md) separately after #107, #26, #28, #157 and #158. The current classroom backup excludes any future workspace.

1. Prepare two revisions, a comment, formula, private note, separate owners, a revoked educator and expired invitation. Compare the inventory of files, permissions, keys, configuration, database, rooms, retained messages, deleted records and any exclusions. Check storage for a second copy.
2. Stop writes and encrypt a consistent snapshot. Tell the owner who can decrypt it, where to store the passphrase separately and what cannot be recovered without it. Keep logs free of secrets. Test a wrong passphrase and interrupted restore on a fresh offline installation. Preserve both original and archive.
3. Before allowing sign-in, match identities and reapply current revocations and deletion decisions. Where these cannot be established, deny access pending parent review. Rotate secrets and invalidate old sessions, invites and public links.
4. Compare contents, revisions, calculations, ownership and visibility with the inventory. Check disk headroom. Repeat the permission trial and a failed upgrade with rollback. Check disabling and re-enabling preserve the same evidence and core progress.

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
