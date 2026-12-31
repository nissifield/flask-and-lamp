# Upgrade a planner that already has learner work

**Ubuntu desktop installer** · Start with [the app’s update and recovery checks](desktop-recovery.md#before-an-update) for RC10.2 or [your published version’s guide](release-candidate.md). The comparisons below are for Git checkouts and portable kits.

**Start with a copy.** Keep the current installation running while a helper compares [two Git checkouts](#compare-two-releases-without-stopping-the-classroom) or [two portable kits](#compare-two-portable-kits). These commands inspect the software. They do not install it or roll it back.

1. [Check what an older planner can reopen](#know-the-one-way-step) before saving an Office record, new year, publisher collection, evidence transfer or paperwork preference.
   If you use Office files or a backup checklist, [keep a way back to RC6](#keep-a-way-back-to-rc6).
2. [Rehearse recovery](recovery-check.md) using fictional records. [Check the outage fits](#allow-time-to-turn-back) before asking to stop the classroom. Pausing the renewal worker can let temporary device rules expire.
3. [Freeze the planner](#freeze-and-check-the-planner), then [check an isolated copy](#verify-on-the-copy-then-decide). Keep the earlier release and its matching records. [Stop and preserve both versions](#if-interrupted-or-reverting) if anything is missing.

These steps cover the development preview. Use the software and restore instructions that match each backup.

## Know the one-way step

| State | Current planner | Planner at `dbe6a96` |
| --- | --- | --- |
| Existing profile with goals and records | Opens without a conversion | Opens its original plan |
| First saved change to a new year | Keeps earlier goals and records under `history` and dates the current goals with `period` | Rejects the entire plan, even when only one learner changed |
| Saved unit from a publisher collection | Checks the unit edition, rights and known publisher | Rejects the added publication fields. The same applies to the previous multi-year reader at `890ee26`. |
| First confirmed adult evidence export | Retains private links on the selected learner and records | Older releases including `cbea6df` cannot read the added identifiers. Keep a snapshot from before the first transfer. |
| Saved paperwork preference | Reads optional household and profile choices | Rejects these fields. Update all readers before saving a preference. |
| First Office file record | Stores the task reference and, if selected, a private file fingerprint. Back up the actual files separately. | Rejects the plan. RC4 also rejects this evidence type, with or without a fingerprint. Keep the original snapshot and upgrade all readers first. |
| Plan from a different release | Check it separately | Check that exact reader on a copy |

An earlier period has a start date and its own goals. Start dates increase. A new current period may have no goals yet. Opening the dashboard alone does not add these fields. Once saved, use matching planner, client assets, gateway and worker versions together. An old reader that cannot validate the file may also interrupt scheduled renewals. Never strip history, merge the goals by hand or submit an older browser tab’s stale plan.

## Keep a way back to RC6

Both the Git and portable kit checks flag changes to the status reader and recovery helper. They compare the software without opening your private checklist or documents.

1. **Before switching**, keep your original [dated checklist](recovery.md#check-backup-dates) with your RC6 records. Use a separate private copy for this preview. A missing `office` row shows as **unknown** here. RC6 rejects the whole list if that row is present.
2. **Check every editable file** even if the planner looks complete. Back up the original and every DOCX, XLSX or PPTX attempt separately. A fingerprint cannot restore a document. [Reopen and match each version](recovery.md#check-office-files) to the learner and attempt. Stop if one is missing or different.
3. **If you go back**, use RC6 with its own snapshot and original checklist. Keep later files and notes separately. Repeat the Office checks by hand. The earlier 15 answers leave [row 16](recovery-check.md) unconfirmed. Mark it unused only if nobody used Office files.

## Decide whether to proceed

On a version with a status menu, run option **5** in `python3 -B classroom/start.py` and check the [support record](pilot-support.md). If you have a family receipt, [check all three backup files](recovery.md#check-the-three-files-against-a-receipt) while the classroom is running. Check available space for the previous installation, new images, archives and an isolated working copy. Download and verify the matching release before taking services offline. If the operating system, data reader, certificate or recovery key is uncertain, stop here. Never accept a changed certificate to make an update work.

Confirm a [recovery rehearsal](recovery.md) first. Keep a copy of each learner’s [offline files and originals](recovery.md#where-are-our-records), including `.lamp`, `.lamp-plan`, `.lamp-state` and `.lamp-family` where used. Keep the matching tools that open them. Before switching, show the owner exactly which host, versions, outage and unsaved changes are involved. Wait for confirmation. After either update or rollback verify both HTTPS ports, reopen the same lesson and coach result, inspect the original and changed dates and reopen one picture and its private note. Keep the previous state until every comparison passes.

## Compare two releases without stopping the classroom

For an isolated rehearsal with fictional records, keep the current and proposed versions in **separate, trusted Git folders**. Verify the candidate independently before running its code. Use the full 40-character commit IDs from the original installation record and the reviewed candidate record. Copying both IDs from the folders you are checking defeats the comparison.

Run this from the proposed version’s folder. Replace the example paths and IDs. For `--storage`, use the existing classroom storage folder on the host. The 20 GiB figure is an example. Budget for the new images, archives, a second working copy and room for growth.

```sh
python3 -B classroom/upgrade_check.py \
  --current "/path/to/current/checkout" \
  --current-id "FULL_INSTALLED_COMMIT_ID" \
  --target-id "FULL_REVIEWED_COMMIT_ID" \
  --storage "/path/to/classroom/storage" --required-gib 20
```

- **STOP** means leave the services running. Check the folder, recorded revision, free space, access, local changes or time budget. Preserve changes. Never reset a checkout to clear a warning. The disk check reads permissions and free space without writing a test file. It cannot check quotas or a separate backup drive.
- **Source comparison complete** means both Git revisions matched and the selected disk met your budget. Compare the two image pins in each release with the review records. The summary compares all tracked files. It groups the planner, evidence organiser, classroom and HTTPS setup (including the launcher and portal), plan and portfolio forms, and other files. A difference in any group needs review. A file match alone cannot prove that two versions read the same records. Rehearse any change to the planner, evidence organiser or HTTPS setup on a copy. Even when the files match, check the actual running images, local settings, original certificate and separate backup drive.
- **Pause here.** The check cannot verify signatures, ignored files, a running installation or backup contents. It never starts an update. For custom setups or ordinary source ZIP downloads, arrange a separate review.

Use the original software version to [check that each copy opens](recovery.md#check-the-three-copies-before-restoring) and compare the frozen planner before staging the rehearsal.

## Compare two portable kits

Use this only for two [portable classroom kits](portable-kit.md).
Keep each original ZIP and its extracted folder separate. Use the two
independently saved SHA-256 checksums and full revision IDs. Run from a
trusted version of the helper. Replace the paths, identifiers and free-space
budget below. Both extracted folders must match their ZIPs exactly. Extra files, including Python cache files, can stop this check. Keep the installed folder intact if it fails. Comparing a fresh extraction alone cannot confirm the installed folder.

```sh
python3 -B classroom/upgrade_check.py \
  --current "/path/to/installed/Flask-and-Lamp" --current-id INSTALLED_COMMIT_ID \
  --current-kit "/path/to/original.zip" ORIGINAL_SHA256 \
  --target-folder "/path/to/proposed/Flask-and-Lamp" --target-id PROPOSED_COMMIT_ID \
  --target-kit "/path/to/proposed.zip" PROPOSED_SHA256 \
  --storage "/path/to/classroom/storage" --required-gib 20
```

The check reads both ZIPs and both folders without running their code or
loading images. It reports changes to the planner, evidence organiser,
classroom, plan and portfolio forms, container archives and other packaged files. It cannot prove that
an older version will open newer records. If anything differs unexpectedly,
leave the current classroom running. Even after a successful check, rehearse
the protected backups, certificate and separate records before agreeing
on downtime. Keep the previous software with its matching recovery copies.

## Allow time to turn back

Both comparisons can check a time budget. First [rehearse the switch and return](#rehearse-a-host-update-with-fictional-records). **Image pins changed** means the two releases name different classroom or web server images. The standard host rehearsal requires matching images and Compose files. For a change, keep the original running until a separate trial verifies migration and recovery on copies. A successful source comparison alone cannot clear that warning.

Time each direction separately on representative copies. Include stopping writers, checking the backup is current, restarting and checking the records. For the return, include preserving the failed copy and restoring the **previous software with its matching snapshot**. Round both times up to whole minutes and allow for delays.

Add `--outage-minutes 60 25 20` to either comparison command, replacing the example values in order.

| Minutes | What to enter |
| --- | --- |
| 60 | Longest time the family can be without the classroom |
| 25 | Time to switch and check the proposed version |
| 20 | Time to return and check the previous version |

This leaves 15 minutes spare. If you stop at 3 pm, start the return by **3:40 pm** unless all checks have passed. Turn back sooner if a check fails. A short window stops the check. With no spare time, any delay could force an early return. Without the option the helper skips timing. It never starts a timer or changes the installation.

Before stopping, show the owner the two versions, verified recovery point, any work saved since then and both deadlines. Wait for explicit confirmation. If records have changed, [preserve them and repeat the checks](#check-for-work-saved-after-the-backup). Keep the classroom running if there is any doubt.

## Rehearse a host update with fictional records

Use a disposable Linux test account and **two separate, trusted, clean Git checkouts**. Inspect both versions before running anything. This exercise runs their code. It requires matching Compose files and pinned images, rootless Podman, podman-compose 1.6.0, GnuPG, OpenSSL, NSS `certutil`, Playwright Chromium and free ports 8080 and 8081 on 127.0.0.46. Allow internet access for the starter books. Leave space for three classroom projects and temporary backups.

From the root of this project, substitute the paths and reviewed 40-character revisions from your own records.

```sh
python3 -B tests/host_upgrade.py \
  --current "/path/to/old-checkout" --current-id FULL_INSTALLED_COMMIT_ID \
  --target "/path/to/candidate" --target-id FULL_REVIEWED_COMMIT_ID
```

The test creates a fictional HTTPS classroom, completes a lesson and saves a 50% quiz result. It uses temporary browser trust and makes encrypted copies with the original release. It checks that the wrong revision and a stale plan fail, and that cancelling before staging leaves both volumes absent.

The candidate and rollback each use a **fresh restore of the same original snapshot**. Each time, the test checks both HTTPS ports, the original issuer, learner sign-in and sign-out, two learners’ goals, dated work and the coach’s result. Kolibri has no default IPv4 route on either restored project. The test removes its temporary projects and volumes. If interrupted, identify only the randomly named test projects before attempting cleanup.

This exercise covers switching the host software on a copy. It cannot establish compatibility across container image changes, preserve edits made after the snapshot, test sudden power loss or replace an independent rehearsal on replacement hardware. Test standalone evidence files and companion apps separately.

**30 December 2026 trial** · Fedora Linux 45 x86-64 with Podman 6.2.1 and podman-compose 1.6.0. A run from RC3 (`f3f7ee3`) to `130f079` and back to RC3 took 82 seconds, including preparation. The original encrypted copies were ready at 43 seconds, the candidate passed at 62 seconds and rollback passed at 82 seconds. The coach saw the saved 50% result at both stages. Kolibri logged that the `ip` command was missing during startup. The HTTPS, browser and network checks passed. These timings apply only to this small fictional example.

## Before the outage

1. Record the trusted current and proposed source revisions, classroom image digests, local configuration, package versions, service units and which timers are enabled. Keep the previous release available. Compare signing and distribution records using the [release review](review.md#upgrade-and-reversal).
2. Choose a completed task, its score or unmarked status, an upcoming task and a second learner’s unchanged work. Note the saved teaching week and approved controls for two devices privately. Draft lists and approved rules can differ.
3. Arrange encrypted storage and an independent recovery key. Schedule a separate outage for the [three protected copies and isolated restore](recovery.md#make-the-three-copies). Verify a coach can see the same assignment and result on the restored copy. Classroom backups exclude the private planner, account file and server credentials.
4. Sign out and close open sessions. Stop the planner, gateway and all writers to the state, including renewal workers and their timers. Confirm none are still running. Keep the classroom copy isolated. Keep any service that can contact household devices disabled during rehearsal.

## Freeze and check the planner

Use the saved private planner file. A worksheet download, learner day or adult transfer JSON cannot replace it. The planner normally uses `~/.local/share/flask-and-lamp/parent/`. Preserve the entire directory under encryption, including `plan.json`, all numbered and unnumbered schedule and filter approvals, the router directory, host pins, paired keys and DNS links. Keep the surrounding server configuration, credentials and recovery material separately protected. Do not put copies, exports or private output in Git or issue attachments.

On Linux, set `RECOVERY_DIR` to an existing private directory on encrypted storage outside the checkout. Use the same account as the planner. The following makes a **plaintext working copy on that storage**. Use only while writes are stopped. Preserve file owners, modes and hard links. A combined approval can have two names for one key.

```sh
set -eu
umask 077
: "${RECOVERY_DIR:?Choose private encrypted storage first}"
snapshot=$(mktemp -d "$RECOVERY_DIR/planner.XXXXXXXX")
cp -a "$HOME/.local/share/flask-and-lamp/parent" "$snapshot/frozen"
cp -a "$snapshot/frozen" "$snapshot/rehearsal"
python3 -B parent/upgrade.py --same-as "$snapshot/frozen/plan.json" "$snapshot/rehearsal/plan.json"
```

Run the last command from **each trusted version** that includes this helper. Each run checks that version’s planner reader against the same practice copy. If either version lacks the helper, check the copy with that release’s own reader in isolation. Do not switch if the proposed version cannot read it.

Retain the frozen copy unchanged. Record its location privately. Make an independent, tested recovery backup of it. The check opens only explicitly supplied files. It rejects unreadable, non-owner or group/world-accessible files, final symlinks, ambiguous JSON, files over 8 MiB and plans rejected by this checkout’s validator. A stored plan may include escaped characters. The 1 MiB request limit still applies to edits. Use `python3 -B parent/plan_backup.py check --plan "$snapshot/frozen/plan.json"` to test the separate compact JSON limit for backups. A fresh installation may have no plan yet. Confirm the expected location before treating a missing file as a new installation.

| Exit | Meaning and decision |
| --- | --- |
| 0 | Current validation passed, as did any requested comparisons. Verify the intended release separately. |
| 1 | File or format check failed. Preserve the input and investigate on a separate copy. |
| 2 | Command usage error. Check `--help`. |
| 3 | `--previous` found Office records, teaching periods, evidence links, paperwork preferences or collection metadata. Keep the current reader or recover its predecessor’s matching snapshot. |
| 4 | `--same-as` found different plan bytes. Save both versions and account for every change before proceeding. |

The helper reports no plan values. The `--previous` flag screens for older planner formats. It can flag Office records even though RC6 supports them. It does not check the separate dated checklist. Test the intended reader on a copy. If `--same-as` also fails, the byte difference is reported first. It does not authenticate the backup or compare other files. Compare those separately. Never assume that a restored key or approval is still authorised.

### Check for work saved after the backup

Before switching versions, stop all writers again. Compare the saved planner at cutover with the private copy frozen for the rehearsal. Use the same account and keep both files on protected storage.

```sh
python3 -B parent/upgrade.py --same-as "$snapshot/frozen/plan.json" \
  "$HOME/.local/share/flask-and-lamp/parent/plan.json"
```

If the files differ, keep both. Preserve newer work, make a [fresh backup and private receipt](recovery.md#make-the-three-copies), then rehearse that set. Use the current frozen file with `--same-as` during verification and staging. A matching plan says nothing about later classroom scores, device approvals, separate drafts or evidence. Check those against the latest records before switching.

## Verify on the copy, then decide

1. Use the candidate in a disposable account or isolated machine with a copy of the state at that account’s normal planner location. Keep production writers stopped for the cutover. Never start two renewal workers for one device.
2. Before editing, compare both learners, the sample result and the teaching week. Reopen the planner and repeat the byte comparison against the frozen plan. On a disposable copy only, start a new year for one profile. Check the earlier goals, unreturned work and scores, the current year and the unaffected profile after a restart.
3. Check that the plan is valid and the previous-reader guard returns **3** on the changed copy. Compare device assignments, approval files, host pins and key permissions privately. Verify that shared key names still refer to the same file within each copy and that disabled controls stay disabled.
4. After the checks pass, deploy the matched release together. Reopen fresh sessions. Check the classroom score and plan again before admitting edits. Resume only the services the owner previously enabled. Check the approval status of each device with the owner.

## If interrupted or reverting

Stop writers and preserve the failed directory separately. The planner writes and flushes a temporary file in the same directory, then replaces `plan.json`. After a process interruption, check the named file. Never promote a leftover temporary file. If the named file is missing or invalid, do not start a blank planner. If the plan differs from the frozen copy, determine what was committed and preserve the later work for reconciliation with the owner.

Restore into a **new destination**, keeping both the failed system and the frozen copy. For a return to the pre-period release, check a fresh restore while still running the candidate’s inspection tool. Use the same private storage and variables as [the earlier copy](#freeze-and-check-the-planner). If you opened another shell, set `RECOVERY_DIR` and `snapshot` again from your private notes. Stop on any error.

```sh
set -eu
umask 077
: "${RECOVERY_DIR:?Choose private encrypted storage first}"
: "${snapshot:?Locate the original frozen copy first}"
restore=$(mktemp -d "$RECOVERY_DIR/rollback.XXXXXXXX")
cp -a "$snapshot/frozen" "$restore/parent"
python3 -B parent/upgrade.py --previous --same-as "$snapshot/frozen/plan.json" "$restore/parent/plan.json"
```

Use the prior release only with the matching restored state. Check any changes to credentials or approvals since the snapshot. Keep revoked credentials revoked. Keep any disputed control disabled pending the owner’s decision. Verify the earlier planner’s result, both profiles, the classroom login and score on the isolated restore. Reconcile later edits explicitly before returning to service. A rollback of the planner alone cannot recover a classroom volume. Follow [classroom recovery](recovery.md) for a separate volume change.

## Reproduce with invented data

From the candidate checkout on Linux, run the disposable rehearsal. It needs Git, Python, GNU `cp` and at least 1 GiB free on the temporary storage drive. It creates a private temporary home and uses no network, signed apps or genuine credentials.

```sh
python3 -B tests/upgrade.py
```

To exercise the actual previous validator too, supply an absolute path to a **trusted** local pre-period checkout such as `dbe6a96130453fc372e14914fcf16b48079de8cf`. This executes Python from that checkout against invented plans.

```sh
python3 -B tests/upgrade.py --prior-checkout "$PRIOR_CHECKOUT"
```

The test compares two temporary Git repositories and checks that a wrong revision, local changes, a missing image pin or insufficient space stops the comparison without changing files. It then simulates a full disk on file flush and terminates a writer immediately before and after replacement. It checks the old or new plan on restart, the teaching week, a zero score versus an unreturned task, another learner’s result, unchanged approvals and key markers, and a clean recovery without overwriting the newer copy. It does not simulate power loss, validate real key material, migrate a classroom database or test a device installation. Those checks require separate evidence before release.
