# Back up or move a classroom

**Installed from a desktop package?** Use the [RC9.1.1 recovery guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.1.1/docs/desktop-recovery.md) or [RC10.2 test build recovery guide](desktop-recovery.md). The terminal steps below cover separately managed installations. Everyone should [check separate files](#check-separate-files).

**Choose the task that matches your records.** Use fictional data for this preview. Follow the recovery guide from the version that made the backups. Earlier guides include [RC5](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc5/docs/recovery.md), [RC4](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc4/docs/recovery.md), [RC3](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/recovery.md) and [RC2](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/recovery.md). Commands can differ.

- **I use paper or offline tools.** [Find the parent rows](#where-are-our-records). Save a private copy. [Check separate files](#check-separate-files) and reopen them on another device. No server commands are needed.
- **I run the classroom and planner.** [Make three encrypted copies](#make-the-three-copies), then [check that each opens](#check-the-three-copies-before-restoring). Keep your separate files too.
- **I need to replace the computer.** [Stage a restore](#stage-on-a-replacement-host), then [compare actual records](#isolated-comparison). Never start a blank classroom to recover data.
- **I run only part of the system.** See [classroom only](#encrypted-podman-backups), [private certificates](classroom-https.md#recovery), [planner only](parent-planner.md#encrypted-planner-snapshot) or [existing Docker installations](#existing-docker-installations).

**HTTPS installations** · Back up [the certificate volume](classroom-https.md#recovery) separately from the classroom. Keep both offline during a backup. Use the original HTTPS Compose files when restarting. Base-only examples below are for isolated HTTP previews. Never serve an HTTP restore on the LAN.

## Where are our records?

Start on the computer that runs the classroom. Use option **5** in `python3 -B classroom/start.py` for a read-only check. If the classroom or internet is down, [try a paper lesson](start-here.html) while you recover. Save any work still in browser tabs before closing them.

The guide below covers the default local HTTPS installation, rootless Podman, one private planner and either a Git checkout or the [complete portable kit](portable-kit.md). It uses **three separate encrypted copies** plus the files the family keeps independently. If you use only paper and local files, follow the parent rows below. For a different configuration or one missing component, keep the other copies and use the individual procedures further down.

| Who checks | What to find | What to do and verify |
| --- | --- | --- |
| Host owner | Classroom volume, including account sessions, lessons and scores | Copy while stopped. On an isolated host open a book and compare a learner’s score with the coach view. |
| Host owner | Certificate volume with private signing keys | Copy while stopped. Keep the original public classroom certificate separately. Verify both HTTPS ports against it. Never give the signing keys to clients. |
| Planner owner | Saved `plan.json` with goals, attempts, private records, assignments, paperwork preferences and the week | Close all writers. Compare the two learners, including an earlier attempt and the changed date. Keep pairing keys, approvals and service configuration separately. |
| Parent | Unsaved tabs and standalone plans on each device | Save a fresh [planning copy](planning.md#keep-an-editable-copy-for-later) before closing the tab. `family-planning.json` is readable. It includes all visited formats, unticked answers and reminders. Check it in a fresh tab. A printed or PDF review covers only the selected material. |
| Parent | Encrypted subject drafts (`.lamp-plan`) | Keep the original download and passphrase apart. Open the copy in the [subject planner](victoria-plan.html). Check the answers against the correct learner. Keep Word edits and templates separately. Name and birth date fields and hidden answers stay out. Free text can still identify the learner. |
| Parent | Encrypted family portfolios (`.lamp-family`) | Save each learner’s draft separately. In a fresh [family portfolio](educator-demo.html) open **Save or reopen a private family draft** in **Record learning**. Compare the learner, location, answers and private notes. Opening replaces the current family answers and clears print selections. Save the educator lesson separately. |
| Parent | Encrypted application and progress drafts (`.lamp-state`) | Keep a separate file for each learner and location. Save open work first. Use a fresh [worksheet](state-review.html) to check the saved location and both sets of answers. Opening replaces both drafts and clears reminders and print choices. Keep private reminders separately. |
| Parent | Protected evidence file (`.lamp`) for **each** learner | Save all entries for that learner, including private notes. Choose whether to include resized pictures. Reopen on a second device before resetting anything. Check learner, dates and pictures. Print choices should be clear. |
| Parent | Original photos, scans, work samples, purchased resources and referenced documents | Copy the originals separately. Open each from the second copy. A reference, thumbnail or file name cannot replace it. |
| Parent | Editable Office files (DOCX, XLSX, PPTX) | Protect the original and every attempt separately. Include each in the private file receipt. A planner fingerprint cannot restore a file. [Check each version](#check-office-files). |
| Host owner | Login file, settings, signing keys and optional phone, router or service state | Protect independently following [the upgrade guide](upgrade.md). Review revoked access. Be ready to set up optional equipment again. |
| Recovery key holder | Independent recovery keys, passphrases and trusted receipts | Test access away from the original host. Keep each passphrase independently available. Losing a key or passphrase may make a copy unusable. Never include these in support messages. |

**The three encrypted copies exclude browser downloads.** Keep the pages that open them. Check each download before discarding an earlier copy. Use a separate passphrase for each protected file and keep it safe elsewhere. A recovery key for the three host copies cannot unlock a forgotten browser passphrase.

These readable files need private storage too. None can replace `plan.json`.

- `private-learning-records.json` can contain private evidence notes. It omits pictures.
- `adult-evidence.json` carries selected records for [transfer to the organiser](parent-planner.md#transfer-to-offline-evidence). It can identify a learner. Never send it as a report.
- `my-lamp-day.json` carries selected tasks for a child. It cannot restore the child’s check marks.

### Check separate files

Use [Check separate files](recovery-files.html) offline in a current browser. It helps spot a missing original, an older draft or two learners’ files with swapped names. It does not copy, encrypt or open the records for you.

1. **Before copying**, gather the saved files for this group in one private folder. Include protected evidence, drafts, the earlier plan and full original files. Choose **Make a receipt before copying** and select the group together. Use distinct file names. Choose **Prepare receipt**.
2. On private paper, write down the date and which file each number represents. Check the list against what you meant to protect. Choose **Download private receipt**. Confirm the download. Keep this text file independently of the original computer and backup drive. Anyone with a candidate file could check it against the receipt. Keep it private.
3. Copy the files separately to protected storage. Keep the names unchanged. Keep the page too. Choose **Clear this page** when finished. Keep the classroom’s four-line receipt separate.
4. On the replacement, open the same page, choose **Check copied files**, select the trusted receipt and select the whole copied group. Choose **Check files**. Check any missing or changed row numbers against your paper list. If you see extra files, check the group you selected. Never replace a failed receipt with one made from the copied files.
5. Reopen each copy and compare the work, dates and pictures yourself. A match confirms only the selected files’ names and contents at the time of the check. If you lack the original receipt, compare each item manually.

Use a separate receipt for each group of up to 100 non-empty files, 32 MiB each and 256 MiB in total. Check larger files separately. The receipt stores the file count and a SHA-256 checksum per file. Each checksum covers the file name in UTF-8, a zero byte and the original bytes. It omits folder paths, dates and readable file names.

### Check Office files

On the isolated copy, check each learner and attempt against your private list. Reopen each file in the original desktop app without saving. Check the actual text, charts or slides.

For a saved fingerprint, choose the learner in the desktop planner. Under **Review saved work**, find the attempt and choose **Edit record**. Select the file under **Check a copy against the saved version (up to 16 MiB)**. Look for **This copy matches the saved version.** Choose **Clear form** when done. For a reference alone, use the separate receipt and check the contents yourself.

A missing file or **Different version** means recovery is incomplete. Keep older copies. Look for the right version on another protected drive before switching computers.

### Check backup dates

Keep a private dated checklist, on paper if preferred. Record where each copy lives, the last successful check, who checked it and the next action. For a parent summary without locations or names, optionally maintain a private text file outside the project with mode 0600. Use one row per item with its last successful check date in UTC, or `partial`, `missing`, `unknown` or `unused`. Use the oldest check across learners. Use `unused` only when no one uses that file type.

Use `office partial` if only some editable versions came back. Missing rows for `subjects`, `worksheets`, `portfolios` or `office` show as unknown. RC6 and earlier reject the new `office` row. Keep the older list separately if you still use those versions. Here is an example with fictional dates.

```text
classroom 2026-05-04
planner 2026-05-04
plans 2026-05-04
subjects unused
worksheets partial
portfolios unknown
evidence partial
originals missing
office partial
tls 2026-05-04
settings unknown
controls unused
keys 2026-05-03
restore 2026-04-11
```

```sh
python3 -B classroom/family_status.py --backups "$BACKUP_DIR" --notes "$NOTES" --required-gib 8
```

Set `BACKUP_DIR` to your private archive folder and `NOTES` to that checklist. Omit the whole `--notes` option if using paper. For removable media also supply `--mount "$DRIVE"` with the exact mount point. An existing folder by itself cannot prove the intended disk is connected. The defaults are `~/private-backups`, an eight-day freshness window (`--max-age-days`), planner port 8765 (`--planner-port`) and a 1 GiB low-space warning. Choose your own target. Home space can differ from container storage. The [preflight](first-run.md) checks Podman capacity separately.

The check reads local file dates and, for scheduled classroom copies, checks the local receipt and digest. It cannot open offline files or see browser trust. The optional checklist reports only what a parent recorded. A date alone cannot prove a working restore. A stopped on-demand planner or a custom address can appear unavailable. Follow [Return or recover](first-run.md#return-or-recover) before starting anything. The report never changes trust or starts a service.

### Check the three files against a receipt

Recent dates can come from different backups. Before an update, check the three encrypted files together. Leave the classroom running. You do not need the secret key.

Set `BACKUP_DIR` to the private backup folder. Set `RECEIPT` to the original [four-line family receipt](#make-the-three-copies) kept separately. Only your account should have access. Add `--mount "$DRIVE"` for a removable backup drive.

```sh
python3 -B classroom/family_status.py --backups "$BACKUP_DIR" --receipt "$RECEIPT"
```

- Look for **Classroom matches**, **Certificate matches** and **Planner matches**. Reading large files can take time.
- If a file fails, keep all copies. Check the drive, permissions and receipt. Never make a replacement receipt from suspect files.
- If a newer file appears or a date looks wrong, check which work each copy contains. A scheduled backup can add a classroom file without updating the other two. Keep the sets separate.

With `--receipt`, exit code 1 means the set needs attention, including files outside the age window. Exit code 0 covers only the file checks. The report cannot confirm the software revision, recovery key or latest work. [Open the three copies](#check-the-three-copies-before-restoring) and [check separate files](#check-separate-files) before relying on them.

## Prepare a private comparison sheet

Before copying, write down what you expect to recover. Use the [fictional before-and-after sheet](recovery-check.md) for a rehearsal. Keep your own list private, outside Git and away from the host and backup drive. Save a separate copy of the original week before moving an activity. The working week only shows the latest plan.

## Make the three copies

**Before scheduling downtime**, run `python3 -B classroom/family_restore.py check` in the original Git checkout or the complete portable kit. Compare the displayed revision with your installation notes. This reads the revision and checks that GnuPG is installed. For Git, verify the checkout is unchanged separately with `git status --short`. For a kit, the command checks the files and both image archives against the local manifest. It does not test your recovery key or create a copy.

**Portable kit.** Before running any code, compare the whole ZIP against the checksum you obtained independently from the trusted builder. Keep the same trusted ZIP for recovery. The manifest alone cannot identify the publisher. Also [check the extracted folder against the trusted ZIP](portable-kit.md#helper--check-the-copy-before-anyone-opens-it). Keep the kit unchanged. If a check fails, keep your records, stop and verify a fresh extraction in a separate folder. Do not start another classroom.

If you started from an ordinary source ZIP, keep that folder and the running installation intact. Do not initialise a new repository or substitute a different revision. Have a helper identify the exact original version and compare it with a separate trusted Git checkout. If unsure, use the individual backup procedures for the [classroom](#encrypted-podman-backups), [certificate volume](classroom-https.md#recovery) and [planner](parent-planner.md#encrypted-planner-snapshot).

1. Use the same host account. Keep the [recovery key](#encrypted-podman-backups) and its passphrase off the backup host. Independently verify the full public fingerprint with the key holder. Secure a second copy of the original **public** `classroom.crt` and note the source revision and image versions. Keep a known good older set.
2. Set `BACKUP_DIR` to an existing private folder (mode 0700) outside Git on mounted storage and `RECOVERY_FINGERPRINT` to that public fingerprint. The destination must support private Linux permissions and hard links. Allow enough space for all copies, growth and previous versions. The example stops below 8 GiB free. Choose your own threshold after checking the actual size.
3. Before arranging downtime, save the current plan and run `python3 -B parent/plan_backup.py check`. This checks the saved planner’s permissions and format. It also checks the 1 MiB limit for compact JSON, which the upgrade reader alone cannot verify. If you keep the file elsewhere, add `--plan "$PLAN"` to both the check and save commands. Relative paths start from the directory where you run the command. Choose the original file directly. A shortcut or symbolic link will fail the check. If you have no planner, use the individual [classroom](#encrypted-podman-backups) and [certificate](classroom-https.md#recovery) instructions.
4. Set `RECEIPT` to a **new file name** on separate trusted storage. Use an existing private folder (mode 0700) outside Git and outside the backup folder. This drive also needs hard links. Check both locations before taking the classroom offline.

**Removable drives.** Add the same options to both the **check** and **save** commands below. Use the exact mount point shown by Linux for each drive. Omit the option for a local folder.

- For the backups, add `--mount "$DRIVE"`.
- For the receipt, add `--receipt-mount "$RECEIPT_DRIVE"`.

```sh
python3 -B classroom/family_restore.py check --backup-dir "$BACKUP_DIR" \
  --write-receipt "$RECEIPT" --required-gib 8
```

The check writes nothing. If a drive is missing or the folder is on a different filesystem, reconnect the intended drive and check the paths. If space is low, use a larger drive. Keep the classroom running until the check passes.

The example checks for 8 GiB free on the backup drive and 4 KiB for the receipt. The helper cannot estimate how large your copies will be or reserve space. Check both drives are writable and physically separate. A mount point cannot identify which disk you connected, prove a receipt is genuine or guarantee recovery.

5. Agree downtime. Sign out, stop [planner writers](upgrade.md#before-the-outage) and keep the whole project stopped until copying ends. Do not allow edits or automatic restarts. For the default project, run the stop command, check that it succeeded, then run the save command.

```sh
podman-compose -p flask-and-lamp -f compose.yaml -f compose.https.yaml stop
python3 -B classroom/family_restore.py save "$BACKUP_DIR" "$RECOVERY_FINGERPRINT" \
  --write-receipt "$RECEIPT" --required-gib 8
```

Check the fingerprint before typing **SAVE**. Enter cancels. Before the first export the guide checks the saved planner, confirms both volumes exist and are stopped, and checks the backup folder, requested mount and free space again. The helper rechecks both locations between copies and before issuing the receipt. Keep the drives connected and the source files unchanged throughout copying. An interruption can still leave partial copies.

**Private receipt saved** means the helper wrote a new owner-only file (mode 0600) after reading back all three encrypted files and checking their checksums. It does not replace an existing receipt. Keep the receipt, public certificate and recovery key away from the backup drive. [Open the three copies with the recovery key](#check-the-three-copies-before-restoring) before relying on them.

**Interrupted or changed during backup?** Keep older sets. Treat the current attempt as incomplete. The helper checks for a changed planner file and checks that services are still stopped before issuing a receipt. It can miss a brief restart between checks. If any service ran or anyone edited records during copying, repeat the full backup even if a receipt was written. Check the drive, space, key and service state. Retry the full set during another outage with a fresh receipt name.

**Manual option.** Omit both location flags from the check and omit `--write-receipt` from the save command. Keep the output private. After success, copy exactly four lines to a private text file (mode 0600) away from the backups. Start with `revision`, followed by the classroom, TLS and planner checksum lines in that order. Leave out the prompts and reminders.

After the attempt, restart the original project with `timeout 180s podman-compose -p flask-and-lamp -f compose.yaml -f compose.https.yaml start --wait`. If the command fails or times out, keep the original volumes and certificate and stop. After a successful start, run `python3 -B classroom/start.py --check` and check the original certificate and a known result. A blank installation uses its own administrator login. Restore only previously enabled writers. Arrange a separate outage before rehearsing a restore.

## Check the three copies before restoring

Ask the recovery key holder to do this on a separate trusted Linux computer with Python 3.10 or newer, OpenSSL and GnuPG, plus Git for a source checkout. Keep the secret key off the original host. Use the exact trusted checkout or verified kit recorded on the receipt. This check can run offline without Podman.

- Use absolute paths. Set `BACKUP_DIR` to the private folder holding all three encrypted files, `RECEIPT` to your independent four-line record and `PUBLIC_ROOT` to the original public certificate. Use ordinary files. This account must own the archives and receipt with mode 0600. For removable storage add `--mount "$DRIVE"` to both verify and stage.
- Set `WORK` to an empty folder only you can access (mode 0700), on encrypted storage outside Git. Temporary files contain readable records. Allow room for both uncompressed volumes and a database copy. Replace 8 with your free-space requirement in GiB.
- If you have a separate frozen copy of the saved plan, add `--same-as "$PLAN"` to compare it byte for byte. Use the private file from the same point in time. Even a formatting change will count as a difference.

```sh
python3 -B classroom/family_restore.py verify "$BACKUP_DIR" \
  --work "$WORK" --receipt "$RECEIPT" --root "$PUBLIC_ROOT" --required-gib 8
```

Type **CHECK** to continue or press Enter to cancel. The check opens all three copies, checks the classroom database, compares the public issuer and validates the planner. It creates no volumes and saves no readable planner. A difference or failure means you should keep both versions, check the dates, keys and files privately and resolve the problem before updating or relying on the set. Keep the work folder protected if interrupted.

A pass alone cannot confirm the latest lesson, prove that HTTPS works or check the separate evidence and originals. Continue with a rehearsal and the [comparison sheet](recovery-check.md).

## Stage on a replacement host

Use an isolated account and machine. [Check the three copies](#check-the-three-copies-before-restoring) first. Prepare the [prerequisites](first-run.md) and GnuPG in advance. Download missing tools while online or transfer them from trusted media. Match the exact revision on your receipt.

- **Source checkout.** Obtain Git, the unchanged checkout and the pinned container images. Check for local changes with `git status --short`.
- **Portable installation.** Use the independently checked kit on matching hardware. Verify and load the images as described in the [kit guide](portable-kit.md). This path does not need Git.

Do not run the starter installer. Keep the original server off, disconnect the replacement from other devices and disable remote access and workers. A restored classroom carries its original identity and sessions.

Have the recovery key holder test access to the secret key on this machine. Set `BACKUP_DIR` to the private archive folder, `RECEIPT` to the independent receipt file and `PUBLIC_ROOT` to the original public certificate. Use an empty owner-only `WORK` directory on encrypted storage outside Git with support for hard links. Allow room there for both uncompressed volume archives, a database copy and the plaintext planner, plus room on Podman storage for restored volumes. If both share a disk, allow the combined amount. Set `--required-gib` accordingly. Protect temporary and container storage throughout.

Choose an unused project name, such as `lamptrial`, and use it consistently below. The default project name is refused.

```sh
python3 -B classroom/family_restore.py stage "$BACKUP_DIR" --project lamptrial \
  --work "$WORK" --receipt "$RECEIPT" --root "$PUBLIC_ROOT" --required-gib 8
```

If you used a frozen plan for verification, add `--same-as "$PLAN"` to the **stage** command too. Use the same private file on protected storage. The earlier check is not remembered. If the file is missing, unreadable or different, staging stops before saving a readable planner or creating either volume. Without this option, check the latest changes against your separate records before switching.

Check both new volume names and the empty work folder before typing the project name to confirm. Enter cancels. The helper checks the checkout revision, independent receipts, keys, database, original issuer and planner format. It stages two new volumes and `$WORK/planner/plan.json`. It never starts a second server or replaces an existing volume. If an import stops, the readable planner may already be in the workspace. A failed certificate import can also leave the classroom volume in place. Do not start that project. Keep partial copies isolated and protected. Check the original backups again and retry with a fresh workspace and project name. For missing or changed trust material, stop and follow [certificate recovery](classroom-https.md#recovery). Never bypass a browser warning.

## Isolated comparison

Use only the new project name. Keep the machine disconnected. Run one command at a time. The first starts a duplicate on loopback. Stop if the original is live, the ports are in use or the target name is uncertain.

```sh
PORTAL_IP=127.0.0.1 podman-compose -p lamptrial -f compose.yaml -f compose.https.yaml up -d --wait --wait-timeout 180
PORTAL_SCHEME=https PORTAL_IP=localhost CURL_CA_BUNDLE="$PUBLIC_ROOT" sh tests/smoke.sh
python3 -B parent/upgrade.py "$WORK/planner/plan.json"
```

Stop on any failed check, a browser warning or an unexpected first-time setup page.

1. On the replacement computer, create a fresh [School profile](first-run.md#trust-this-classroom). Leave the old browser profile and its trust database behind. Import the saved public certificate only after matching its entire fingerprint with your original record.
2. Sign in as the fictional learner and open a completed lesson and book. Sign out, then check the saved score as the coach.
3. Use [the planner rehearsal](upgrade.md#verify-on-the-copy-then-decide) with a copy in a clean, separate account. Reopen offline files and originals separately. [Check each Office attempt](#check-office-files). Compare each item with your private list. In the downloaded folder, open [the offline checklist](recovery-check.html) to mark and print the results. The page forgets them when you leave. Stop if anything is missing, different or unchecked.

Alternatively, use the terminal checklist. It takes yes or no answers only.

```sh
python3 -B classroom/family_restore.py compare
```

Enter `y` only after checking each item yourself against the separate list. Press Enter for anything missing, out of date or unchecked. Write down outstanding items before closing the terminal. An interrupted checklist leaves the remaining checks unconfirmed. The tool saves no answers. A successful startup or a complete checklist alone does not establish recovery. Sign out and stop the trial with `podman-compose -p lamptrial -f compose.yaml -f compose.https.yaml down`. Confirm it is stopped before returning to the original. Protect all staged volumes, plaintext files and credentials. Retire only the identified disposable copies after the original or replacement has been checked. Never use a blanket volume removal command.

Switching to replacement hardware is a separate owner decision. Review existing sessions, passwords, old pairings, trust and revocations. Retain the earlier system offline, use one identity at a time and recheck the sign-in, actual records and linked originals before resuming edits. For reversal, stop the replacement first and account for any new edits before resuming the old host.

### Rehearse with fictional records

Run `python3 -B tests/family_status.py` for the read-only checks and `python3 -B tests/family_restore.py` for an isolated Podman and GnuPG rehearsal. The latter uses a fictional database and test certificate material.

For an optional full rehearsal, run `python3 -B tests/family_https_restore.py` on a supported Linux test host with Podman Compose, the pinned images, Git, GnuPG, OpenSSL, NSS `certutil` and Playwright Chromium. Reserve ports 8080 and 8081 on 127.0.0.43.

The test downloads the starter books for a disposable classroom. It uses a temporary browser profile, records a fictional learner result and checks the recovered coach view with the original certificate and an isolated Kolibri network. It compares the saved classroom identity before and after setup, a status check, restart and recovery. Keep the identity private.

This rehearsal uses a fresh project on the same host. It cannot establish whether an older classroom will synchronise with other devices. An independent parent and replacement hardware still need their own trials.

## What to keep

Use the [full inventory](#where-are-our-records). For an individual backup, record the filename, SHA-256 checksum, verified key fingerprint, volume, date and software revision independently of the server and backup. Have the key holder decrypt a rehearsal copy before retiring any older key.

A classroom archive carries its identity and sessions. Keep restored copies isolated. The procedures below cover **individual components**. A classroom-only copy excludes the certificate volume, private planner, separate downloads and account file.

## Encrypted Podman backups

Use the same rootless Podman account. Arrange an outage for the entire export. The helper checks container state before and after copying. It cannot lock out other operators, so avoid starting containers, mounting the volume or running updates during the backup. It never stops or starts services. Check the exact volume with `podman volume ls`. For the default local HTTPS deployment, sign everyone out and run `podman-compose -f compose.yaml -f compose.https.yaml stop`. For other deployments use the original project and file list.

1. Keep a working GnuPG recovery key and its passphrase independently of this server. Import only its public key here. Verify the full fingerprint on the recovery machine and compare it with `gpg --fingerprint` here. Encryption uses the supplied full fingerprint directly. A wrong recipient may make recovery impossible.
2. Set `RECOVERY_FINGERPRINT` to that fingerprint without spaces. Use a private directory outside Git on storage you control. Check that any removable drive is mounted first.
3. Run the following commands from the project. Copy the printed SHA-256 and filename to an independent trusted record. Protect this record against alteration. A checksum supplied alongside an untrusted archive cannot establish its origin.

```sh
python3 -B classroom/backup.py backup flask-and-lamp_classroom "$HOME/private-backups" "$RECOVERY_FINGERPRINT"
```

For HTTPS, [save the matching certificate volume](classroom-https.md#recovery) while the project is still stopped. The timer below covers the classroom volume only. For the default local HTTPS installation, restart the same containers, wait for readiness and check both ports.

```sh
timeout 180s podman-compose -f compose.yaml -f compose.https.yaml start --wait &&
PORTAL_SCHEME=https PORTAL_IP=localhost CURL_CA_BUNDLE="$HOME/.local/share/flask-and-lamp/classroom.crt" sh tests/smoke.sh
```

If backup fails, check free space, the public key and the outage window. Restart the original classroom before troubleshooting further. Never count a partial file as a backup. Test one recovery before relying on the schedule. Keep an encrypted copy off the server. Keep multiple generations until a replacement has been restored and checked. Review old copies against the family's deletion commitments. The tool never automatically deletes archives.

### Schedule during an existing outage

The optional [user service](../classroom/lamp-backup.service), [timer](../classroom/lamp-backup.timer) and [failure notice](../classroom/lamp-backup-failed.service) assume the classroom is already stopped on Sunday at 03:00 local time and the user service manager is running. Change the window to suit the household. A running classroom causes a failed job. No outage or restart is automated. Place all three files in `~/.config/systemd/user/`. Set the following in a private `~/.config/flask-and-lamp/backup.env`, substituting absolute paths and verified values.

```ini
BACKUP_TOOL=/absolute/path/to/classroom/backup.py
CLASSROOM_VOLUME=flask-and-lamp_classroom
BACKUP_DIRECTORY=/absolute/path/to/private-backups
RECOVERY_FINGERPRINT=replace-with-full-fingerprint
```

1. Complete a manual backup and restore first. Scheduled runs require an existing private destination. For a removable disk use a dedicated subdirectory that exists only on that disk. A missing directory stops the job. Check the mount separately.
2. When ready to install, run `systemctl --user daemon-reload`. During an approved outage, try `systemctl --user start lamp-backup.service` once, then restart the classroom as above. Keep any logs private.
3. Enable with `systemctl --user enable --now lamp-backup.timer`. Check the next run with `systemctl --user list-timers lamp-backup.timer`. Disable with `systemctl --user disable --now lamp-backup.timer`. A missed window is not automatically replayed.
4. After each window, check `systemctl --user status lamp-backup.service` and run the command below. Save the printed receipt independently. Replace the sample path and age with your own settings.

```sh
python3 -B classroom/backup.py status flask-and-lamp_classroom "$HOME/private-backups" --max-age-days 8
```

**If the service fails**, systemd starts the local failure notice. It writes a generic journal message and attempts a desktop notification when `notify-send` and a notification session are available. A headless or powered-off machine may show no alert. No email or remote message is sent. Check the exit status yourself, including after a missed window. Use `journalctl --user -u lamp-backup.service -u lamp-backup-failed.service` privately.

The helper marks a scheduled attempt pending before exporting. It replaces the last successful receipt only after publishing the encrypted archive. State lives in `$XDG_STATE_HOME/flask-and-lamp/backups` or `~/.local/state/flask-and-lamp/backups`. Keep it on the server separately from removable storage. The status check fails on an unfinished attempt, missing or stale receipt, missing file or digest mismatch. A failure before the helper starts, such as an unreadable environment file, appears in systemd instead. Status checks do not decrypt or prove recoverability.

After failure, check the classroom is available again. Verify service state, the last completed receipt, storage, free space and the recovery public key. Arrange a fresh outage and repeat the service run. Never clear a warning by editing the receipt or pending file. Avoid concurrent jobs and retention changes during a backup.

### Rehearse the timer without a household installation

For an operator using a disposable Linux test environment, [the timer rehearsal](../tests/backup_timer.py) runs with rootless Podman. It needs a trusted, compatible Fedora image already present locally and a Fedora host with systemd, Python 3 with `dbus_next`, D-Bus, GnuPG and `notify-send`. Run from the project folder as an ordinary user.

```sh
/usr/bin/python3 tests/backup_timer.py
```

The default image is `registry.fedoraproject.org/fedora:latest`. To select a trusted local build, pass `--image` and its identifier. The test disables pulls and networking. It mounts the host’s `/usr` read-only and uses a private writable test folder. Container label separation is disabled for this disposable container only. The household home, service manager and notification bus are not mounted. No timers are installed on the host.

The test checks the Sunday schedule, then shortens four calendar windows in a temporary copy. A separate systemd manager runs the real units. A simulated volume supplies fictional SQLite data. Check for an encrypted success, one private critical notification on a busy classroom, a missed window without catch-up, then a verified new copy with the previous one retained. A missing environment file should trigger a second notification even though the old receipt still passes. This is why the service result and receipt both matter.

The private receiver confirms delivery by `notify-send`. A visible desktop alert, a logged-out user session and a real scheduled outage need separate checks. For actual disposable Podman volumes, wrong keys, retention safeguards and restore, use [the backup tests](../tests/backup.py).

### Review freshness and recoverability

Keep each classroom in a separate archive directory. To flag a missed weekly backup and review the latest four copies, run the following on the server. Pick the count and interval for your actual schedule.

```sh
python3 -B classroom/backup.py history "$HOME/private-backups" --keep 4 --max-age-days 8
```

This read-only check returns a failure if there is no recent file, a future date or an empty archive. It ignores symlinks and unrelated filenames. Filename dates cannot prove integrity. A retention review is a reminder to check older copies. No files are deleted. Keep a known-good recovery copy until a newer generation has passed an isolated restore.

On a separate recovery machine with the private key and sufficient protected temporary storage, set `ARCHIVE` and `SHA256` using your independent record. The following checks the encrypted file, decryption, archive paths and device identity entry without creating a Podman volume. It requires a nonempty main SQLite database with tables and runs SQLite’s integrity check on that file. It does not replay transaction journals, inspect every auxiliary database or validate individual scores. Like restore, it stages a plaintext archive and a separate main database copy under the temporary directory. Set `TMPDIR` to a writable, private encrypted filesystem with space for both. If that directory is missing, the check stops. Follow with an actual login and report check on a restored copy.

```sh
python3 -B classroom/backup.py verify "$ARCHIVE" "$SHA256"
```

### Retire one older generation

The timer never deletes archives. Agree how many generations to keep and how long to retain copies. Before retiring anything, verify that a **newer** copy in the retained set has actually been restored and the known record matches. Keep a second independent recovery copy. Use the trusted receipts for both files. The tool checks their digests but cannot establish that a person inspected the restored classroom.

Set `OLD_ARCHIVE` to the full path of one candidate, `OLD_SHA256` to its checksum, `RESTORED_NAME` to the newer filename alone and `RESTORED_SHA256` to that newer checksum. Both archives must be in the same private classroom directory. Preview first.

```sh
python3 -B classroom/backup.py retire "$OLD_ARCHIVE" "$OLD_SHA256" --keep 4 \
  --restored "$RESTORED_NAME" "$RESTORED_SHA256"
```

Only the named file outside the latest four can be retired. Adjust the count to your policy. Once the owner has reviewed the preview and confirmed the independent copy, repeat the same command with `--delete` at the end to unlink that one file. Review history again. The tool leaves off-site copies, snapshots and receipts untouched. Address these separately under the retention policy.

### Restore a trusted copy

The example below checks a single classroom archive in a **disposable HTTP preview with fictional accounts**. For HTTPS keep the matching certificate volume and original public certificate. If you have a three-copy set, use [the guided restore](#stage-on-a-replacement-host) instead. Stop the original, isolate the target and stop on any command failure. Never sign in over HTTP on the network.

On an isolated recovery machine, prepare an empty destination, the private key and a private encrypted temporary filesystem with room for the uncompressed archive. Set `TMPDIR` to that filesystem. Allow temporary space for the plaintext archive and a separate main database copy. Set `ARCHIVE` to the encrypted file path and `SHA256` from your independent record. Use a fresh project name. The helper checks the digest, GPG result, archive paths and presence of the database and identity before creating a volume. If import fails, quarantine that volume. Start again under a new name.

```sh
python3 -B classroom/backup.py restore rehearsal_classroom "$ARCHIVE" "$SHA256"
PORTAL_IP=127.0.0.1 podman-compose -p rehearsal -f compose.yaml up -d --wait --wait-timeout 180
sh tests/smoke.sh
```

Check the existing login, book, assignment and saved score. Keep the duplicate offline from other classrooms. Sign out, then use `podman-compose -p rehearsal -f compose.yaml down` to stop it. The classroom backup excludes the planner, accounts file, local HTTPS credentials, signing keys, router configuration and phone credentials. Save required server configuration and keys separately under encryption. Revoke obsolete pairings before using restored rules.

## Manual Podman export

Use this example only for a disposable, base-only HTTP preview. For HTTPS follow [the encrypted procedure](#encrypted-podman-backups). Keep the trial away from other devices.

Use the same Linux account that runs the server. Sign everyone out, note a lesson title and a report result, and plan for a short outage. The full volume contains accounts, sessions, progress, books and device identity. The archive is unencrypted, so store it privately outside Git and keep an encrypted copy off the server. Keep the original stopped while the restored device is active.

Run these commands from the project directory in one shell, stopping on any error. The default project uses `flask-and-lamp_classroom`. If you changed the project name, check the volume with `podman volume ls` and substitute the correct name.

```sh
umask 077
backup_dir=$(mktemp -d "$HOME/classroom-backup.XXXXXXXX")
printf '%s\n' "$backup_dir"
podman-compose stop
podman volume export flask-and-lamp_classroom > "$backup_dir/classroom.tar"
tar -tf "$backup_dir/classroom.tar" | grep -E '(^|/)(db.sqlite3|\.node_id)$'
```

Confirm both files are listed. For a backup only, resume with `timeout 180s podman-compose start --wait`. To rehearse a restore, leave the original stopped. Choose a fresh project name for each trial. [Podman import](https://docs.podman.io/en/latest/markdown/podman-volume-import.1.html) merges contents, so the commands below import only if creation of a new volume succeeds.

```sh
trial=lamp-rehearsal
if podman volume create "${trial}_classroom"; then
  podman volume import "${trial}_classroom" "$backup_dir/classroom.tar"
fi
```

After a successful import, start the trial on loopback. Use a checkout without LAN overrides for this rehearsal.

```sh
PORTAL_IP=127.0.0.1 podman-compose -p "$trial" -f compose.yaml up -d --wait --wait-timeout 180
PORTAL_IP=127.0.0.1 sh tests/smoke.sh
```

Expect sign-in. If you see initial setup, stop and check the selected volume. Verify the book and report with the existing logins. Stop the trial with `podman-compose -p "$trial" -f compose.yaml down` before restarting the original. Keep the trial volume until you have checked the original.

## Move from Docker to Podman

Use the Docker backup procedure below through step 1. Keep Docker stopped. On the Podman host, use the same pinned project version and an unused volume. From the shell containing the backup path, run the following.

```sh
gzip -dc "$backup_dir/classroom.tgz" > "$backup_dir/classroom.tar"
if podman volume create flask-and-lamp_classroom; then
  podman volume import flask-and-lamp_classroom "$backup_dir/classroom.tar"
fi
```

Continue only after all commands succeed. If the volume already exists, investigate it before proceeding. For HTTPS restore the matching certificate volume before startup and use `podman-compose -f compose.yaml -f compose.https.yaml up -d --wait --wait-timeout 180`. Keep any previous LAN override before the HTTPS file. The tested provider ignored `COMPOSE_FILE` inside `.env` when selecting files.

Check the address, sign-in, book, learner progress and coach report before resuming use. Do not run the starter installer on a restore. To roll back before making new changes, stop the Podman project, then restart the original Docker project. Keep the original volume and backup. Any later edits made under Podman will exist only in the new volume.

The initial password file lives outside the volume in `~/.local/share/flask-and-lamp/accounts.json`. When changing hosts, transfer that file privately if needed and check local network settings separately.

## Existing Docker installations

Use fictional accounts on one computer. Start in the project folder with Docker Compose and a working classroom. Make a visible lesson, complete it and check the coach report first. Write down the expected resource title and completion count. Allow time for an outage. No one should use the classroom during this exercise.

Kolibri stores the library, progress, accounts and device identity together. This exercise uses a [full Docker volume archive](https://docs.docker.com/engine/storage/volumes/#back-up-restore-or-migrate-data-volumes). It also copies existing sessions. Sign out first. The archive is **unencrypted**. Keep it outside the repository on private, protected storage. This same-machine exercise cannot protect against loss of the computer.

## 1. Stop and copy

Use one shell for all steps. If you normally supply a project name or Compose file, use the same settings for the original. Confirm that `docker compose ps` shows your expected services. If a command fails, stop and investigate before continuing.

```sh
docker compose ps
umask 077
backup_dir=$(mktemp -d "$HOME/classroom-backup.XXXXXXXX")
printf '%s\n' "$backup_dir"
docker compose stop
docker compose run --rm --no-deps -T --entrypoint sh kolibri -ec '
  test -s /kolibri/.node_id
  test -s /kolibri/db.sqlite3
  tar -C /kolibri -czf - .
' > "$backup_dir/classroom.tgz"
tar -tzf "$backup_dir/classroom.tgz" > /dev/null
```

Record the printed directory privately. For HTTPS, save the matching [certificate volume](classroom-https.md#recovery) separately while stopped. The base-only trial below checks fictional classroom records over loopback HTTP. It cannot confirm HTTPS recovery. Keep the original stopped. The copied device identity must never be active on two servers at once.

## 2. Restore a trusted copy into an empty volume

Use a fresh project name. The example derives one from the random backup directory. The restore refuses a nonempty volume. The test configuration gives Kolibri an internal network. Caddy also has a network for the host's two loopback ports. The original server stays stopped.

```sh
trial="trial-$(basename "$backup_dir" | tr '[:upper:].' '[:lower:]-')"
cat > "$backup_dir/isolated.yaml" <<'YAML'
services:
  portal:
    networks: [default, local]
networks:
  default:
    internal: true
  local: {}
YAML
trial_compose() {
  PORTAL_IP=127.0.0.1 docker compose -p "$trial" -f compose.yaml -f "$backup_dir/isolated.yaml" "$@"
}
trial_compose run --rm --no-deps -T --entrypoint sh kolibri -ec '
  test -z "$(ls -A /kolibri)"
  tar -C /kolibri -xzf -
' < "$backup_dir/classroom.tgz"
trial_compose up -d --wait
sh tests/smoke.sh
```

Open a fresh browser profile. Sign in with the original fictional learner, reopen the lesson and confirm the book actually renders. Sign out. Sign in as the coach and compare the completion count. If you change anything during this drill, it stays in the trial only.

## 3. Stop the trial before restarting the original

```sh
trial_compose down
trial_compose ps
```

Only after confirming the trial is stopped, restart the original with its usual Compose settings. Wait for readiness. For a local HTTPS original, run the check below. For a base-only HTTP trial, use `sh tests/smoke.sh` instead.

```sh
docker compose start
# For HTTPS, use the saved classroom root and original hostname.
PORTAL_SCHEME=https PORTAL_IP=localhost CURL_CA_BUNDLE="$HOME/.local/share/flask-and-lamp/classroom.crt" sh tests/smoke.sh
```

Check the original report again. The trial volume remains separate so you can investigate a failed restore. Record its project name privately. Remove only the disposable trial data after checking its identity. Never remove the original volume.

The rehearsal covers a compatible restore on one host. Before using personal data, arrange protected transport, independently stored encrypted backups, key recovery and a replacement-host drill.
