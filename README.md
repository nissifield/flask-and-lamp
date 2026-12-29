# Flask and Lamp

**Plan the week, teach together and keep a record of what each child learned.**

Flask and Lamp is a free, open-source homeschooling platform you can run at home. It brings weekly planning, printable activities, a digital classroom and learning records together on your own computer.

Use your own materials, plan a project with trusted families or prepare a progress update for a tutor. You decide what to teach and what to share.

**Learn offline or online.** Use downloaded activities without internet. Open the classroom on your home network or access it while away through a [private Tailscale network](docs/classroom-https.md#optional-private-tailscale-access). Local use requires no subscription or cloud account.

**Coming soon** · Decentralised sharing between trusted communities and an optional hosted service (SaaS) for families who prefer not to run a server.

[Try it offline](#try-it-offline) · [Watch the 2-minute demo](#see-a-family-week) · [Get Family Preview RC2](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc2) · [Explore the guides](#guides-and-setup)

![An earthen flask and an oil lamp resting on books](docs/images/flask-and-lamp-family-banner.png)

> [!IMPORTANT]
> **Early preview.** The included lessons, activities, PDFs, quizzes, assessments and answer guides demonstrate the software. They are not intended for teaching or grading and do not form a complete curriculum. Use fictional learners and practice records while testing.

## How it helps your family

- **Plan once for different ages.** Choose a shared activity, give each child a different goal and check what you need. If plans change, move unfinished work to another day.
- **Combine hands-on and digital learning.** Print learner sheets, take-home tasks and assessments separately from adult guides. Assign digital lessons and quizzes in your home-hosted Kolibri classroom.
- **See progress over time.** Save a first draft, give feedback and compare it with the revision. Record an unexpected learning moment even if it was never on the plan.
- **Prepare for a review.** Choose one learner, a date range and the work you want to show. Preview the selection before printing it or saving a PDF.
- **Learn with people you trust.** Organise a co-op day, agree on boundaries and choose which work to share with a tutor. Direct connections to education partners are planned.

Inspired by Christian faith, Flask and Lamp takes its name from Jesus’ parable in Matthew 25:1–13. Families of all beliefs are welcome. You can choose Bible-based resources, general materials or your own mix.

## Try it offline

1. [Download the Family Preview RC2 ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc2.zip) and extract the whole folder.
2. Open `docs/start-here.html` in your browser. Try **A picnic for everyone** with a pencil and twelve marks.
3. Choose **Record the lesson and review it**. Add a fictional observation, save an encrypted copy and reopen it in a second tab before closing the first.

Once downloaded, this activity works without an account, server or internet connection. For paper alone, [print a blank week](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/materials/planning/family-week.pdf) or [browse the demonstration PDFs](materials/README.md).

## See a family week

[![Play the recorded family week demonstration](docs/demo/learning-week.jpg)](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.mp4)

**[Watch the recording (2 min 18 sec)](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.mp4)** · [Transcript](docs/demo/learning-week.md) · [Captions](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.vtt)

Can a paper bridge hold six pencils? In this recorded demo, Sam counts the pencils and Alex graphs the results. Their parent prints the experiment, records what Sam noticed and prepares a question for a tutor about making the next test fairer.

| Learner view | Parent view |
| --- | --- |
| ![A lesson in the learner’s classroom](portal/preview/page0.png) | ![A parent reviewing classroom progress](portal/preview/report.png) |

## Start with your own materials

[How to bring your own materials](docs/own-materials.md) · [Print a blank week](materials/planning/family-week.pdf)

**Which version should I use?** The `main` branch includes the classroom, printables and Australian offline kit. Choose [Family Preview RC2](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc2) for the weekly planner, lesson pack imports and progress reports described here. Keep preview data separate from any existing installation.

- **Start blank.** In the [RC2 planner](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#plan-a-family-week), choose **Empty week** and add your own activities, books or worksheet references. On a fresh installation of `main`, you can also [set up an empty classroom](docs/setup-reference.md#set-up-a-blank-classroom-manually-instead) without sample accounts or lessons.
- **Bring a lesson pack.** Download a [compatible JSON file](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/provider-format.md) from an educator or repository you trust. In **Provider library**, preview the source, edition and lessons before saving locally. Print a sheet or add a lesson to the week. Repository updates are manual.
- **Add digital resources.** Import channels through **Device → Channels** in Kolibri. The classroom and planner have separate libraries. Imported classroom resources work without internet while the server and local network are running.

## Homeschooling records and reviews

**Australia first.** We’re building support for homeschooling requirements across all Australian states and territories. We plan to support other countries soon and welcome [contributors who know their local requirements](#get-involved).

The [Australian offline kit](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/materials/pilot/australia.zip) helps you draft learning plans, organise work samples and choose which observations and photos to include. Print a plan or selected evidence, or choose **Save as PDF** in your browser.

### What Family Preview RC2 adds

- Prepare a [weekly, term or yearly progress report](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#make-a-dated-progress-report) for one learner.
- [Transfer selected plans and attempts](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#transfer-to-offline-evidence) to the evidence organiser using a private file. A planned activity stays separate from completed work. Check Kolibri results manually.
- Open `docs/australia.html` for **optional NAPLAN planning**. Print a practice plan or note arrangements you’ve confirmed. The tool does not register a child or retrieve results.

You assemble the final review pack yourself. Check the preview for private notes and other children’s details. Confirm current requirements with your education authority. Flask and Lamp cannot guarantee acceptance or submit forms for you.

## Work with trusted families and educators

Use the [co-op guide](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/materials/families/learning-coop.pdf) to organise a shared project, pool supplies and agree on supervision. The [optional parent questionnaire](docs/family-forms.md) covers faith, learning goals, media choices and boundaries. Choose the questions you want and share them on paper, by email or through Google Forms or Microsoft Forms. The other parent needs no account.

For a tutor, [prepare a handover](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#prepare-an-educator-handover-without-sharing-a-login) with selected work and a specific question. Send it yourself without giving anyone your login. Educators can [try a sample pack and a correction](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/provider-pilot.md).

## Guides and setup

**Linux setup preview on this branch** · [Open the local setup wizard](docs/parent-setup.md) after preparing the computer. The [USB kit](docs/portable-kit.md) is for private testing.

[Parent](https://github.com/nissifield/flask-and-lamp/blob/b7eb98a448cd19695c7503599ac9160592ba93f9/docs/guides/parent.md) · [Learner](https://github.com/nissifield/flask-and-lamp/blob/b7eb98a448cd19695c7503599ac9160592ba93f9/docs/guides/learner.md) · [Educator](https://github.com/nissifield/flask-and-lamp/blob/b7eb98a448cd19695c7503599ac9160592ba93f9/docs/guides/educator.md) · [Administrator](https://github.com/nissifield/flask-and-lamp/blob/b7eb98a448cd19695c7503599ac9160592ba93f9/docs/guides/administrator.md) · [Troubleshooting](https://github.com/nissifield/flask-and-lamp/blob/b7eb98a448cd19695c7503599ac9160592ba93f9/docs/guides/help.md)

These [draft guides](https://github.com/nissifield/flask-and-lamp/pull/144) cover RC2. Follow the setup instructions for the version you downloaded.

- **Weekly planner only.** On a separate Linux test account with Python 3.10 or newer, open the extracted RC2 folder in a terminal. Run `python3 parent/dashboard.py` and open the [private link](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#open-a-private-session) it displays. Keep the terminal open.
- **Classroom.** For a new RC2 installation, follow the [Ubuntu checklist](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/ubuntu-setup.md) and [guided setup](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/first-run.md). Use a Git checkout for recovery. Verify the HTTPS certificate before signing in. Stop if the browser shows a warning.
- **Existing installation.** Keep the original project folder and storage. Read the [recovery guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/recovery.md) before changing versions.

### Optional setup with an AI assistant

**AI assistance is optional.** If you already use an assistant on your computer, try this setup prompt.

```text
Help me set up https://github.com/nissifield/flask-and-lamp on this computer.
Read docs/assisted-setup.md first. Run python3 -B classroom/start.py --check.
Keep any existing classroom and files intact. If this is a new setup,
explain Demo and Blank and let me choose. Ask before installing system tools.
Keep it local. Never read my passwords or account files or change browser trust.
Verify the classroom, then show me how to finish privately in plain language.
```

[What the assistant will do](docs/assisted-setup.md) · [Finish privately](docs/assisted-setup.md#finish-privately) · [Set up without AI](docs/first-run.md#choose-a-classroom-path)

An assistant without computer access can walk you through the steps. You can use the classroom without AI after setup.

## Private access away from home

With your home server and remote device online, you can use [Tailscale for the classroom](docs/classroom-https.md#optional-private-tailscale-access) and [pair the Android apps](docs/android.md#pair-over-tailscale). Set up classroom access and app pairing separately. Allow only trusted devices and keep the classroom off the public internet.

## Optional Android apps and home network controls

Give one child an [offline My Lamp checklist](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/my-lamp.md#prepare-a-learning-day) from RC2. Ticks clear when the child leaves the screen. Parents record completed work separately.

With a compatible setup, the [parent app](docs/android.md) and [My Lamp](docs/my-lamp.md) support time requests and approvals. [OpenWrt controls](docs/parent-planner.md) can schedule pauses for new IPv4 internet connections through the managed router. Existing connections, mobile data, other networks and offline apps can remain available. The classroom works without these controls.

[Watch the device demo](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/flask-and-lamp.mp4) · [Read the limits](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/pilot-support.md)

## Privacy and recovery

- Keep the classroom on your private network. Never forward its ports to the internet. Keep personal files out of the shared resource library. Keep independent households on separate installations.
- Adults decide how to assess work. The RC2 planner can record a [private note about AI assistance](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc2/docs/parent-planner.md#record-an-optional-declaration-about-assistance). It does not send submissions to an AI service for marking.
- **Back up the classroom, planner and offline evidence separately.** Keep readable exports private. Protect evidence backups with a passphrase and keep original photos separately. [Practise restoring fictional records](https://github.com/nissifield/flask-and-lamp/blob/b7eb98a448cd19695c7503599ac9160592ba93f9/docs/guides/recovery.md) before relying on a backup.

## What’s next

- **Education partners.** We plan to make it easier to find educators, receive lesson packs and assessments, and arrange tutoring. Families will choose what to share.
- **Forms and review packs.** We’re exploring [regional defaults, editable Word and PDF forms](https://github.com/nissifield/flask-and-lamp/issues/149) and a guided review pack. A [Word export prototype](https://github.com/nissifield/flask-and-lamp/pull/154) is under review.
- **Optional hosted service (SaaS).** We plan to offer a hosted classroom for families who prefer to skip server setup and maintenance. The free, self-hosted option will remain available.
- **Decentralised Education and Family Sovereignty.** The [long-term roadmap](https://github.com/nissifield/flask-and-lamp/issues/135) covers portable records, independent recovery, signed curriculum packs and optional verification of portfolios. Families, churches and co-ops could run their own hubs and exchange approved resources privately. Joining a network would be optional.

## Get involved

Parents, educators and developers are welcome. Help us check a local form, test a printout, try a screen reader or improve a guide. To suggest support for another country, [open an issue](https://github.com/nissifield/flask-and-lamp/issues/new) with the country, the task a parent needs to complete and a public link to the official guidance. Leave out children’s information.

[Contributing guide](CONTRIBUTING.md) · [Report a security or privacy concern privately](SECURITY.md)

## Licences

Original software uses [GNU AGPL v3 only](LICENSE). Original educational materials and documentation use [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). Keep credits and identify changes when sharing adaptations. See [permissions and exclusions](docs/permissions.md) for third-party works, branding and family records.
