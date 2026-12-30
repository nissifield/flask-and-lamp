# Try Flask and Lamp on Ubuntu Desktop

**RC9.1 is for adult reviewers. Use invented names and work only.** Try a clean test computer with a private desktop account. Keep any existing classroom on its original computer. The examples demonstrate the software and do not provide a complete curriculum.

## Choose one download

Open [the RC9.1 release](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc9.1) and expand **Assets**. Only choose an edition if the exact file is attached. The **Source code** links are for developers.

| Edition | File | When to choose it |
| --- | --- | --- |
| Online | `flask-and-lamp-rc9.1-ubuntu24.04-amd64.deb` | Stay online while installing and opening the app for the first time. Missing classroom images download from their publishers. |
| Offline | `flask-and-lamp-rc9.1-ubuntu24.04-amd64-offline.deb` | A helper can bring the software on USB. The larger package includes classroom images and additional tools. |

Use **Ubuntu Desktop 24.04 LTS on an x86-64 PC** with Firefox and permission to install software. For a small trial plan for 4 GiB of memory and 20 GiB of free space. These are planning figures. Allow extra space for backups. The offline edition expects the standard Ubuntu desktop software, including its package installer and approval prompt.

## Install and open

1. Follow the verification instructions for the release before opening a package. If the file or verification result differs, stop and ask a trusted helper.
2. In **Files**, open the downloaded `.deb` with **App Center**. If needed, right-click it and choose **Open With**. Review the requested changes and choose **Install**. Use Ubuntu’s own approval prompt. Never send anyone your password.
3. **Offline edition only** — open **Set up Flask and Lamp offline** in Applications. Choose **Install offline** and approve the system prompt. Keep the window open until it finishes.
4. In Applications, open **Flask and Lamp**. Check the space and connection details, then choose **Install and open**. Use your ordinary desktop account. No phone, router change or cloud sign-in is needed.

If only the online edition is available, stay connected until the example opens once. Then disconnect and try the local lesson below. Missing images need internet again.

If installation stops, check space and close other software installers. Reopen the same edition and retry. If Ubuntu cannot open the package or requests a missing dependency when offline, record the step and stop. Do not delete existing files or bypass certificate warnings.

## Try a lesson

Choose **Try a fictional example**. Expect a separate temporary Firefox window. Your usual Firefox profile stays separate. If Ubuntu’s packaged Firefox cannot open a tab, report which tab failed. Keep browser protections enabled. Share only the Firefox window. Pause sharing before choosing a username and **Show for 30 seconds** in the launcher. Press **Escape** there to hide it.

1. In Firefox choose **Open classroom**. Sign in as **learner**, open **The Good Samaritan** and finish the activity. Return to class and submit **Who is my neighbor?**
2. Sign out. Sign in as **parent** and check the score in the Family class. The submitted result stays saved.
3. In the planner tab, save a fictional goal. Classroom results do not automatically enter the planner.
4. Sign out, close the example Firefox windows and choose **Stop example**. Remove the USB drive safely if used. Restart the computer and open **Flask and Lamp** again. Choose **Reopen fictional example**. Look for the score and saved goal.

## Try a blank classroom

Choose **Start a blank classroom**, then **Open classroom** and **Group learning**. Create the first administrator privately. Turn off guest access and self-registration. Close the temporary Firefox window to return. Use **Reopen classroom** to continue and **Parent planner** for family plans. Close the private planner before a learner uses the computer. Downloaded files can remain on the computer.

**Retry setup** resumes an unfinished setup. **Check and repair** checks the original services. If the app reports a different classroom, certificate or version, stop and keep the original installation. Close Firefox and choose **Stop classroom** when finished. Closing the launcher alone can leave services running.

## Keep work safe

- **Back up** saves the family classroom, certificates and saved planner. Save a plan first. Use two private drives, one for encrypted copies and one for the recovery key and receipt. Keep your recovery phrase separately. There is no reset.
- Keep [offline evidence and original files](guides/recovery.md), Office attempts and settings separately. The family backup excludes the fictional example.
- On a clean, isolated replacement with the same release, choose **Restore my classroom** and select the two matching dated folders. Choose **Verify only** first. Keep the original server off. After restoring, check actual records with the [recovery checklist](recovery-check.html).
- **Updates** compares an extracted candidate kit. It cannot install or undo an update. Keep the original installer and a verified backup before changing versions.
- To remove the software, stop both classrooms first. Use Ubuntu’s software manager to remove **Flask and Lamp** and, if installed, **Set up Flask and Lamp offline**. Removing packages leaves local user files and classroom storage behind. Keep them until recovery is confirmed.

[Send feedback](guides/feedback.md) with the edition, computer type, time taken, where you needed help and what happened. Leave out names, passwords, private links, work samples and files.

## Check your download

Use the official release page. Pick the file matching your computer and compare its SHA-256 digest with the published value using your usual download verification tool. A mismatch means you should stop. Ubuntu may display the local package as a third-party download. Do not disable security checks.

For a helper who wants to verify the release signature, use the public key from the reviewed source at `installer/rc91-signing.asc`. Check its full fingerprint separately. For RC9.1 this is `EEA4 2C27 25BB AD9F FFFC 36CA D191 9F03 C1E8 9BE8`. Use a clean temporary keyring with GnuPG. Download the detached signature, installer and checksum list into a new folder with the public key.

```sh
gpg --dearmor --output rc91.gpg rc91-signing.asc
gpgv --keyring ./rc91.gpg SHA256SUMS.asc SHA256SUMS
sha256sum --check --ignore-missing SHA256SUMS
```

Confirm the installer itself is listed as OK. A signature verifies the origin of the checksum list when the public key is trusted. Report a missing signature, withdrawn key or unexpected change before installing. Use the current release page to check for withdrawals or replacement instructions. This key is specific to RC9.1.
