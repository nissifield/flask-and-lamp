# Open your first classroom

**Using the installed Ubuntu app?** Follow the [desktop guide for your version](release-candidate.md). The app opens its own Firefox window. Skip the script and manual certificate steps on this page.

**Using a source folder or verified portable ZIP?** This guide covers the browser wizard. Ask a helper to [prepare one Linux computer](ubuntu-setup.md). Use fictional records. The examples demonstrate the software.

**Used this before?** [Reopen your classroom](#come-back-tomorrow) or [recover your records](recovery.md). Keep the original folder, Linux account and certificate. Never start a new classroom to repair an old one.

## Start here

1. Keep the project folder on your computer. For a USB kit, have your helper [check the ZIP before extraction and the folder before opening it](portable-kit.md#helper--check-the-copy-before-anyone-opens-it). Never run the classroom from the removable drive.
2. In Files, open **Start Flask and Lamp.sh** and choose **Run as a program**. If necessary, allow running it in Properties → Permissions. If your desktop opens a text editor instead, open Terminal in the folder and run `sh "Start Flask and Lamp.sh"`. Keep that window open.
3. If the page did not open, use the private link in the launcher window on this computer. Keep it out of messages and screenshots. Choose **Check this computer**. For details, open **Setup report for you or a helper**.
4. If you already have a classroom, [check the return instructions](#come-back-tomorrow). On a new installation, **Choose your classroom** offers **Blank classroom** for your own resources or **Try the demo** for fictional accounts and three books. A Git installation needs internet. The verified USB kit offers Blank only.
5. Check the choice and any warning beside the setup button. **Temporary trial only** means [guided recovery is unavailable](#setup-warnings). Choose **Set up blank classroom** or **Set up demo classroom**. Keep the tab and launcher window open. Downloads can take several minutes.
6. When the classroom is ready, choose **Save public certificate**. [Check the saved copy](first-run.md#trust-this-classroom) in a separate Firefox **School** profile. Compare every pair of characters in the fingerprint beside the checkbox before trusting it. Stop on any warning or mismatch.
7. Once you trust the matching certificate in School, tick the confirmation. Choose **Open my classroom** in School. If setup opened in a different browser or profile, type `https://localhost:8080/` in School instead. Bookmark it. [Finish privately](assisted-setup.md#finish-privately). For Blank, the first person to finish becomes administrator. For Demo, try a learner quiz, sign out and check the result as a parent.
8. To reopen from Applications next time, choose **Add classroom shortcut**. You can also skip this and use **Start Flask and Lamp.sh** again.
9. Choose **Close setup**. The classroom stays running. The setup page expires after 15 minutes of inactivity. Refreshing the page discards the private setup link. Wait for any installation to finish before reopening the launcher.

## Come back tomorrow

For the [Ubuntu desktop app](guides/administrator.md#return-to-the-classroom), use its original launcher. For the browser wizard, sign in to the same Linux account. Open **Applications** and search for
**Flask and Lamp Classroom**. The shortcut checks the running classroom and
its saved certificate. It cannot create a new classroom or restart a stopped
one. Leave the original folder in place. Keep this Linux account signed in
and the computer awake during lessons.

Check the result before you sign in.

- **Welcome back** means the classroom already has accounts. Use the account you created. If you expected demo logins, stop and check with the original owner.
- **Demo classroom ready** means the starter logins were saved. Use your current passwords.
- **Finish setting up** means there are no accounts. Only choose **Continue with a blank classroom** if you intended a blank setup. If you expected demo logins or are unsure, stop. Keep the files and [check with the owner](first-run.md#return-or-recover).

[Compare the fingerprint](first-run.md#trust-this-classroom) in the original School profile. A matching trusted certificate needs no new import. Confirm the match before opening the classroom. Stop if the certificate changed or the browser warns you. Sign in only through School, even if setup opened elsewhere.

**Setup paused?** Read the setup report. If you deliberately stopped a USB kit classroom, the report can show the owner how to start the existing pair. Use those steps only in the original folder. Choose **Check again** before signing in, then check a known lesson or result.

If the stop was unexpected, either service is missing or you see no instructions, leave the classroom as it is. Ask the owner to [check the installation](first-run.md#return-or-recover). The shortcut does not run at login.

### If the shortcut is unavailable

Open **Start Flask and Lamp.sh** in the original folder and choose **Check this computer**. The shortcut works with a Linux
Applications menu that reads desktop entries. Setup leaves an existing
shortcut alone if it points somewhere else. Shared or unusual folder names
and permissions can also prevent adding a shortcut.

To remove just the menu entry, show hidden files with **Ctrl+H** in Files.
Open **.local → share → applications** in your home folder. Check that
`flask-and-lamp-classroom.desktop` points to your original script before
removing that file. If a helper changed the desktop data folder, ask them
to locate the entry. Keep your classroom, certificates and project folder.

## Setup warnings

**Temporary trial only** means setup could not identify this version for guided backup and recovery. A source ZIP still works for a temporary demonstration with fictional data. To test guided recovery, start with a [trusted Git checkout](ubuntu-setup.md) or a [verified portable kit](portable-kit.md). Ask a helper to install GnuPG if it is missing. Setup does not make a backup.

**The public certificate could not be matched** means you should keep the original files and browser trust settings. Ask the owner to [check the certificate](classroom-https.md#recovery). Never replace an existing certificate to silence a warning.

## If setup pauses

- If the account check pauses, keep all records. A changed demo username or missing account can stop setup. Ask the original owner to [check the classroom and accounts](first-run.md#return-or-recover). Never rename accounts or reinstall to clear a warning.
- Wait for any ongoing installation to finish. Keep all files and volumes. For a stopped classroom, interrupted demo or missing certificate, [return with the original owner](first-run.md#return-or-recover).
- For a move to another computer, follow [backup and recovery](recovery.md). A kit carries software only. Protect both volumes and separately saved family records.
- You can still open [the picnic demonstration](../materials/practice/picnic-for-everyone.pdf) offline.

For a separate record of your work, see [what to back up](recovery.md#where-are-our-records).

The wizard does not install system packages, set up a browser profile, change trust, update the classroom or restore a backup. The planner, Android apps and network controls have their own setup. There is no public installer download for this trial.

## Optional collaboration

**Add collaborative documents, chat and video** stays off. You can set up a classroom without it. Checking this computer or reading the guide will not start an office service, create an account or change your classroom choice.

### Try a local copy

When setting up a new classroom, choose **Check this computer**, then expand **Try the office preview with a copy** and choose **Read the guide (new tab)**. Leave setup open. You can also open [docs/office-start.html](office-start.html) from the extracted folder without starting setup.

Use a separate test account, a fictional learner and your own editor. Record two attempts and match a saved copy. Back up the plan and files separately. Close the guide tab to return to setup without refreshing.

Live editing has a separate test for adults on a disposable system. Leave learners out of the trial. Chat and video are unavailable.

### Check this computer

During a new setup, choose **Check this computer**, then **Compare requirements with this computer**. If setup pauses, follow the classroom report first. An assistant or terminal user can read the same local measurements with `python3 -B classroom/start.py --check`. This does not select, download or start any collaboration service.

| What to compare | Minimum for collaboration | Recommended for collaboration | Your computer |
| --- | --- | --- | --- |
| Operating system and processor | Unknown | Unknown | The check shows the operating system, processor type and logical processor count when available. |
| Memory and free storage | Unknown | Unknown | Check installed memory and free space on the classroom drive. Extra space for downloads, updates and backups is untested. |
| Connection and other devices | Unknown | Unknown | No speed test runs. Upload, download and internet needs, supported browsers and call quality still need testing. |
| People editing or calling at once | Unknown | Unknown | There is no tested group size or setup time. Sending sound or video would require a microphone or camera. |

**Unknown** means we lack enough evidence to judge that item. Check missing computer details in system settings. Wait for measured requirements before buying equipment for this option. The [small classroom example](ubuntu-setup.md) of 4 GiB memory and 20 GiB free applies to the classroom alone. The 1 GiB low-space check only flags a nearly full drive.

The option stays unavailable until the complete setup passes [capacity, supervision, recovery and guided installation checks](workspace-validation.md). Setup never requests access to your camera or microphone.
