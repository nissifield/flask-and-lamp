# Try Flask and Lamp on Ubuntu Desktop

**RC9.1.1 is for adult reviewers. Use invented names and work only.** Try a clean test computer with a private desktop account. Keep any existing classroom on its original computer. The examples demonstrate the software and do not provide a complete curriculum.

## Get the installer

Use **Ubuntu Desktop 24.04 LTS on an x86-64 PC** with Firefox and permission to install software. Plan for 4 GiB of memory and 20 GiB of free space for a small trial. Allow extra space for backups.

**Fresh installation only.** If this computer already has an earlier preview, keep that installation and use another test machine. Each backup needs the version that made it. This patch cannot migrate an earlier classroom or repair a partially restored installation.

1. [Download the RC9.1.1 installer](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc9.1.1/flask-and-lamp-rc9.1.1-ubuntu24.04-amd64.deb). The filename ends in `.deb`. GitHub’s source ZIP is for developers and browser activities.
2. [Check the download](#check-your-download) before opening it. Stop if the file or verification result differs.
3. In **Files**, open the package with **App Center**. If needed, right-click and choose **Open With**. Review the changes, choose **Install** and approve Ubuntu’s prompt. Keep your password private.
4. In Applications, open **Flask and Lamp** and choose **Install and open**. Stay online until the example opens for the first time. The software downloads the classroom and local web server. A phone, router change or cloud sign-in is unnecessary.

The example lesson and quiz can then run offline. Missing classroom images need internet again. A fully offline installer is still in testing.

If you cancel a download, reopen the app to retry. Check free space and close other software installers if setup stops. Keep existing files. Never bypass certificate warnings.

## Try a lesson

Choose **Try a fictional example**. Expect a separate temporary Firefox window. Your usual Firefox profile stays separate. If Ubuntu’s packaged Firefox cannot open a tab, report which tab failed. Keep browser protections enabled. Share only the Firefox window. Pause sharing before choosing a username and **Show for 30 seconds** in the launcher. Press **Escape** there to hide it.

1. In Firefox choose **Open classroom**. Sign in as **learner**, open **The Good Samaritan** and finish the activity. Return to class and submit **Who is my neighbor?**
2. Sign out. Sign in as **parent** and check the score in the Family class. The submitted result stays saved.
3. In the planner tab, open **Learning plan and progress**. Enter a fictional goal and date, then choose **Add milestone**. Classroom results do not automatically enter the planner.
4. Sign out, close the example Firefox windows and choose **Stop example**. Restart the computer and open **Flask and Lamp** again. Choose **Reopen fictional example**. Look for the score and saved goal.

## Try a blank classroom

Choose **Start a blank classroom**, then **Open classroom** and **Group learning**. Create the first administrator privately. Turn off guest access and self-registration. Close the temporary Firefox window to return. Use **Reopen classroom** to continue and **Parent planner** for family plans. Close the private planner before a learner uses the computer. Downloaded files can remain on the computer.

**Retry setup** resumes an unfinished setup. **Check and repair** checks the original services. If the app reports a different classroom, certificate or version, stop and keep the original installation. Close Firefox and choose **Stop classroom** when finished. Closing the launcher alone can leave services running.

## Keep work safe

- **Back up** saves the family classroom, certificates and saved planner. Save a plan first. Use two private drives, one for encrypted copies and one for the recovery key and receipt. Keep your recovery phrase separately. There is no reset.
- Keep [offline evidence and original files](guides/recovery.md), Office attempts and settings separately. The family backup excludes the fictional example.
- On a clean, isolated replacement with the same release, choose **Restore my classroom** and select the two matching dated folders. Choose **Verify only** first. Keep the original server off. If the backup was made before creating an administrator, choose **Reopen classroom** in private and finish account setup. If a restore is interrupted, keep both backup folders and the partial installation intact. Use a fresh target for a new attempt. After restoring, check actual records with the [recovery checklist](recovery-check.html).
- **Updates** compares an extracted candidate kit. It cannot install or undo an update. Keep the original installer and a verified backup before changing versions.
- To remove the software, stop both classrooms first. Use Ubuntu’s software manager to remove **Flask and Lamp**. Removing packages leaves local user files and classroom storage behind. Keep them until recovery is confirmed.

[Send feedback](guides/feedback.md) with the edition, computer type, time taken, where you needed help and what happened. Leave out names, passwords, private links, work samples and files.

## Check your download

Open the [official release page](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc9.1.1). In a trusted checksum app, choose **SHA-256**, select the downloaded installer and compare the full result with the value on that page. If you need help, ask someone you trust to check it with you. A mismatch means you should stop. Ubuntu may display the local package as a third-party download. Do not disable security checks.

For a helper who wants to verify the release signature, use the public key from the reviewed source at `installer/rc91-signing.asc`. Check its full fingerprint separately. For RC9.1.1 this is `EEA4 2C27 25BB AD9F FFFC 36CA D191 9F03 C1E8 9BE8`. Use a clean temporary keyring with GnuPG. Download the detached signature, installer and checksum list into a new folder with the public key.

```sh
gpg --dearmor --output rc91.gpg rc91-signing.asc
gpgv --keyring ./rc91.gpg SHA256SUMS.asc SHA256SUMS
sha256sum --check --ignore-missing SHA256SUMS
```

Confirm the installer itself is listed as OK. A signature verifies the origin of the checksum list when the public key is trusted. Report a missing signature, withdrawn key or unexpected change before installing. Use the current release page to check for withdrawals or replacement instructions. This patch uses the original RC9.1 release key.
