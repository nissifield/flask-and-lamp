# Maintainer handoff

For family instructions, [choose a guide](README.md). Use fictional records and a disposable project for all checks below. Keep personal records, machine names, logs and credentials out of reports.

## Review this development copy

Keep [RC9.1.1](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc9.1.1) and [published RC9.2](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc9.2) results separate. Record the full commit, package version and installation method. For manual setup use [the source wizard](parent-setup.md). The [Office trial](office-start.html) is optional.

**RC9.2 desktop review, 31 December 2026.** [a80d491](https://github.com/nissifield/flask-and-lamp/tree/a80d4910a50cce5d0c9c3bb2fc3607d5e68422d2) passed [four hosted jobs](https://github.com/nissifield/flask-and-lamp/actions/runs/52870263847). Disposable Ubuntu guests exercised launcher protection, earlier backup imports, interrupted restores and keyboard navigation at two scales. Restored services stayed stopped until **Reopen classroom**. Repeat [desktop checks](desktop-testing.md) on the package being reviewed.

These checks used fictional data. A previous submitted score was absent from the earlier backup samples. Still check an actual saved result, independent setup, physical printing, screen readers and recovery on replacement hardware. Keep the offline USB experiment private.

- Check [the latest review priorities](issue-review.md), [tested devices and limits](pilot-support.md), [the review checklist](pilot-review.md) and [the release guide](release-candidate.md).
- Keep [privacy review](review.md), [permissions](permissions.md), [package evidence](package-evidence.md) and independent trials open. The [optional workspace](workspace-validation.md) remains disabled.
- Keep results from the [earlier integration](https://github.com/nissifield/flask-and-lamp/pull/195) and [RC3](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc3) separate from the newer checks.

## Ubuntu restart and recovery rehearsal

On 30 December 2026 we used [b708196](https://github.com/nissifield/flask-and-lamp/tree/b708196b1d75c41e7f3cee997e5e1dbdc6d29400) with fictional data. Two Ubuntu Server 24.04.5 LTS virtual machines on one laptop each had three x86-64 processors, 5 GiB memory, rootless Podman 4.9.3 and podman-compose 1.6.0. Chromium on the laptop used loopback forwarding and a temporary trust profile.

1. **Start and return.** A clean installation passed the computer check. We chose the demo, completed a lesson, opened a book and confirmed a 50% quiz result in Coach. After a full guest restart without internet, we started the existing containers manually and chose option 3. Both ports used the original certificate. The lesson, book and score were still available.
2. **Back up.** With the receipt drive missing, the check stopped before downtime and wrote no files. With two temporary filesystems mounted, the check passed. We stopped the classroom and made three encrypted copies and a separate receipt. We kept the matching test key and original certificate separately.
3. **Replace the host.** With the first guest off, a second guest had no classroom images, containers or volumes. We loaded the matching private kit offline. An older plan failed the comparison before staging created any volumes. The current copy restored both learners, the changed week and two attempts. We opened the completed lesson and the book, confirmed the same score in Coach and signed out.

This exercise used virtual storage. Test the [separate evidence files](recovery-check.md) and an independent recovery on physical equipment before relying on either. Repeat the test for each candidate. The [RC4 tracker](https://github.com/nissifield/flask-and-lamp/issues/213) records later runs.

## Earlier combined build review

On 30 December 2026 we tested [b030c6f](https://github.com/nissifield/flask-and-lamp/tree/b030c6f353ca0051cef5ab580a686de441a60fd1) from [PR #206](https://github.com/nissifield/flask-and-lamp/pull/206). Record a fresh result for each later candidate. See the [host, phone and capacity results](pilot-support.md#where-the-evidence-applies).

**Installation and recovery.** The isolated Podman test started with an empty image store. Fedora denied the network helper access to a PID file in a custom cache location. Using the normal user runtime directory and overlay storage worked. No registry pull was needed to start the kit. The restored classroom had no external default route. It reopened the saved result and both learner profiles. A separate [upgrade and rollback](upgrade.md) between RC3 and this build took 97 seconds on copies with matching image versions. Test changed images and independent hardware separately.

**Known warning.** The pinned Kolibri image lacks `ip` and `ifconfig`. Its interface lookup logged a warning. Local lessons and the score check passed. Verify identity and synchronisation after moving to another host.

**Second client.** We used the [My Lamp classroom screen](../child/src/org/flaskandlamp/child/ClassroomActivity.java) in a disposable app with only internet permission. USB forwarded the two HTTPS ports to an isolated loopback project. The app trusted only the trial certificate. No phone-wide certificate was installed. A fictional learner reopened the 50% score, closed the classroom and reached sign-in again. We restarted both containers and repeated the test with the original certificate. Coach confirmed the same result on the laptop. We removed the temporary app, port mappings and classroom. This covers the screen and server together. Test pairing, Wi-Fi and [signed upgrades](android-upgrade.md) separately.

**Shared screens.** In an isolated Firefox and Orca session, the speech output included the short and mismatched passphrase prompts on the regional tools. The [educator session fix](https://github.com/nissifield/flask-and-lamp/issues/207) also produced the confirmation and reminder about downloaded copies. Use the [observer checks](family-trial.md#observer-checks) for a human listening test, TalkBack and real printing.

## Reproduce the family pilot

Use a disposable Linux x86-64 test account with Python 3.10+, rootless Podman, curl, OpenSSH client tools and a running systemd user session. The router simulation creates a temporary timer in that session. Use a machine with the Chromium system libraries installed. The classroom trial needs internet for downloads and free loopback ports 8080 and 8081. It creates its own project. Never run the trial against a household classroom.

Use the matching Git checkout for this trial. The portable kit omits GitHub workflows and has its own [offline checks](portable-kit.md#how-to-check-a-build). From the repository root, run one command at a time. Stop on an error.

```sh
tools=$(mktemp -d)
python3 -m venv "$tools"
. "$tools/bin/activate"
python -m pip install playwright==1.66.1 podman-compose==1.6.0
python -m playwright install --only-shell chromium
export FLASK_LAMP_ENGINE=podman
python tests/pilot.py
```

Check that the learner can open the activity and that the coach sees the saved result after recreation. A running service alone cannot confirm that work survived.

- **Classroom access** — [Check both HTTPS ports and the original issuer](classroom-https.md#rehearse-with-fictional-accounts).
- **Browser checks** — Follow `.github/workflows/check.yml` in that checkout for its images, test order and browser versions.
- **Phone and router** — [Read the prerequisites](family-appliance.md) before a separate [attended phone trial](android.md#attended-pixel-6-pro-check). Do not change a household network during a software check.

## Handoff after testing

Record the revision, task, environment, observed outcome and checks still needed. Mark emulators and simulated services explicitly. Use [safe reporting](private-sharing.md) and [private disclosure](../SECURITY.md) where appropriate.

Use the [open issue list](https://github.com/nissifield/flask-and-lamp/issues) for priorities. New teaching content and the reserved backlog items require explicit owner approval. Keep demonstration examples separate from claims about readiness for teaching.

[Earlier dated test notes](https://github.com/nissifield/flask-and-lamp/blob/a703989ea0376216cbf3a87ee7784d159c634c20/docs/handoff.md) preserve historical results. Use the current guides for setup and recovery.
