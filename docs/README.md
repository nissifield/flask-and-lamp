# Find the right Flask and Lamp guide

**[RC9.2 browser activities (ZIP)](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc9.2.zip)** · [Ubuntu installer guide](#install-rc92-on-ubuntu) · [Fedora installer guide](#install-rc92-on-fedora) · [Release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc9.2)

**Use fictional records only.** Choose one way to try the preview.

| I want to… | What to open |
| --- | --- |
| Try the classroom on one computer | Choose [Ubuntu Desktop 24.04](#install-rc92-on-ubuntu) or [Fedora Linux 45](#install-rc92-on-fedora). Both need an x86-64 computer, Firefox and internet through first setup. |
| Save or recover the Ubuntu classroom | Follow [desktop recovery](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/desktop-recovery.md). Keep both backup folders and the matching installer. Leave any older installation intact. |
| Try a lesson without installing anything | Extract the whole RC9.2 ZIP. Open `docs/start-here.html` in a browser. Keep the folder together. |
| Demonstrate a lesson or portfolio | Open `docs/educator-demo.html` from the extracted ZIP. Follow the [five-minute walkthrough](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/educator-demo.md). |
| Tell us what happened | [Give feedback](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/guides/feedback.md) without names, screenshots or private files. |

## Install RC9.2 on Ubuntu

Use a separate test computer with Ubuntu Desktop 24.04 x86-64, Firefox, 4 GiB of memory and 20 GiB free. You need permission to install software. Stay online until the example opens. Three automated trials took about 3–5 minutes each, including startup and shutdown. Download time will vary. [See what was tested](https://github.com/nissifield/flask-and-lamp/issues/256).

1. Get the [RC9.2 installer](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc9.2/flask-and-lamp-rc9.2-ubuntu24.04-amd64.deb) and the [RC9.2 ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc9.2.zip). Extract the ZIP. Its README still points to RC9.1.1 and some guides call RC9.2 a development build. Use the [RC9.2 release page](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc9.2) for downloads and the [current homepage](https://github.com/nissifield/flask-and-lamp) for guidance.
2. In the extracted folder, open `docs/check-download.html`. Choose the `.deb` file and paste the installer’s SHA-256 from the release page. Choose **Check download**. A match checks file contents only. Stop if you see an error, the values differ or you are unsure of the source.
3. In **Files**, open the `.deb` with **App Center**, choose **Install** and approve Ubuntu’s prompt privately. Stop if it proposes removing another classroom. In Applications, open **Flask and Lamp RC9.2** and choose **Install and open**. Stop at any certificate warning.
4. Choose **Try a fictional example**. Find the example passwords privately in the launcher. In Firefox, open the classroom as **learner**. Complete **The Good Samaritan** and submit **Who is my neighbor?** Sign out and sign in as **parent** to see the score.
5. In the planner, open **Learning plan and progress**. Add a fictional goal and date, then choose **Add milestone**. Sign out, close the example windows and choose **Stop example**. Restart offline, open the app and choose **Reopen fictional example**. Check the goal and score.

For a separate trial, [start a blank classroom](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/desktop-install.md#try-a-blank-classroom). Keep older installations and both backup folders intact. To [try an RC9.1 or RC9.1.1 backup](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/desktop-install.md#bring-a-backup-from-rc91-or-rc911), use a fresh computer before creating any classroom. Keep the original classroom off. If recovery stops halfway, keep the partial installation isolated and retry only on a fresh target.

[Repair, backup and removal](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/desktop-install.md#keep-work-safe) · [Share your experience](https://github.com/nissifield/flask-and-lamp/issues/257). GitHub posts are public. Leave out names, credentials, screenshots and files.

## Install RC9.2 on Fedora

Use a fresh test account on a traditional Fedora Linux 45 x86-64 desktop. The installer requests Fedora’s Firefox RPM. Atomic desktops and Flatpak Firefox are outside this trial. You need permission to install software. Stay online until the example opens. Keep existing classrooms and backups intact.

1. Download the [Fedora 45 installer (.rpm)](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc9.2/flask-and-lamp-rc9.2-fedora45-x86_64.rpm) and the [Fedora download checker (source ZIP)](https://github.com/nissifield/flask-and-lamp/archive/16495b5497d2ab852817615c3d95b8e9c39782c4.zip). The Ubuntu ZIP above checks only Ubuntu packages.
2. Extract the Fedora ZIP. Open `docs/check-download.html` locally. Choose the `.rpm`, paste the Fedora SHA-256 from the [release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc9.2) and choose **Check download**. A match checks the file contents only. Stop if the code differs or you are unsure of the source.
3. [Follow the Fedora setup guide](https://github.com/nissifield/flask-and-lamp/blob/16495b5497d2ab852817615c3d95b8e9c39782c4/docs/fedora-install.md). In **Flask and Lamp RC9.2**, choose **Install and open**, then **Try a fictional example**. Stop at any certificate warning.

**What we checked.** The installation test uses DNF on a Fedora 45 Cloud Base virtual machine with graphical test tools. We check Firefox certificate trust separately on Fedora KDE 45. Installation through GNOME Software or Discover and transfers between Ubuntu and Fedora remain unverified.

## If you downloaded the main branch

The links below match the earlier files on `main`. For the weekly planner and classroom wizard, use the RC9.2 download and guides above.

| What would you like to do? | Start here on main |
| --- | --- |
| Try a paper activity | Open [the sample PDF](../materials/practice/picnic-for-everyone.pdf) or [browse printables](../materials/README.md). No login or server is needed. |
| Keep a record of a practical activity | [Open the Australian folder](australian-home-education.md). Try a fictional learner in the [evidence organiser](evidence-review.html). |
| Set up the computer | [Prepare Ubuntu](ubuntu-setup.md). Then choose the [sample classroom](first-run.md#choose-a-classroom-path) or [a blank classroom](setup-reference.md#set-up-a-blank-classroom-manually-instead). |
| Come back tomorrow | Use the same computer, user account and project folder. Follow [Return or recover](first-run.md#return-or-recover). |
| Find a quiz result | [Open the classroom and switch from learner to parent](first-run.md#see-a-first-result). |
| Organise a group | [Plan a mixed-age activity](mixed-age.md) or [agree on family boundaries](family-forms.md). |
| Publish resources for families | [Design for paper and screen](provider-design.md). Use the [RC9.2 publisher tools](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/provider-format.md) to build a pack. |
| Back up or move the classroom | [Check what to save](recovery.md) before stopping services. Keep paper records and downloads separately. |

**Opening a file from GitHub?** Download and extract the [whole main folder](https://github.com/nissifield/flask-and-lamp/archive/refs/heads/main.zip) before opening a local HTML tool. Keep the folder structure intact. GitHub shows the source of HTML files.

The [planner on main](parent-planner.md) handles device schedules and website rules. For lesson planning, use the [RC9.2 weekly planner](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/parent-planner.md#plan-a-family-week). Use a separate test account so an earlier version cannot change your working plan.

## Offline or connected?

- **Paper and local files** work without internet after downloading. Save a separate copy of each draft or export you need. Keep original work samples.
- **Digital lessons and results** need the classroom computer running. Other devices need a local connection. Start on one computer before [adding another device](classroom-https.md).
- **Phone and router controls** are optional. Read the [parent phone guide](android.md), [My Lamp guide](my-lamp.md) or [equipment limits](family-appliance.md) only if you want them.

## Help and safety

Use invented details for testing. The examples demonstrate the software. Use your own teaching materials and verify requirements with the relevant authority.

[Share a problem safely](private-sharing.md) · [Report a privacy issue](../SECURITY.md) · [Watch a recorded demo](demo/README.md) · [Contribute](../CONTRIBUTING.md) · [Review test evidence](handoff.md)
