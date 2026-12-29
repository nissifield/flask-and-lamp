# Administrator guide

[All guides](README.md) · Family Preview RC2

These steps install the **RC2 demonstration classroom** with three practice accounts. Use a spare computer. For a paper activity, start with the [parent guide](parent.md).

**Already have a classroom?** Keep the original Linux account, folder and files. [Return to the local classroom](#return-to-the-classroom) or follow your original network setup. Never run a new installation to fix a missing score or a sign-in problem.

## Install on one computer

1. Start with the [Ubuntu setup checklist](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/ubuntu-setup.md). It covers Ubuntu Desktop 24.04 on an Intel or AMD 64-bit computer. Budget 4 GiB of memory and 20 GiB of free storage for a small trial, plus backup space. These are estimates. Stay online for setup.
2. Use the checklist’s Git command to download RC2. Keep the resulting `lamp-rc2` folder. Guided recovery in RC2 needs the version information in Git.
3. In that folder, finish the tool and storage checks. Compare the revision with the [RC2 release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc2). Stop if it differs or a check fails.
4. Use your regular Linux account. Open Terminal in that folder. Run this command without `sudo`.

   ```sh
   python3 classroom/start.py
   ```

5. Choose **2**. Type `START` only for a new classroom. Press Enter with the prompt empty to cancel. Keep the terminal open while setup downloads the books and creates three accounts.

Look for **Verified both HTTPS ports** and wait for the sign-in instructions. If setup stops, run the same command again and use **3** to check the interrupted installation. [Return or recover](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/first-run.md#return-or-recover) explains when it is safe to retry.

## Check the certificate before signing in

The certificate helps your browser recognise this classroom. Its fingerprint is the long code beside **SHA-256** in the terminal.

1. In Firefox, open `about:profiles`. Create a **School** profile and launch it in a new browser. Keep your usual profile as the default. Use School only for this classroom because the trusted authority can issue certificates for other sites too.
2. In School, open **Settings → Privacy & Security → Certificates → View Certificates → Authorities → Import**. Select only `~/.local/share/flask-and-lamp/classroom.crt`.
3. View the details before trusting it for websites. Compare all 32 pairs of fingerprint characters with the terminal. If you cannot see the file or verify a match, cancel and [check the public certificate](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/classroom-https.md#check-the-public-certificate).
4. After an exact match, save the fingerprint for future checks and allow website trust in School. Open `https://localhost:8080/` on the classroom computer. **Stop on any browser warning.**

When the trial ends, [remove the classroom authority](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/classroom-https.md#open-the-classroom) from each School profile you are retiring.

## Check the accounts and first result

In Ubuntu Files, press **Ctrl+L** and open `~/.local/share/flask-and-lamp/accounts.json` privately. It contains all three initial passwords. It keeps the original passwords even after they change. Never share this file or its contents in a support request. Give each person only their own login.

Choose **Open classroom** to enter Kolibri, the service that saves lesson progress. The starter has already created the **Family** class.

1. Sign in as `learner`. Open **The Good Samaritan**, complete the activity and try the book. Submit the quiz beginning **Who is my neighbor?** Note the score. Sign out and wait for the username screen.
2. Sign in as `parent`. Open **Coach → Quizzes**, select the quiz and check that **Sample Learner** has the same score. Sign out.
3. Reserve `admin` for account and classroom changes. To practise adding a second learner, sign in as `admin`, open **Facility → Users**, create a fictional learner and skip optional personal details. Under **Facility → Classes**, enrol them in **Family**. Sign out and check their lesson access using their login. Sign out again.

**Who can see the work?** A coach can see every learner in their classes. Administrators have wider access. Use separate installations for independent households. Keep private work out of the shared resource library.

Before ending the trial, [back up and test the copies](recovery.md). Check the saved score after reopening the classroom.

## Return to the classroom

For this default one-computer setup, run `python3 classroom/start.py` in the original folder. Choose **3** to check a running classroom. Compare the terminal’s fingerprint with your original record before opening `https://localhost:8080/` in School.

To pause, first save work and sign everyone out. Run this in the original folder.

```sh
podman-compose -f compose.yaml -f compose.https.yaml stop
```

To resume after that pause, run the following command, wait for startup, then use **3** again.

```sh
podman-compose -f compose.yaml -f compose.https.yaml start
```

Check the same lesson and score. Imported lessons work without internet while the classroom is running.

## Maintain or extend the classroom

- For **routine checks**, choose **5** in the start menu to check local services, storage and backup information. It checks `~/private-backups` by default. A recent file still needs a [restore test](recovery.md).
- Before connecting **another computer**, back up first. Follow the [home network instructions](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/classroom-https.md#switch-an-existing-classroom) for both ports, 8080 and 8081. Use those instructions for future starts after changing the address. Transfer only the public certificate and verify it against the original terminal. Never forward these ports to the internet.
- **Before an update**, keep the old version, test recovery separately and follow the [upgrade checks](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/upgrade.md). Older software may reject newer records. After a change, check the certificate, score, saved plan and a picture before resuming lessons.

[Parent guide](parent.md) · [Learner guide](learner.md) · [Educator guide](educator.md)
