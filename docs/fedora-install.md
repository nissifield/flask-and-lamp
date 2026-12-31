# Try RC10.2 on Fedora Linux 45

For adults using fictional records on an x86-64 Fedora Linux 45 desktop. Use a separate test computer or a new desktop account. Keep your existing installation and backups intact. Allow 4 GiB of memory and 20 GiB of free storage. You need administrator permission to install the package and internet through first setup. This preview targets traditional RPM-based desktops. Atomic desktops, ARM computers and other Fedora versions are outside this trial.

## Install and open

1. On the [RC10.2 release page](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc10.2), choose the Fedora file ending in `.rpm`. Check its SHA-256 against the **Fedora** value on that page. Use [Check download](check-download.html) from the extracted **RC10.2 source** ZIP. A match verifies the file contents. Stop if the source is uncertain or the values differ.
2. Open the RPM in your software installer. Review the changes before approving. If it refuses the file, proposes removing a classroom or reports a signature problem, stop and ask a trusted helper. The package requests system Firefox, Podman and other tools from Fedora. The built-in classroom uses a separate Firefox session.
3. From your regular desktop account, open **Flask and Lamp RC10.2** in Applications. Choose **Install and open**. Allow the classroom images to download. If interrupted, reopen the application to retry. Stop at a certificate warning.
4. Choose **Try a fictional example**. Find the passwords privately in the launcher. Open the classroom as **learner**, complete **The Good Samaritan** and submit **Who is my neighbor?** Sign out. Sign in as **parent** and check the score.
5. In the planner, choose **Learning plan and progress** and **Add milestone**. Save a fictional goal. Sign out, close the example windows and choose **Stop example**. Disconnect and restart. Choose **Reopen fictional example** and check both the goal and the score.

You can also **Start a blank classroom**. Set up the administrator in private. Close the private planner and stop the classroom before another person uses the account. Keep your original computer and any backup folders. [Desktop backups](desktop-recovery.md) exclude the fictional example and separate evidence files. Cross-system transfer between Ubuntu and Fedora is unverified.

Choose [Include free resources](free-resources.md) if you have an independently approved folder of free materials. You can skip this step.

See [More tools for the week](desktop-install.md#more-tools-for-the-week) for printables, evidence, Office files and optional controls.

## Private USB trial

The public RPM above still needs internet for first setup. For an invited offline trial, use the separate Fedora USB kit on a clean, traditional Fedora Workstation 45 x86-64 test computer. Use fictional records only. Keep your current installation and all backup folders.

1. Keep Fedora’s standard Firefox installation. Some systems have OpenH264 installed without Firefox or its matching Mozilla codec. The kit stops on those computers. Leave the codecs in place and use a stock Workstation test computer with Firefox.
2. Copy the entire kit to the computer. Follow its offline guide to verify the Fedora files and their source with a trusted helper. A changed file, a signature problem or an unexpected request for a network connection means stop. Eject the USB drive.
3. Open the verified offline RPM. Approve the first installation privately. Then choose **Set up Flask and Lamp RC10.2 offline** in Applications. Select **Install offline**. Fedora can install or update required system software from the local kit. Keep the window open until setup finishes.
4. Select **Open Flask and Lamp RC10.2**, then **Install and open**. Choose a blank classroom or the fictional example. Restart offline and check your saved planner goal and score.

If the first installation finished before a restart, reopen **Set up Flask and Lamp RC10.2 offline**. If setup stops, keep existing records, check free space and ask a helper to verify the kit. Avoid reinstalling over another classroom. See [Fedora offline checks for maintainers](fedora-usb.md).

## Help with installation

A helper can install the verified RPM from the download folder using DNF. Review the package list and any approval prompt. Leave signature checks and SELinux enabled.

```sh
sudo dnf install ./flask-and-lamp-rc10.2-fedora45-x86_64.rpm
```

If the launcher reports that Linux has no file watchers, save your work, close unused apps and try again. If necessary, sign out and back in after saving. Ask a helper to review the inotify limit if the warning returns. Leave other classrooms, containers and saved records intact.

To uninstall, stop the example and the classroom, close the app and remove only `flask-and-lamp-rc102` in the software manager. Personal files and classroom storage remain. Keep a verified backup and matching installer before changing versions.

[Share feedback](https://github.com/nissifield/flask-and-lamp/issues/257) with the Fedora edition, step, time and any help needed. Leave out names, login details, screenshots, logs and real work.
