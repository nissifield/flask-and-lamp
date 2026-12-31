# Backup and recovery

[All guides](README.md) · Development preview

**Computer already failed?** Keep every surviving copy. [Recover on another computer](#recover-on-another-computer) using the instructions from the version that made the backups. Never start a blank classroom to recover records.

## Keep each learner’s work

1. Keep paper work in a dated folder. Copy original photographs, scans and other files to protected storage.
2. In the [offline organiser](../evidence-review.html), check **Current learner**. Choose **Add sample** or **Keep private draft** for work still in the form. Open **Protect or reopen a backup with pictures**.
3. Enter a unique passphrase of at least 14 characters twice. Store it separately. There is no reset. To keep pictures, tick **Include this learner’s attached pictures and descriptions**. Keep originals even when you include the resized pictures.
4. Choose **Save encrypted backup**. Find the downloaded `.lamp` file. It includes this learner’s entries and private notes, even outside the review dates. If the file is missing, keep the tab open and try again.
5. Keep the original tab open. In a fresh organiser tab, select the file, enter the passphrase in the first box and choose **Open as a separate learner**. Check a date, observation and any expected picture.
6. Return to the first tab. If the copy is complete, choose **I reopened and checked this learner’s copy** when offered. Repeat for each learner marked **check copy** before leaving. Your browser might close without warning.

Keep another protected copy away from the computer. To [check a group of files](../recovery.md#check-separate-files), make a private receipt from the originals **before** copying them. A matching receipt cannot tell you whether you left something out or whether the passphrase works.

### Which file should I open?

| What you saved | Where to use it |
| --- | --- |
| Encrypted `.lamp` backup | Reopen one learner in the organiser as above. Pictures are optional. |
| Encrypted `.lamp-family` draft | [Reopen the family demo](../educator-demo.md#before-changing-learner-or-location). Keep the lesson and work samples separately. |
| Encrypted `.lamp-plan` draft | In the [Victorian subject planner](../victoria-plan.html), choose **Save or reopen an encrypted draft**. Keep Word edits separately. |
| Encrypted `.lamp-state` draft | In a fresh [state or territory worksheet](../state-review.html), choose **Save or reopen both drafts**. Check the location and both application and progress answers. |
| Evidence JSON | In the organiser, use **Save or reopen a private working file**. Anyone with this file can read private notes. It omits pictures. |
| Review PDF | Read the selected pages in a PDF reader. Recover the editable record from a working file or backup. |
| Editable practice PDF | [Reopen an unchanged practice download](parent.md#correct-a-practice-pdf). |
| Office document, spreadsheet or slides | Protect the original and every edit separately. Reopen each in your desktop app. A planner fingerprint cannot restore the file. |

## Back up a classroom and planner

**Ubuntu desktop app.** Follow the [published RC9.1.1 guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.1.1/docs/desktop-install.md) or the [RC10.1 desktop recovery guide](../desktop-recovery.md). Save a family plan first. **Back up** covers the family classroom, certificates and saved planner. It excludes the fictional example. Keep the two dated folders on separate private drives, store the recovery phrase separately and check the copies with **Verify only**. Save offline files separately.

**Source or USB setup.** Ask the person who runs the computer to [check what needs protecting](../recovery.md#where-are-our-records). A planner on its own needs a [planner backup](../parent-planner.md#encrypted-planner-snapshot).

### Make and check the three copies

For the default source or USB classroom and planner, [check both destinations and make three encrypted copies](../recovery.md#make-the-three-copies). Check the backup drive and separate receipt location **before stopping the classroom**. Keep both connected until copying finishes.

The copies cover the classroom, certificate storage and saved planner. Keep offline files, login details, the public certificate and device settings separately.

Keep the four-line receipt apart from the backup drive. It is different from the receipt for your offline files. [Test all three copies with the recovery key](../recovery.md#check-the-three-copies-before-restoring). That key cannot unlock a browser draft.

## Recover on another computer

Practise with fictional records first. For the installed Ubuntu app, use **Restore my classroom** on a fresh computer following [the desktop guide for your version](../release-candidate.md). Keep the original classroom off.

For a source or USB installation, [stage a restore](../recovery.md#stage-on-a-replacement-host) and [compare the records in isolation](../recovery.md#isolated-comparison). Keep the original classroom off while its copy runs.

Use the [before-and-after checklist](../recovery-check.md). In the downloaded folder, open [the offline results page](../recovery-check.html) to mark each check and print a private copy. Open a book, check lesson completion and compare the quiz score, moved activity and both attempts at a task. Reopen each learner’s separate backups, drafts and original photos.

For Office files, [match each version to the right learner and attempt](../recovery.md#check-office-files). Check the contents privately. If a file is missing or only an older version opens, keep every copy and stop before switching computers.
