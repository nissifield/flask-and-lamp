# Reviewing a first contribution

The maintainer coordinates scope, checks permissions and makes the merge decision. A contributor can report, review or propose changes from a fork without repository write access. A first contribution needs no change to access or branch protection.

## When someone offers help

1. Thank them and check the issue, linked PRs and relevant branches. Confirm the base branch with the maintainer. RC10.1 desktop work is on `development/rc101-maintenance`. Identify where the work exists and whether anyone else has started. If the issue is closed, offer an independent review with one question to answer.
2. Agree on a small outcome, base branch and a way to test it. [Confirm permissions for any submitted material](permissions.md#before-accepting-a-contribution) under [#29](https://github.com/nissifield/flask-and-lamp/issues/29) before accepting it. Check code against AGPL-3.0-only and original lessons and documentation against CC-BY-SA-4.0. Hold patches with unresolved rights.
3. Keep coordination on the issue. Note who is working on it before starting overlapping work, including work by an AI assistant. Use `good first issue` for a bounded task with a tested starting point and `help wanted` for a defined gap. Leave room for the volunteer to choose or step back.

A useful invitation for an already completed task might read like this.

> Thanks for offering to help. The inventory check is included with the published RC10.1 source. Would you like to [run it independently](../CONTRIBUTING.md#review-the-materials-inventory) and check whether the two kits contain the expected files? A short report of what you checked is enough. No patch or household setup is needed.

## Before approving a workflow run

A first-time fork may need [GitHub Actions approval](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/approve-runs-from-forks). This allows the submitted code to execute. Inspect the exact revision first, including scripts invoked by tests, actions, dependency changes, containers and generated files. Recheck new commits. Keep credentials, household devices, personal runners and live services out of the run. Stop and seek another review if the behaviour is unclear.

## Before merging

- Check the base branch, family task and full diff. Keep sensitive details out of reviews and follow [private reporting](../SECURITY.md) if needed. Check teaching sources, answer guides, print output and attribution where relevant.
- Reproduce the change with fictional data. Ask for focused changes and explain why. For access, recovery or child privacy changes, seek an independent review and document remaining limitations.
- On `main`, confirm the current head is up to date, review conversations are resolved and all three required GitHub Actions checks pass. The jobs are `android`, `podman (ubuntu-24.04)` and `podman (ubuntu-24.04-arm)`. The zero-approval setting allows a sole maintainer to merge after review. The RC10.1 workflow also runs a [desktop job](desktop-testing.md). Check its result before accepting a desktop change.
- Thank the contributor using their GitHub handle. Record checks and remaining gaps on the issue. Only close it when the agreed acceptance criteria are met. Use a reference such as `Refs #40` for partial work.

Keep licence decisions, releases, production changes and elevated access separate from accepting a contribution.
