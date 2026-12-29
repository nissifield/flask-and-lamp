# Open your first classroom

This Linux preview runs on one computer. Use fictional records. A helper still needs to [prepare the computer](ubuntu-setup.md). Leave browser trust and passwords to the adult who will use it.

## Start here

1. Keep the extracted project folder on your computer. For a [USB kit](portable-kit.md), have your helper compare the ZIP with the trusted checksum **before extracting or running anything**. Never run the classroom from the removable drive.
2. In Files, open **Start Flask and Lamp.sh** and choose **Run as a program**. If necessary, allow running it in Properties → Permissions. If your desktop opens a text editor instead, open Terminal in the folder and run `sh "Start Flask and Lamp.sh"`. Keep that window open.
3. Choose **Check this computer**. The browser page is private to this computer. Keep its link private. The check looks for a running classroom and checks the tools and available space.
4. On a new installation, choose **Blank** to add your own resources or **Demo** to practise with fictional accounts. Read the summary before starting. A regular download needs internet for the software and demo books. The USB kit offers Blank only. No optional services are installed. Keep the tab and launcher window open. The page shows the current task and elapsed time. Downloads can take several minutes.
5. [Check the public certificate](first-run.md#trust-this-classroom) in a separate Firefox School profile. Compare the full fingerprint displayed in setup. Stop on any warning or mismatch. Keep setup open until you finish this check.
6. In that profile open **https://localhost:8080/** and bookmark it. [Finish privately](assisted-setup.md#finish-privately). For Blank, the first person to finish becomes administrator. For Demo, try a learner quiz, sign out and check the result as a parent.
7. If you want a shortcut, choose **Add classroom shortcut**. You can skip this and use **Start Flask and Lamp.sh** next time.
8. Choose **Close setup**. The classroom stays running. The setup page also expires after 15 minutes of inactivity. Reopen the launcher to check an existing classroom. Refreshing the page discards the temporary setup link.

## Come back tomorrow

Sign in to the same Linux account. Open **Applications** and search for
**Flask and Lamp Classroom**. The shortcut checks the running classroom and
its saved certificate. It cannot create a new classroom or restart a stopped
one. Leave the original folder in place.

When you see **Welcome back**, read the report. Use your existing School
profile and logins. Leave an already trusted certificate in place. If setup
opened in another browser, switch to your School profile and use your
bookmark. Stop if a certificate changed or the browser displays a warning.

If the classroom stopped after a restart, keep its data and ask the original
owner to [restart the existing containers](first-run.md#return-or-recover).
Then check again. The shortcut does not run at login.

### If the shortcut is unavailable

Use the script in the original folder. The shortcut works with a Linux
Applications menu that reads desktop entries. Setup leaves an existing
shortcut alone if it points somewhere else. Shared or unusual folder names
and permissions can also prevent adding a shortcut.

To remove just the menu entry, show hidden files with **Ctrl+H** in Files.
Open **.local → share → applications** in your home folder. Check that
`flask-and-lamp-classroom.desktop` points to your original script before
removing that file. If a helper changed the desktop data folder, ask them
to locate the entry. Keep your classroom, certificates and project folder.

## If setup pauses

- Wait for any ongoing installation to finish. Keep all files and volumes. For a stopped classroom, interrupted demo or missing certificate, [return with the original owner](first-run.md#return-or-recover). Never start a new classroom to repair an old one.
- For a move to another computer, follow [backup and recovery](recovery.md). A kit carries software only. Protect both volumes and separately saved family records.
- You can still open [the picnic demonstration](../materials/practice/picnic-for-everyone.pdf) offline.

The wizard does not install system packages, set up a browser profile, change trust, update the classroom or restore a backup. The planner, Android apps and network controls have their own setup. There is no public installer download for this trial.

## Optional collaboration

**Add collaborative documents, chat and video** is off and unavailable. A future workspace would let approved people edit a file together or talk during a lesson. It needs extra services. Continue with the classroom by itself when its checks pass.

During a new setup, choose **Check this computer**, then **Compare requirements with this computer**. An assistant or terminal user can read the same local measurements with `python3 classroom/start.py --check`. This does not select, download or start any collaboration service.

| What to compare | Minimum for collaboration | Recommended for collaboration | Your computer |
| --- | --- | --- | --- |
| Operating system and processor | Unknown | Unknown | The check shows the operating system, processor type and logical processor count when available. |
| Memory and free storage | Unknown | Unknown | Check installed memory and free space on the classroom drive. Extra space for downloads, updates and backups is untested. |
| Connection and other devices | Unknown | Unknown | No speed test runs. Upload, download and internet needs, supported browsers and call quality still need testing. |
| People editing or calling at once | Unknown | Unknown | There is no tested group size or setup time. Sending sound or video would require a microphone or camera. |

**Unknown** means we lack enough evidence to judge that item. Check missing computer details in system settings. Wait for measured requirements before buying equipment for this option. The [small classroom example](ubuntu-setup.md) of 4 GiB memory and 20 GiB free applies to the classroom alone. The 1 GiB low-space check only flags a nearly full drive.

The option stays unavailable until the complete setup passes [capacity, supervision, recovery and guided installation checks](workspace-validation.md). Setup never requests access to your camera or microphone.
