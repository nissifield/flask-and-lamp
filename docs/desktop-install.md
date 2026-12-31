# Try Flask and Lamp on Ubuntu Desktop

**[RC10.2](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc10.2) is a preview for adults. Use invented names and work only.** For the published RC9.1.1 installer, use [its own guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.1.1/docs/desktop-install.md).

## Before you start

Use Ubuntu Desktop 24.04 LTS on an x86-64 PC with Firefox and permission to install software. Plan for 4 GiB of memory and 20 GiB of free space for a small trial. Allow extra space for backups.

**Keep your original classroom.** RC10.2 has its own launcher. Use another test computer or a fresh desktop account. The online and offline editions of RC10.2 share a package name. Use only one edition on each test computer. Never run two classrooms on the same ports. Stop the old one before starting a new one. To return to the old one, stop RC10.2 and use the original account and launcher. Changes do not copy back.

## Check and open the installer

1. Get the online installer and its SHA-256 value from the [RC10.2 release page](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc10.2). A source ZIP alone cannot install the classroom.
2. For packages up to 256 MiB, open [Check download](check-download.html) from the matching extracted source folder in your browser. Choose the `.deb`, paste the 64-character value and choose **Check download**. The file stays on your computer. A match only confirms the file matches the value. If the source is uncertain, the page reports an error or the values differ, stop and ask for help.
3. For a larger package, ask a helper to run `sha256sum` in Terminal with the path to the package in quotes. Compare all 64 characters with the trusted value. Stop on any difference.
4. In **Files**, open the verified package with **App Center**. Review the requested changes. Stop if it proposes removing your previous classroom. Choose **Install** and approve Ubuntu’s prompt privately.

### Open the installed app

- **Online installer.** In Applications, open **Flask and Lamp RC10.2** and choose **Install and open**. Stay online until the example opens for the first time. The software downloads the classroom and local web server. The example can then run offline.
- **Private offline test package.** Open **Set up Flask and Lamp RC10.2 offline** in Applications, choose **Install offline** and approve the system prompt privately. When ready, choose **Open Flask and Lamp RC10.2**, then **Install and open**. On later visits use **Flask and Lamp RC10.2**. If setup reports an existing or different build, stop and keep it. The [portable ZIP](portable-kit.md) has its own instructions.

If you cancel a download, reopen the app to retry. Do not delete previous installations or bypass certificate warnings.

## Try a lesson

Choose **Try a fictional example**. Expect a separate temporary Firefox window. Your usual Firefox profile stays separate. If Ubuntu’s packaged Firefox cannot open a tab, report which tab failed. Keep browser protections enabled. Share only the Firefox window. Pause sharing before choosing a username and **Show for 30 seconds** in the launcher. Press **Escape** there to hide it.

1. In Firefox choose **Open classroom**. Sign in as **learner**, open **The Good Samaritan** and finish the activity. Return to class and submit **Who is my neighbor?**
2. Sign out. Sign in as **parent** and check the score in the Family class. The submitted result stays saved.
3. In the planner tab, open **Learning plan and progress**. Enter a fictional goal and date, then choose **Add milestone**. Classroom results do not automatically enter the planner.
4. Sign out, close the example Firefox windows and choose **Stop example**. Restart the computer and open **Flask and Lamp RC10.2** again. Choose **Reopen fictional example**. Look for the score and saved goal.

## Try a blank classroom

Choose **Start a blank classroom**, then **Open classroom** and **Group learning**. Create the first administrator privately. Turn off guest access and self-registration. Close the temporary Firefox window to return. Use **Reopen classroom** to continue and **Parent planner** for family plans. Close the private planner before a learner uses the computer. Downloaded files can remain on the computer.

**Retry setup** resumes an unfinished setup. **Check and repair** checks the original services. If the app reports a different classroom, certificate or version, stop and keep the original installation. Close Firefox and choose **Stop classroom** when finished. Closing the launcher alone can leave services running.

## More tools for the week

**Include free resources** lets you [prepare a separate resource folder or import it into a private planner](free-resources.md). An independent reviewer must approve each publisher folder on each computer. No publisher comes approved. You can skip this step.

- **Learning tools** opens the [offline collection](desktop-tools.html). Try a weekly plan or evidence review. Save files outside the temporary browser before closing it. Open the saved file next time. Classroom results do not copy across automatically.
- **Office files** creates local documents. Bring a compatible editor. The shared editing trial needs separate setup.
- **Phones and family controls** lets an adult practise with test devices. It does not change your router or phone.

## Keep work safe

- [**Back up**](desktop-recovery.md) saves the family classroom, certificates and saved planner. Save a plan first. Use two private drives, one for encrypted copies and one for the recovery key and receipt. Keep your recovery phrase separately. There is no reset.
- Keep [offline evidence and original files](guides/recovery.md), Office attempts and settings separately. The family backup excludes the fictional example.
- On a clean, isolated replacement with RC10.2, choose **Restore my classroom** and select the two matching dated folders. Choose **Verify only** first. Keep the original server off. Recovery checks the accounts without opening the classroom. It stays stopped until you choose **Reopen classroom**. The app then checks both HTTPS addresses before sign-in. If the backup was made before creating an administrator, choose **Reopen classroom** in private and finish account setup. If a restore is interrupted, keep both backup folders and the partial installation intact. Use a fresh target for a new attempt. After restoring, check actual records with the [recovery checklist](recovery-check.html).
- **Updates** compares an extracted candidate kit. It cannot install or undo an update. Keep the original installer and a verified backup before changing versions.
- To remove the software, stop both classrooms first. Use Ubuntu’s software manager to remove only **Flask and Lamp RC10.2**. Removing packages leaves local user files and classroom storage behind. Keep them until recovery is confirmed.

[Send feedback](guides/feedback.md) with the edition, computer type, time taken, where you needed help and what happened. Leave out names, passwords, private links, work samples and files.

## Bring a backup from an earlier desktop release

See [supported earlier releases](desktop-recovery.md#earlier-desktop-backups), including RC9.2, RC10 and RC10.1 desktop builds.

This is a one-way trial on a clean destination. Use the two dated folders made by the original published desktop build. Keep the earlier installer, the source computer and both folders. Leave the source classroom off.

1. Open **Restore my classroom**. Select the matching backup and key folders and tick **Use an earlier desktop backup**.
2. Choose **Verify only** and enter the recovery phrase in the private prompt. A successful check means the files opened. You still need to check the restored records.
3. Select the earlier backup option again, choose **Restore on new computer** and read the confirmation. Leave the computer private until you have created or confirmed an administrator.
4. Reopen the classroom privately. Check the names, work, dates and quiz results against your originals. Open **Parent planner** to check the saved week. Keep evidence and original files separately.

**If recovery stops halfway**, keep the destination isolated and both backup folders unchanged. Use **Check backup** to verify the original copies. Start another attempt only on a fresh destination. Do not delete partial records or start a new classroom over them.

## For a helper checking signatures

Use the public key and fingerprint identified for that exact release. Check the fingerprint separately. A checksum cannot establish who published a file. Use the signature instructions in the matching release notes and confirm that the installer itself is listed as OK.

Helpers can [repeat the desktop checks](desktop-testing.md) before sharing a build.
