# Backup and recovery

[All guides](README.md) · Family Preview RC2

**Choose what to protect.** For paper and the offline organiser, use the first section. For the [planner alone](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#encrypted-planner-snapshot), follow the planner backup instructions. If the classroom computer failed, keep every surviving copy and go to [recover on another computer](#recover-on-another-computer).

## Keep each learner’s work

1. Save paper work in a dated folder. Keep original photographs, scans and other files on protected storage. A note about where a file lives cannot replace it.
2. In `docs/evidence-review.html`, check **Current learner**. Finish adding or saving any draft. Open **Protect or reopen a backup with pictures**.
3. Enter a unique passphrase of at least 14 characters twice. Store it separately. There is no reset. Spaces at either end do not count towards the minimum. To keep pictures, tick **Include this learner’s attached pictures and descriptions**. The limit is 12 resized pictures and 16 MiB in total.
4. Choose **Save encrypted backup**. Find the downloaded `.lamp` file. It includes all saved entries for that learner, even outside the review dates. Keep a second copy away from the computer.
5. Leave the original tab open. In a fresh organiser tab, choose the file, enter the passphrase in the first box and select **Open as a separate learner**. Check a date, an observation and a picture. Repeat for each learner.

### Which file should I open?

| What you saved | How to use it |
| --- | --- |
| Encrypted `.lamp` backup | Reopen one learner’s work with the passphrase. Pictures are included only if you selected them. |
| Evidence JSON | Use **Save or reopen a private working file**. Anyone with the file can read private notes. Pictures and print choices are left out. |
| Review PDF | Open it in a PDF reader to check what you chose to share. It cannot restore the working record. |

Keep original files, standalone plans and private backups separately. Send only the reviewed copy.

## Back up a classroom and planner

These steps cover the default local HTTPS classroom on Podman and a separate private planner. A helper who knows Linux can follow the [full backup procedure](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/recovery.md#make-the-three-copies). Use the individual procedures there if you have only some of these parts.

- **Classroom** — Protect the accounts, lessons and results.
- **Certificates** — Protect the private keys that identify the classroom. Keep the original public `classroom.crt` separately.
- **Planner** — Protect the saved `plan.json` with the week, goals and earlier attempts.

The procedure makes **three encrypted copies**. Keep separate protected copies of the original login file, settings, phone pairing details, router configuration and offline files.

## Make and check the three copies

1. In the original Git folder, run `python3 -B classroom/family_restore.py check`. Match the displayed revision to your installation record. This only checks prerequisites. If you used a ZIP, keep the original folder and follow the ZIP advice in the full procedure.
2. Arrange a private backup drive and a trusted recovery key holder. Verify the full key fingerprint together. Store the secret key and passphrase away from the computer and the copies.
3. Save work and agree a time to stop the classroom and any programs that can edit the planner. Follow the full procedure through saving and restarting. Keep the four receipt lines together in a private file away from the backup drive. They identify the version and all three copies.
4. If a step fails, keep the last good set. Treat the new set as incomplete. After restarting the original classroom, use option **3** in `python3 classroom/start.py`. Check a known score and the saved week.

## Recover on another computer

Use a separate test computer with fictional records first. **Keep the original classroom off while its copy is running.** The copy has the same identity and may include signed-in sessions.

1. Follow [Stage on a replacement host](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/recovery.md#stage-on-a-replacement-host). Gather the matching software, receipt, public certificate, backups and recovery key. You may need internet to obtain the software. Do not run the new classroom installer.
2. Use a fresh, private destination. Keep it disconnected from household devices. Follow the [isolated comparison](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/recovery.md#isolated-comparison). Stop if the first-time setup screen appears or the certificate changes.
3. Compare actual work. Can the learner open a book? Can the parent see the same quiz score? Does the planner show a moved activity and both attempts? Can you reopen each learner’s file and find the original photo?
4. Record anything missing. Keep both copies protected. Stop the trial before returning to the original. Review passwords, saved sessions and device access before putting a replacement into use.

[Administrator guide](administrator.md) · [Troubleshooting](help.md)
