# Troubleshooting

[All guides](README.md) · Family Preview RC2

**Save open work first.** Keep the original folder, accounts, certificates and backups. Never delete classroom storage or run the starter again to fix an existing classroom.

## I can’t find a lesson or result

**I see code instead of a lesson.** Download the [RC2 source ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc2.zip). Extract everything. Open `docs/start-here.html` from that folder in a browser. Keep the other folders beside it.

**The score is missing.** Check whether the learner used public practice, paper or a signed-in classroom quiz. Only the submitted classroom quiz creates a quiz result. Check the learner and class. Sign out before switching accounts. As the parent, open **Coach → Quizzes**. Leave a missing result unscored.

**The plan is missing.** The private planner opens separately from the classroom. Use the same Linux account as before. If the one-use link has expired, close the old planner process after saving and [start a new session](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#open-a-private-session). Stop if an expected household profile is missing.

## I can’t save or print

**The sample vanished.** Keep the original tab open if possible. Check **Current learner** and **Show all dates**. If you closed the tab, [reopen a saved file](recovery.md). Work kept only in a closed tab may be lost.

**The picture is missing.** A JSON working file omits pictures. Check the original image or reopen a backup saved with pictures. Use a JPEG or PNG up to 4 MiB and add a description. After a failed replacement in RC2, check the previous picture before saving.

**Print is unavailable.** Finish any private draft. Select a sample within the dates, review the copy and tick the privacy confirmation. Use **Print or save PDF** on the page. After editing, check your choices again. For a cut-off worksheet, match the paper size and turn off browser headers and footers.

**The wrong learner appears.** Stop before saving or printing. Cancel the print job. Check the learner, dates and selection. Remove any unwanted downloads and collect printed pages. Keep private notes and backup files with the adult.

## I can’t connect

**There’s a certificate warning.** Stop before signing in. Check the address, clock and Firefox profile. Ask the administrator to [verify the certificate](administrator.md#check-the-certificate-before-signing-in). Never bypass the warning.

**The classroom is unavailable.** Try a paper lesson. On the original computer, use the original folder and account. Run `python3 classroom/start.py` and choose **3**. A stopped classroom needs its original start instructions. For a 502 error, interrupted setup or missing storage, follow [Return or recover](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/first-run.md#return-or-recover).

**A second device won’t connect.** The address `localhost` means the device you’re using. Ask the administrator whether [home network access](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/classroom-https.md#open-the-classroom) is set up. Use the verified classroom address on the trusted network.

## Ask for help safely

For an ordinary [bug report](https://github.com/nissifield/flask-and-lamp/issues/new/choose), include the version, device type, browser, steps with invented data and what you expected. Omit names, work samples, passwords, screenshots, logs and private links. If someone can see records they should not see, stop testing and [report it privately](https://github.com/nissifield/flask-and-lamp/security/advisories/new).
