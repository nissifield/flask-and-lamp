# Administrator guide

[All guides](README.md) · Development preview

**Already have a classroom?** [Return to it](#return-to-the-classroom). Never start a new installation to fix a missing score or a sign-in problem.

For a [paper activity](parent.md), skip installation. For a classroom trial, use fictional accounts on a spare computer.

## Try the Ubuntu desktop app

Follow the [published RC9.1.1 guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.1.1/docs/desktop-install.md) or the [RC9.2 development guide](../desktop-install.md). The launcher opens a temporary Firefox window. Stop on any certificate warning. Skip the manual certificate setup below.

- **Try a fictional example** opens the sample classroom and its own planner. Pause screen sharing before choosing a username and **Show for 30 seconds**. Press **Escape** to hide the password. Submit the quiz as `learner`, sign out, then check the score as `parent` under **Coach → Quizzes**.
- **Start a blank classroom** creates a separate family classroom. Choose **Open classroom → Group learning**. Finish the first administrator account privately. Turn off guest access and self-registration. Use **Parent planner** for this classroom.
- **Back up** protects the family classroom, its certificates and saved planner. The fictional example is excluded. [Check what to keep separately](recovery.md#back-up-a-classroom-and-planner).

Sign out and close the temporary Firefox windows. Choose **Stop example** or **Stop classroom** to stop the corresponding services. Closing the launcher alone can leave them running.

## Install on one computer

**Source folder or verified USB kit only.** Use this separate setup when a helper is managing the classroom from a project folder.

1. Follow the [Ubuntu checklist](../ubuntu-setup.md). For guided recovery, use a Git checkout or a [verified portable kit](../portable-kit.md). The ordinary source ZIP is enough for offline practice.
2. Follow [Open your first classroom](../parent-setup.md). Choose **Try the demo** for sample logins, books and a quiz. Choose **Blank classroom** to set up your own administrator and import materials. The portable ZIP offers only the blank option. The private offline desktop installer follows the [desktop guide](../desktop-install.md).
3. Keep the setup window open for the certificate check. Keep login files, passwords and private links off shared screens.

## Check the certificate before signing in

For the source or USB setup, use the [Firefox instructions](../first-run.md#trust-this-classroom) to create a separate **School** profile. Compare the entire SHA-256 fingerprint with the one shown during setup before trusting the public certificate. Confirm the match in the wizard before opening the classroom in School. If you cannot verify it or the browser warns you, stop and [check the certificate](../classroom-https.md#check-the-public-certificate).

## Check the accounts and first result

In the source demo, [submit the practice quiz](../first-run.md#see-a-first-result) as `learner`. Sign out. As `parent`, check **Coach → Quizzes** for **Sample Learner**. Sign out again. The blank classroom has no practice accounts.

[Practise recovery](recovery.md) while you still have the original. For the source demo, check the same learner and score in the recovered classroom. For a classroom you set up yourself, check your account and any lessons you imported.

## Return to the classroom

**Ubuntu desktop app.** Open the original launcher in the same Linux account. Choose **Reopen fictional example** for the sample score or **Reopen classroom** for your family accounts. If a saved classroom is missing, stop. Keep its files and follow [the guide for your version](../release-candidate.md).

**Source or USB setup.** Use the original Linux account and folder. [Check the return message](../parent-setup.md#come-back-tomorrow). **Welcome back** is for your own accounts. **Demo classroom ready** is for saved sample logins. Check the trusted fingerprint in School and use your current password.

**Finish setting up** means there are no accounts. Continue only for an intended blank classroom. If expected demo logins or storage are missing, or setup starts again, stop. Keep the original files and certificate and follow [Return or recover](../first-run.md#return-or-recover).

Before changing versions, [check compatibility and back up](../upgrade.md). For a second device on a source installation, use the separate [home network guide](../classroom-https.md).
