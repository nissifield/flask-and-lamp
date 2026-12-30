# Administrator guide

[All guides](README.md) · Development preview

**Already have a classroom?** [Return to it](#return-to-the-classroom). Never start a new installation to fix a missing score or a sign-in problem.

For a [paper activity](parent.md), skip installation. For a classroom trial, use fictional accounts on a spare computer.

## Install on one computer

1. Follow the [Ubuntu checklist](../ubuntu-setup.md). For guided recovery, use a Git checkout or a [verified portable kit](../portable-kit.md). The ordinary source ZIP is enough for offline practice.
2. Follow [Open your first classroom](../parent-setup.md). Choose **Try the demo** for sample logins, books and a quiz. Choose **Blank classroom** to set up your own administrator and import materials. The portable kit offers only the blank option.
3. Keep the setup window open for the certificate check. Keep login files, passwords and private links off shared screens.

## Check the certificate before signing in

Use the [Firefox instructions](../first-run.md#trust-this-classroom) to create a separate **School** profile. Compare the entire SHA-256 fingerprint with the one shown during setup before trusting the public certificate. Confirm the match in the wizard before opening the classroom in School. If you cannot verify it or the browser warns you, stop and [check the certificate](../classroom-https.md#check-the-public-certificate).

## Check the accounts and first result

In the demo, [submit the practice quiz](../first-run.md#see-a-first-result) as `learner`. Sign out. As `parent`, check **Coach → Quizzes** for **Sample Learner**. Sign out again. The blank classroom has no practice accounts.

[Practise recovery](recovery.md) while you still have the original. Check the same learner and score in the recovered demo. For a classroom you set up yourself, check your account and any lessons you imported.

## Return to the classroom

Use the original Linux account and folder. [Check the return message](../parent-setup.md#come-back-tomorrow). **Welcome back** is for your own accounts. **Demo classroom ready** is for saved sample logins. Check the trusted fingerprint in School and use your current password.

**Finish setting up** means there are no accounts. Continue only for an intended blank classroom. If expected demo logins or storage are missing, or setup starts again, stop. Keep the original files and certificate and follow [Return or recover](../first-run.md#return-or-recover).

Before changing versions, [check compatibility and back up](../upgrade.md). For a second device, use the separate [home network guide](../classroom-https.md).
