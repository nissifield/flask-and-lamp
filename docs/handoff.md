# Maintainer handoff

For family instructions, [choose a guide](README.md). Use fictional records and a disposable project for all checks below. Keep personal records, machine names, logs and credentials out of reports.

## What this branch covers

The [first run](first-run.md) covers the local classroom. The [private planner](parent-planner.md) controls network schedules. Use the [published RC9.1.1 preview](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc9.1.1) to evaluate teaching weeks and imported packs. Keep earlier releases away from newer planner data.

**Documentation check at `d775286`.** On a disposable HTTPS classroom, a fictional learner opened a book and submitted the quiz. The coach saw the same 100% result after restoring both volumes into a fresh Podman project on the same computer. Both ports verified against the original certificate. The original classroom restarted after the trial stopped.

Phone and router trials used specific builds and equipment. Repeat the relevant checks on the exact revision under review. Independent family testing, physical printing and replacement hardware still need verification.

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

[Earlier dated test notes](https://github.com/nissifield/flask-and-lamp/blob/d77528627c20ff02355ae312355a61a2bfec3d6e/docs/handoff.md) preserve historical results. Use the current guides for setup and recovery.
