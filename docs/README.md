# Find the right Flask and Lamp guide

**[RC10.2 browser activities (ZIP)](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc10.2.zip)** · [Ubuntu installer guide](#install-rc102-on-ubuntu) · [Fedora installer guide](#install-rc102-on-fedora) · [Release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc10.2)

**Use fictional records only.** Choose one way to try the preview.

| I want to… | What to open |
| --- | --- |
| Try the classroom on one computer | [Check the download](#check-the-download), install it, then [try a lesson](#try-a-lesson). |
| Take free resources to another computer | [Choose approved packs](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/free-resources.md) and import them offline after desktop setup. |
| Save or recover a desktop classroom | Follow [desktop recovery](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/desktop-recovery.md). Keep both backup folders and the matching installer. |
| Try a lesson without installing anything | Extract the whole RC10.2 ZIP. Open `docs/start-here.html` in a browser. Keep the folder together. |
| Demonstrate a lesson or portfolio | Open `docs/educator-demo.html` from the extracted ZIP. Follow the [five-minute walkthrough](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/educator-demo.md). |
| Tell us what happened | [Give feedback](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/guides/feedback.md) without names, screenshots or private files. |

## Check the download

Use a fresh test account on an x86-64 PC with Firefox and permission to install software. Allow 4 GiB of memory and 20 GiB free for a small trial. Keep existing classrooms intact. Stay online until the example opens.

1. Download the [Ubuntu Desktop 24.04 installer (.deb)](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc10.2/flask-and-lamp-rc10.2-ubuntu24.04-amd64.deb) or the [Fedora Linux 45 installer (.rpm)](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc10.2/flask-and-lamp-rc10.2-fedora45-x86_64.rpm).
2. On the [RC10.2 release page](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc10.2), find `SHA256SUMS`. Both installers use this list. Copy the 64 characters beside your exact filename.
3. Extract the [RC10.2 ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc10.2.zip). Open `docs/check-download.html`. Choose your installer, paste the code and choose **Check download**. Stop if the values differ or the source is uncertain.

A match checks the file contents only. A trusted helper can check the signature on `SHA256SUMS` with `SHA256SUMS.asc` and the public key `rc91-signing.asc`. Confirm the key fingerprint independently. Follow the instructions for this release.

## Install RC10.2 on Ubuntu

Open the verified `.deb` in **App Center**. Choose **Install** and approve Ubuntu’s prompt privately. Stop if it proposes removing an existing classroom. [Ubuntu setup and repair guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/desktop-install.md).

## Install RC10.2 on Fedora

Use a traditional Fedora Linux 45 desktop and Fedora’s Firefox RPM. Atomic desktops and Flatpak Firefox are outside this trial. Open the verified `.rpm` in your software installer. Stop if it refuses the file, reports a signature problem or proposes removing an existing classroom. A helper can use [the Fedora setup guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/fedora-install.md) for DNF. Installation through GNOME Software or Discover remains unverified.

## Try a lesson

1. In Applications, open **Flask and Lamp RC10.2**. Choose **Install and open**, then **Try a fictional example**. Stop at any certificate warning.
2. Check the example passwords privately in the launcher. In Firefox choose **Open classroom**. Sign in as **learner**, complete **The Good Samaritan** and submit **Who is my neighbor?** Sign out and use **parent** to check the score.
3. In the planner tab choose **Learning plan and progress**. Enter a fictional goal and date. Choose **Add milestone**. Scores do not automatically enter the planner.
4. Sign out, close the example windows and choose **Stop example**. Restart offline. Open Flask and Lamp and choose **Reopen fictional example**. Check the goal and score.

For a separate trial with your own fictional accounts, choose **Start a blank classroom**. If you plan to restore a backup, [leave the classroom empty](#try-an-earlier-desktop-backup).

## Explore the launcher

- **Include free resources** lets you prepare or import a local folder from an entirely free collection. A [trusted reviewer](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/free-source-review.md) must approve the signed edition separately on each computer. No publisher is approved by default. Skip this step to start blank.
- **Learning tools** opens printable activities, practice forms and an evidence organiser. Save protected evidence before closing the temporary Firefox window. Back up your downloads and originals separately.
- **Office files** saves blank documents, spreadsheets and presentations for your own editor. The [optional two-adult trial](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/workspace-runtime.md) needs extra setup and discards edits.
- **Phones and family controls** lets you rehearse a pause, compare devices or check a My Lamp day file. The rehearsal changes no real rules. Anyone with the file can read it.

The My Lamp and recovery file pickers keep new selections out of the desktop’s recent files list. Older entries remain. Office files receive a number only after saving finishes.

## Try an earlier desktop backup

Check the [supported versions](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/desktop-recovery.md#earlier-desktop-backups) before you begin. Use the same operating system for this trial.

1. Keep the original installation, installer and both dated folders. Stop the original classroom. Set up RC10.2 in a fresh account on a clean, isolated computer. **Leave the destination empty.**
2. Choose **Restore my classroom**. Select the matching folders. Tick **Use an earlier desktop backup** before **Verify only** and again before **Restore on new computer**.
3. After a successful restore, choose **Reopen classroom** in private. Check the learner, score and saved plan. If recovery stops halfway, keep the partial installation isolated. Changes do not copy back.

## If you downloaded the main branch

The links below match the earlier files on `main`. For the weekly planner and classroom wizard, use the RC10.2 download and guides above.

| What would you like to do? | Start here on main |
| --- | --- |
| Try a paper activity | Open [the sample PDF](../materials/practice/picnic-for-everyone.pdf) or [browse printables](../materials/README.md). No login or server is needed. |
| Keep a record of a practical activity | [Open the Australian folder](australian-home-education.md). Try a fictional learner in the [evidence organiser](evidence-review.html). |
| Set up the computer | [Prepare Ubuntu](ubuntu-setup.md). Then choose the [sample classroom](first-run.md#choose-a-classroom-path) or [a blank classroom](setup-reference.md#set-up-a-blank-classroom-manually-instead). |
| Come back tomorrow | Use the same computer, user account and project folder. Follow [Return or recover](first-run.md#return-or-recover). |
| Find a quiz result | [Open the classroom and switch from learner to parent](first-run.md#see-a-first-result). |
| Organise a group | [Plan a mixed-age activity](mixed-age.md) or [agree on family boundaries](family-forms.md). |
| Publish resources for families | [Design for paper and screen](provider-design.md). Use the [RC10.2 publisher tools](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/provider-format.md) to build a pack. |
| Back up or move the classroom | [Check what to save](recovery.md) before stopping services. Keep paper records and downloads separately. |

**Opening a file from GitHub?** Download and extract the [whole main folder](https://github.com/nissifield/flask-and-lamp/archive/refs/heads/main.zip) before opening a local HTML tool. Keep the folder structure intact. GitHub shows the source of HTML files.

The [planner on main](parent-planner.md) handles device schedules and website rules. For lesson planning, use the [RC10.2 weekly planner](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#plan-a-family-week). Use a separate test account so an earlier version cannot change your working plan.

## Offline or connected?

- **Paper and local files** work without internet after downloading. Save a separate copy of each draft or export you need. Keep original work samples.
- **Digital lessons and results** need the classroom computer running. Other devices need a local connection. Start on one computer before [adding another device](classroom-https.md).
- **Phone and router controls** are optional. Read the [parent phone guide](android.md), [My Lamp guide](my-lamp.md) or [equipment limits](family-appliance.md) only if you want them.

## Help and safety

Use invented details for testing. The examples demonstrate the software. Use your own teaching materials and verify requirements with the relevant authority.

[Share a problem safely](private-sharing.md) · [Report a privacy issue](../SECURITY.md) · [Watch a recorded demo](demo/README.md) · [Contribute](../CONTRIBUTING.md) · [Review test evidence](handoff.md)
