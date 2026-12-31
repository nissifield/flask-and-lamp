# Protect the installed family classroom

**RC9.2 development build.** Use fictional records only. For a published version, [choose the matching guide](release-candidate.md). The desktop backup covers the family classroom, its HTTPS certificates and the saved planner. It leaves the fictional example alone.

Keep your original files, photos, Office attempts, downloaded evidence, separate plan drafts, settings and passwords safe on their own. See [Check separate files](recovery.md#check-separate-files).

## Make a backup

1. Save your work. Sign out and close family windows. Keep a copy of this installer and note its revision.
2. Connect two private drives. Use Linux storage that supports private file permissions and hard links. Choose **Back up** in Flask and Lamp.
3. Choose a folder on each drive outside the app, Downloads, Syncthing and Git. The first holds the encrypted records. The second holds the key, receipt and original public certificate. Use physically separate drives. The app can distinguish filesystems but cannot tell if they share a device.
4. Allow enough free space. Choose a unique recovery phrase of at least 16 characters and enter it twice. Record it privately away from both drives. **There is no reset for a lost phrase or key.**
5. Confirm **Back up**. The classroom pauses while the app makes the copies. If it was running, it should start again. Keep older backups.

The two new folders have matching times in UTC. Store the **Recovery key** drive away from the computer and the **Family backup** drive. Each backup has its own key. A displayed backup date does not prove you can restore it.

## Check the copies

Use a trusted computer with encrypted storage and the same installed revision. Choose the option for this computer.

- **Back up** if you already have a family classroom.
- **Restore my classroom** on a fresh computer.
- **Check backup** after an interrupted restore.

Select the dated **Family backup** and **Recovery key** folders together. Choose **Verify only**. Enter the phrase in the GnuPG prompt when asked. This opens the three files in private temporary storage without importing them. Compare separate files yourself.

For an RC9.1 or RC9.1.1 desktop backup, follow [Bring a backup from RC9.1 or RC9.1.1](desktop-install.md#bring-a-backup-from-rc91-or-rc911). Select the earlier backup option before each check and again before restoring.

## Restore on a fresh computer

1. Keep the original classroom off. Prepare an isolated replacement with encrypted storage and the exact installed revision listed in the receipt. Keep it disconnected from other devices. Do not set up a new blank classroom first.
2. Choose **Restore my classroom**. Select the two matching folders. Leave room for the temporary uncompressed copies and restored records. Choose **Verify only** first.
3. Choose **Restore on new computer** and confirm. The app imports the records, saves a readable planner and checks the accounts. **The classroom stays stopped.** Existing family records block replacement.
4. Choose **Reopen classroom**. After the app checks both HTTPS addresses, use your original login. If you backed up before creating an administrator, finish first setup privately.
5. Open **Parent planner** to check the saved week. Compare the learners, quiz result, planner dates, attempts and private notes against your [before-and-after sheet](recovery-check.md). Check logins, sessions and permissions before reconnecting. Keep the original host off.

If restoration stops halfway, keep all copies and leave incomplete records isolated. Use **Check backup** to verify the original copies. Try another restore only on a fresh destination. Do not delete volumes, replace certificates or reinstall over partial data. Ask for help without sending personal records, recovery files or passwords.

## Before an update

**Updates** compares the installed files with an independently verified, extracted candidate kit. Select the folder containing `portable.json`. This comparison does not establish who supplied the kit or whether saved data will work. It does not apply an update.

A helper can check [planner compatibility](upgrade.md#know-the-one-way-step) before switching versions. Keep the previous installer and its matching verified backup. Rehearse recovery on a separate computer first. If a change fails, keep the changed records isolated. Restore the previous version with its matching copies on a fresh target.
