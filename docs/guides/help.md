# Troubleshooting

[All guides](README.md) · Development preview

**Save open work first.** Keep the original folder, accounts, certificates and backups. Never delete classroom storage or install a new classroom over an existing one.

## I can’t find a lesson or result

**I see code.** If you downloaded a ZIP, extract the whole folder. Open `docs/start-here.html` in a browser.

**The score is missing.** Only a submitted classroom quiz creates a quiz result. Sign out of the learner account. As the parent, check the class and learner under **Coach → Quizzes**. Leave missing results unscored.

**The plan is missing.** Use the original Linux account. In the Ubuntu app, check whether you saved it in the fictional example or in **Parent planner**. For an expired link from a terminal session, save work, stop the planner with Ctrl+C and [start a new session](../parent-planner.md#open-a-private-session). Stop if the expected profile is missing.

**An activity is missing.** Check **Sheet for** and **Show**. Clear **Essentials only** to include optional work. To schedule a [saved lesson](materials.md#try-an-educators-lesson-pack), use **Plan this lesson**, then **Add to week**.

## I can’t save or print

**The sample vanished.** Check **Current learner** and **Show all dates**. Work kept only in a closed tab may be lost.

**The backup won’t open.** Check [which file you have](recovery.md#which-file-should-i-open). For a `.lamp` file, use the first passphrase box only. Keep the original and try a known good copy.

**The practice PDF won’t reopen.** Choose the [unchanged download](parent.md#correct-a-practice-pdf). A printed PDF or a file saved again in another app may no longer work. Choose **Return to this form** to keep your current answers.

**A picture is missing.** Evidence JSON omits pictures. Reopen a backup saved with pictures or attach the original JPEG or PNG, up to 4 MiB. Add a description. Check the previous picture after a failed replacement.

**Print is unavailable.** Complete the draft. Tick a sample within the dates, review the copy and confirm privacy. Choose **Print or save PDF**. Check the paper size and turn off browser headers and footers.

**The wrong learner appears.** Stop. Cancel the print job and check the learner, dates and selection. Remove unwanted downloads and collect printed pages.

## I can’t connect

**Installed Ubuntu app.** Use the original launcher and Linux account. **Retry setup** resumes an interrupted blank setup. **Check and repair** checks the original family services. If a certificate warning appears, a previous classroom disappears or a restore stops halfway, stop and keep all files. Follow [the desktop guide for your version](../release-candidate.md).

**Certificate warning in a source or USB setup.** Stop before signing in. Check the address, clock and Firefox profile. Ask the administrator to [verify the certificate](administrator.md#check-the-certificate-before-signing-in). Never bypass the warning.

**Source or USB classroom unavailable.** Use the original account and folder. Follow [the restart steps](administrator.md#return-to-the-classroom). For a 502 error, interrupted setup or missing storage, see [Return or recover](../first-run.md#return-or-recover).

**A second device won’t connect.** `localhost` means the device you’re using. Ask the administrator for the [verified home network address](../classroom-https.md#open-the-classroom).

## Ask for help safely

If someone can see another person’s records, stop testing and [report it privately](https://github.com/nissifield/flask-and-lamp/security/advisories/new). For an ordinary [bug report](https://github.com/nissifield/flask-and-lamp/issues/new/choose), use [fictional details](../private-sharing.md). Omit names, work samples, passwords, logs and private links.
