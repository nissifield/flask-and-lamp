# Open your first classroom

**New classroom?** Use fictional records. The examples demonstrate the software. Ask a helper to [prepare one Linux computer](ubuntu-setup.md). The browser wizard is a development preview. If you downloaded [Family Preview RC2](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/first-run.md), use its terminal menu.

**Used this before?** [Reopen your classroom](#come-back-tomorrow) or [recover your records](recovery.md). Keep the original folder, Linux account and certificate. Never start a new classroom to repair an old one.

## Start here

1. Keep the project folder on your computer. For a USB kit, have your helper [check the ZIP before extraction and the folder before opening it](portable-kit.md#helper--check-the-copy-before-anyone-opens-it). Never run the classroom from the removable drive.
2. In Files, open **Start Flask and Lamp.sh** and choose **Run as a program**. If necessary, allow running it in Properties → Permissions. If your desktop opens a text editor instead, open Terminal in the folder and run `sh "Start Flask and Lamp.sh"`. Keep that window open.
3. If the page did not open, use the private link in the launcher window on this computer. Keep it out of messages and screenshots. Choose **Check this computer**. Read the report on existing services, tools and space. If you see **Temporary trial only**, see [Setup warnings](#setup-warnings) before choosing a classroom.
4. If you already have a classroom, stop here and [check the return instructions](#come-back-tomorrow). On a new installation choose **Blank classroom** to add your own resources or **Try the demo** for fictional accounts and three books. A Git installation needs internet. The verified USB kit offers Blank only.
5. Read the summary, then choose **Set up blank classroom** or **Set up demo classroom**. Keep the tab and launcher window open. The page shows the current task and elapsed time. Downloads can take several minutes.
6. On your first visit, choose **Save public certificate**. [Check the saved copy](first-run.md#trust-this-classroom) in a separate Firefox School profile. Compare the full fingerprint with setup before trusting it. Stop on any warning or mismatch. Keep setup open during this check.
7. In School, open [https://localhost:8080/](https://localhost:8080/) and bookmark it. If setup opened in a different browser, type the address in School yourself. [Finish privately](assisted-setup.md#finish-privately). For Blank, the first person to finish becomes administrator. For Demo, try a learner quiz, sign out and check the result as a parent.
8. To reopen from Applications next time, choose **Add classroom shortcut**. You can also skip this and use **Start Flask and Lamp.sh** again.
9. Choose **Close setup**. The classroom stays running. The setup page expires after 15 minutes of inactivity. Refreshing the page discards the private setup link. Wait for any installation to finish before reopening the launcher.

## Come back tomorrow

Sign in to the same Linux account. Open **Applications** and search for
**Flask and Lamp Classroom**. The shortcut checks the running classroom and
its saved certificate. It cannot create a new classroom or restart a stopped
one. Leave the original folder in place. Keep this Linux account signed in
and the computer awake during lessons.

When you see **Welcome back**, read the report. Use your existing School
profile and logins. Leave an already trusted certificate in place. If setup
opened in another browser, switch to your School profile and use your
bookmark. Stop if a certificate changed or the browser displays a warning.

If you originally chose **Blank classroom** and finished setup, use the account you created in the browser. **Configured classroom found** is the expected result. If you expected demo logins instead, check with the original owner before signing in.

If you deliberately paused the classroom, have the owner [restart the existing containers](first-run.md#return-or-recover). Reopen the launcher and check a known lesson or result. If the stop was unexpected, keep both data volumes and ask the owner to investigate before restarting. The shortcut does not run at login.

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

**Temporary trial only** means setup could not identify this version for guided backup and recovery. A source ZIP still works for a temporary demonstration with fictional data. For a lasting classroom, start with a [trusted Git checkout](ubuntu-setup.md) or a [verified portable kit](portable-kit.md). Ask a helper to install GnuPG if it is missing. Setup does not make a backup.

**The public certificate could not be matched** means you should keep the original files and browser trust settings. Ask the owner to [check the certificate](classroom-https.md#recovery). Never replace an existing certificate to silence a warning.

## If setup pauses

- Wait for any ongoing installation to finish. Keep all files and volumes. For a stopped classroom, interrupted demo or missing certificate, [return with the original owner](first-run.md#return-or-recover).
- For a move to another computer, follow [backup and recovery](recovery.md). A kit carries software only. Protect both volumes and separately saved family records.
- You can still open [the picnic demonstration](../materials/practice/picnic-for-everyone.pdf) offline.

For a separate record of your work, see [what to back up](recovery.md#where-are-our-records).

The wizard does not install system packages, set up a browser profile, change trust, update the classroom or restore a backup. The planner, Android apps and network controls have their own setup. There is no public installer download for this trial.

## Optional collaboration

**Add collaborative documents, chat and video** stays off. You can set up a classroom without it. Checking this computer or reading the guide will not start an office service, create an account or change your classroom choice.

### Try a local copy

After **Check this computer**, look below the classroom setup button for **Try the office preview with a copy**. Choose **Read the guide** to open the local text in another tab, or go straight to [Try the RC5 office preview](workspace.md#try-the-rc5-office-preview) in the project folder. You can read the guide without setting up a classroom.

Use an adult account and fictional records. Open a copy in your desktop office app, make a change, save and reopen it. Check the change and keep the original. This does not put your file in the classroom or planner.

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
