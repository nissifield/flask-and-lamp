# Maintainer handoff

For family instructions, [choose a guide](README.md). Use fictional records and a disposable project for all checks below. Keep personal records, machine names, logs and credentials out of reports.

## Review this development copy

For RC4, [prepare and verify a private review copy](rc4-review.md). Keep results for each revision separate from RC3.

- Start with [the latest review priorities](issue-review.md), [tested devices and limits](pilot-support.md) and [the review checklist](pilot-review.md). The [RC3 release review](release-candidate.md) applies to that earlier candidate.
- Keep [privacy review](review.md), [permissions](permissions.md), [package evidence](package-evidence.md) and independent trials open. The [optional workspace](workspace-validation.md) remains disabled.
- Keep results from the [earlier integration](https://github.com/nissifield/flask-and-lamp/pull/195) and [RC3](release-candidate.md) separate from the newer checks.

## Combined build under review

On 30 December 2026 we tested [b030c6f](https://github.com/nissifield/flask-and-lamp/tree/b030c6f353ca0051cef5ab580a686de441a60fd1) from [PR #206](https://github.com/nissifield/flask-and-lamp/pull/206). Record a fresh result for each later candidate. See the [host, phone and capacity results](pilot-support.md#where-the-evidence-applies).

**Installation and recovery.** The isolated Podman test started with an empty image store. Fedora denied the network helper access to a PID file in a custom cache location. Using the normal user runtime directory and overlay storage worked. No registry pull was needed to start the kit. The restored classroom had no external default route. It reopened the saved result and both learner profiles. A separate [upgrade and rollback](upgrade.md) between RC3 and this build took 97 seconds on copies with matching image versions. Test changed images and independent hardware separately.

**Known warning.** The pinned Kolibri image lacks `ip` and `ifconfig`. Its interface lookup logged a warning. Local lessons and the score check passed. Verify identity and synchronisation after moving to another host.

**Second client.** We used the [My Lamp classroom screen](../child/src/org/flaskandlamp/child/ClassroomActivity.java) in a disposable app with only internet permission. USB forwarded the two HTTPS ports to an isolated loopback project. The app trusted only the trial certificate. No phone-wide certificate was installed. A fictional learner reopened the 50% score, closed the classroom and reached sign-in again. We restarted both containers and repeated the test with the original certificate. Coach confirmed the same result on the laptop. We removed the temporary app, port mappings and classroom. This covers the screen and server together. Test pairing, Wi-Fi and [signed upgrades](android-upgrade.md) separately.

**Shared screens.** In an isolated Firefox and Orca session, the speech output included the short and mismatched passphrase prompts on the regional tools. The [educator session fix](https://github.com/nissifield/flask-and-lamp/issues/207) also produced the confirmation and reminder about downloaded copies. Use the [observer checks](family-trial.md#observer-checks) for a human listening test, TalkBack and real printing.

## Reproduce the family pilot

Use a disposable Linux x86-64 test account with Python 3.10+, rootless Podman, curl, OpenSSH client tools and a running systemd user session. The router simulation creates a temporary timer in that session. Use a machine with the Chromium system libraries installed. The classroom trial needs internet for downloads and free loopback ports 8080 and 8081. It creates its own project. Never run the trial against a household classroom.

From the repository root, run one command at a time. Stop on an error.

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
- **Browser checks** — Follow the [workflow for this branch](../.github/workflows/check.yml) for its images, test order and browser versions.
- **Phone and router** — [Read the prerequisites](family-appliance.md) before a separate [attended phone trial](android.md#attended-pixel-6-pro-check). Do not change a household network during a software check.

## Handoff after testing

Record the revision, task, environment, observed outcome and checks still needed. Mark emulators and simulated services explicitly. Use [safe reporting](private-sharing.md) and [private disclosure](../SECURITY.md) where appropriate.

Use the [open issue list](https://github.com/nissifield/flask-and-lamp/issues) for priorities. New teaching content and the reserved backlog items require explicit owner approval. Keep demonstration examples separate from claims about readiness for teaching.

[Earlier dated test notes](https://github.com/nissifield/flask-and-lamp/blob/a703989ea0376216cbf3a87ee7784d159c634c20/docs/handoff.md) preserve historical results. Use the current guides for setup and recovery.
