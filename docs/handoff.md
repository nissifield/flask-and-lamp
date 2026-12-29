# Maintainer handoff

For family instructions, [choose a guide](README.md). Use fictional records and a disposable project for all checks below. Keep personal records, machine names, logs and credentials out of reports.

## Review this development copy

- Start with [the latest review priorities](issue-review.md), [tested devices and limits](pilot-support.md) and [the review checklist](pilot-review.md). The [RC3 release review](release-candidate.md) applies to that earlier candidate.
- [Integration trial a703989](https://github.com/nissifield/flask-and-lamp/pull/195) combines planning, regional worksheets, setup and recovery. The [x86-64 checks](https://github.com/nissifield/flask-and-lamp/actions/runs/52455589714/job/162271922556) include 43 suites in Chromium, Firefox and WebKit. The ARM runner did not establish physical Raspberry Pi performance.
- [Recovery rehearsal](https://github.com/nissifield/flask-and-lamp/issues/107) checked the saved issuer, fictional 50% result and a two-learner planner in a fresh project on the same host. The [upgrade trial](https://github.com/nissifield/flask-and-lamp/issues/26) used the same classroom images. An earlier planner refused the newer activity times. Keep matching backups before upgrading.
- Physical printing, spoken accessibility, independent family use and replacement hardware remain open. Check [permissions](permissions.md) and [package evidence](package-evidence.md) before distribution. The [optional workspace](workspace.md) is a design and test project. Keep it disabled.

**Documentation check at `a703989`.** A blank HTTPS classroom reopened at first setup in a fresh Podman project on the same host. Both ports verified against the original certificate after restoring both volumes. This check did not use learner accounts.

## Combined build under review

This branch joins the family preview through [#205](https://github.com/nissifield/flask-and-lamp/pull/205) and the public branch at `e5f33ef`. It keeps the newer classroom routes, planner, corrected worksheets and themes, plus the public demonstration downloads. [Choose checks by family task](issue-review.md). The earlier pull requests overlap. Compare commit ancestry and file changes before applying an older patch.

On the integrated development build, the isolated HTTPS rehearsal retained the original issuer, matching planner and fictional 50% result after a restore to a separate project. A stale planner stopped staging. Both projects ran on one Linux host. The classroom logged a missing `ip` command during initialisation. The network isolation and browser checks passed. Recheck on different equipment.

The permission-free Pixel 6 Pro test apps passed the parent planner and My Lamp rehearsals and were removed. They do not establish release signing, a managed device upgrade, remote controls or independent TalkBack use. The [workspace](workspace-validation.md) stays disabled. The local office round trip and isolated file restore checks do not prove live editing, moderation or hardware requirements.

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
