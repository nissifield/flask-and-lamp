# Contributing to Flask and Lamp

Welcome. Parents, educators, designers and developers all have a place here. A clear account of where you got stuck can be as useful as a patch. You can help without installing the classroom or using AI.

## Pick a first task

For feedback from home or a teaching group, use the [three-sentence guide](docs/guides/feedback.md).

| If you have… | Try this | Tell us |
| --- | --- | --- |
| Five minutes | Open [A picnic for everyone](materials/practice/picnic-for-everyone.pdf) in A4 print preview. | Can you read the instructions and write an answer without clipping? Give the page, paper size and whether you used preview or a printer. See [#40](https://github.com/nissifield/flask-and-lamp/issues/40). |
| A keyboard and a browser | Follow the [first lesson](docs/first-run.md) instructions as far as you can without setting up a real classroom. Zoom in and follow the links with Tab and Enter. | Where did focus go? Which step was difficult to find? See [#30](https://github.com/nissifield/flask-and-lamp/issues/30). |
| Git and Python 3.10+ | [Review the materials inventory](#review-the-materials-inventory) on the branch you are testing. | Which check did you run, what did it cover, and what could it miss? |

[Search existing issues](https://github.com/nissifield/flask-and-lamp/issues) and [pull requests](https://github.com/nissifield/flask-and-lamp/pulls) first. Add a finding to an existing discussion or [open a report or suggestion](https://github.com/nissifield/flask-and-lamp/issues/new/choose). For a closed task, link any new, reproducible gap back to the original.

**Everything you post here is public.** Use invented examples. Leave out learner work, names, photos, screenshots, raw logs, account files, backups, private links, keys and household network details. If a defect might reveal data or bypass a control, stop and [report it privately](SECURITY.md).

## Agree on a change

For a larger change, comment before starting so volunteers and maintainers can avoid duplicating work. A short note works well.

> I’d like to check the picnic worksheet on A4. I’ll check whether the printed page leaves room to draw twelve slices and report any differences. Is someone already doing this?

We welcome families of all beliefs. Respect the project’s Christian inspiration, clearly identify faith-specific material and follow our [code of conduct](CODE_OF_CONDUCT.md). For a teaching correction, identify the resource, edition, activity and suggested answer. Include your reasoning and check related adult and learner pages.

**[Contribution terms](docs/permissions.md#before-accepting-a-contribution)** · Submit original software under AGPL-3.0-only and original documentation and teaching material under CC-BY-SA-4.0. Keep ownership of your work. Confirm that you have permission for the applicable terms. Identify borrowed parts, creators, source links, licence terms, changes and any required credits. Discuss artwork and other exceptions before submission. Keep unresolved material out of the patch. See [#116](https://github.com/nissifield/flask-and-lamp/issues/116).

## Review the materials inventory

Use `main` to check the downloads available to families. For a preview review, replace `main` with `development/family-roadmap` in the clone command. The kits can differ between branches. Start in a folder where you can create a new checkout.

```sh
git clone --single-branch --branch main https://github.com/nissifield/flask-and-lamp.git lamp-review
cd lamp-review
git rev-parse --short HEAD
python3 -B tests/review_inventory.py
```

The script checks the committed revision, including printable files, offline kit contents, app versions and classroom image pins. It ignores uncommitted material edits. It checks static local file links and HTML section IDs inside each kit without contacting external websites.

For an independent check, extract `materials/pilot/bridge-kit.zip`, disconnect from the internet and open `docs/bridge-pilot.html` inside the extracted folder. Follow a link to a worksheet and compare the page you see with the link text. Report the branch, short revision and a brief finding in your own words. An automated check can miss a link to the wrong worksheet. It cannot establish teaching quality or reuse rights.

## Send a pull request

1. Fork the repository on GitHub. Create a short-lived topic branch in your fork from the agreed base. No collaborator access is needed.
2. Target **`main`** for changes to published printables, offline kits, setup and documentation. For the weekly planner and other preview-only work, confirm **`development/family-roadmap`** with the maintainer and use that branch as both your starting point and PR base.
3. Keep one purpose per PR. Check your public commit name and [email privacy settings](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address) before committing. Stage specific files, check `git diff --cached` and run `git diff --cached --check`. Check generated files and their metadata too. Push only your topic branch to your fork.
4. Open a PR to the agreed base. Link the issue, explain the family task, list checks and call out anything untested. If AI assisted, describe what you personally verified. Keep private material out of prompts and submissions.

### Choose checks that fit the change

- **Documentation and print** — Follow changed links, try the steps and compare the affected learner and adult editions. Distinguish preview from a physical print.
- **Setup or internet pauses** — From the repository root, run `python3 -B tests/preflight.py` for setup or `python3 -B tests/weekly.py` for device schedules. Both work without a running classroom.
- **Weekly learning planner** — On the development branch, check the [learning-week test](https://github.com/nissifield/flask-and-lamp/blob/development/family-roadmap/tests/teach_week.py) and its Playwright run in CI.
- **Classroom or app changes** — Add a regression check using fictional data. Follow the [test instructions](docs/handoff.md#reproduce-the-family-pilot) in a disposable environment. A fresh checkout can still share the default Compose project and volumes. Never test installation, reset or restore against a family’s classroom. Ask for help if your setup cannot run a check.

A first-time fork may wait for a maintainer to approve the workflow run. On `main`, GitHub requires an up-to-date PR, resolved review threads and passing Android and both Podman jobs. Address requests on the same branch. The maintainer [reviews contributions and handles merging](docs/maintaining.md).
