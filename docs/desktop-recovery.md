# Protect the installed family classroom

**RC10.2 desktop preview.** Use fictional records only. For another version, [choose the matching guide](release-candidate.md). The desktop backup covers the family classroom, its HTTPS certificates and the saved planner. It leaves the fictional example alone.

Keep your original files, photos, Office attempts, downloaded evidence, separate plan drafts, settings and passwords safe on their own. See [Check separate files](recovery.md#check-separate-files).

## Make a backup

1. Save your work. Sign out and close family windows. Keep a copy of this installer and note its revision.
2. Connect two private drives. Use Linux storage that supports private file permissions and hard links. Choose **Back up** in Flask and Lamp.
3. Choose a folder on each drive outside the app, Downloads, Syncthing and Git. The first holds the encrypted records. The second holds the key, receipt and original public certificate. Use physically separate drives. The app can distinguish filesystems but cannot tell if they share a device.
4. Allow enough free space. Choose a unique recovery phrase of at least 16 characters and enter it twice. Record it privately away from both drives. **There is no reset for a lost phrase or key.**
5. Confirm **Back up**. The classroom pauses while the app makes the copies. If it was running, it should start again. Keep older backups.

The two new folders have matching times in UTC. Store the **Recovery key** drive away from the computer and the **Family backup** drive. Each backup has its own key. A displayed backup date does not prove you can restore it.

## Check the copies

Use a trusted computer with encrypted storage. Match the revision on your receipt unless you are [moving an earlier desktop backup](#earlier-desktop-backups) to RC10.2. Choose the option for this computer.

- **Back up** if you already have a family classroom.
- **Restore my classroom** on a fresh computer.
- **Check backup** after an interrupted restore.

Select the dated **Family backup** and **Recovery key** folders together. Choose **Verify only**. Enter the phrase in the GnuPG prompt when asked. This opens the three files in private temporary storage without importing them. Compare separate files yourself.

Use **Browse** to choose a folder or paste the full local folder path. At high zoom, paste the path if the browser does not fit. These folder choices stay out of the desktop Recent list. Any old entries remain there.

## Earlier desktop backups

RC10.2 can check and restore backups from these published x86-64 desktop builds.

- **Ubuntu** supports backups from RC9.1, RC9.1.1, RC9.2, RC10 and RC10.1.
- **Fedora** supports backups from RC9.2, RC10 and RC10.1.

For RC10 and RC10.1, the two installers in each release used the same revision. The receipt cannot tell you which operating system made the backup. Use the same system for this one-way trial. A move between Ubuntu and Fedora has not been tested.

Keep your original computer, installer and both dated folders. Stop the old classroom. On a fresh RC10.2 installation, follow the steps below. Tick **Use an earlier desktop backup** before **Verify only** and again before **Restore on new computer**. Check the version in the result. For an unrecognised backup, use the matching original installer. Never edit a receipt to force a match.

## Restore on a fresh computer

1. Keep the original classroom off. Prepare an isolated replacement with encrypted storage and the matching installer or RC10.2 as described above. Keep it disconnected from other devices. Do not set up a new blank classroom first.
2. Choose **Restore my classroom**. Select the two matching folders. Leave room for the temporary uncompressed copies and restored records. Choose **Verify only** first.
3. Choose **Restore on new computer** and confirm. The app imports the records, saves a readable planner and checks the accounts. **The classroom stays stopped.** Existing family records block replacement.
4. Choose **Reopen classroom**. After the app checks both HTTPS addresses, use your original login. If you backed up before creating an administrator, finish first setup privately.
5. Open **Parent planner** to check the saved week. Compare the learners, quiz result, planner dates, attempts and private notes against your [before-and-after sheet](recovery-check.md). Check logins, sessions and permissions before reconnecting. Keep the original host off.

If restoration stops halfway, keep all copies and leave incomplete records isolated. Use **Check backup** to verify the original copies. Try another restore only on a fresh destination. Do not delete volumes, replace certificates or reinstall over partial data. Ask for help without sending personal records, recovery files or passwords.

## Before an update

**Updates** compares the installed files with an independently verified, extracted candidate kit. Select the folder containing `portable.json`. This comparison does not establish who supplied the kit or whether saved data will work. It does not apply an update.

A helper can check [planner compatibility](upgrade.md#know-the-one-way-step) before switching versions. Keep the previous installer and its matching verified backup. Rehearse recovery on a separate computer first.

## Return to the earlier classroom

1. Keep any new work separately. Changes made in RC10.2 do not copy back. Never open RC10.2 data in an older app.
2. Stop RC10.2 and keep that computer isolated. Never run the two copies together.
3. Reopen the untouched original classroom. If you lost it, install the earlier version on a fresh isolated computer and restore **its own matching backup**. Check the records again before reconnecting.
