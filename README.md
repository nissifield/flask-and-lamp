# Flask and Lamp

**Plan the week, teach together and keep a record of what each child learned.**

**[Try the interactive family demo ↓](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc3/family-demo.zip)** · [Watch the 90-second video](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/paper-bridge.mp4) · [Watch the 32-second short](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/paper-bridge-short.mp4)

Extract the ZIP and open **`index.html`** in a browser. No account or installation needed. Move a lesson, try an internet filter, approve extra time in My Lamp and choose what to include in a portfolio. The browser demo uses fictional records and simulated device controls.

[![Two books, six pencils and a paper bridge. Play the 90-second Flask and Lamp demo.](docs/demo/paper-bridge.png)](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/paper-bridge.mp4)

[Demo guide and downloads](docs/demo/README.md) · [Video transcripts and captions](docs/demo/paper-bridge.md) · [Family Preview RC3](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc3)

## About Flask and Lamp

Flask and Lamp is a free, open-source homeschooling platform you can run at home. It brings weekly planning, printable activities, a digital classroom and learning records together on your own computer.

Use your own materials, plan a project with trusted families or prepare a progress update for a tutor. You decide what to teach and what to share.

**Learn offline or online.** Use downloaded activities without internet. Open the classroom on your home network or access it while away through a [private Tailscale network](docs/classroom-https.md#optional-private-tailscale-access). Local use requires no subscription or cloud account.

**Planned** · Families may eventually share resources between independent communities or choose a hosted service. Neither feature has a release date.

[Try a paper lesson](#try-it-offline) · [Educator walkthrough](#the-paper-bridge-challenge) · [Find your guide](docs/README.md)

![An earthen flask and an oil lamp resting on books](docs/images/flask-and-lamp-family-banner.png)

> [!IMPORTANT]
> **Early preview.** The included lessons, activities, PDFs, quizzes, assessments and answer guides demonstrate the software. They are not intended for teaching or grading and do not form a complete curriculum. Use fictional learners and practice records while testing.

**Choose your version.** The published [RC3 prerelease](docs/release-candidate.md) has its own [versioned guides](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/README.md). This checkout is for [private RC4 review](docs/rc4-review.md). [Find your guide](docs/guides/README.md) or [check what has been tested](docs/pilot-support.md). Try the planner on a separate Linux account or test computer. A new folder alone can still open an existing family plan.

## How it helps your family

- **Plan once for different ages.** Choose a shared activity, give each child a different goal and check what you need. If plans change, move unfinished work to another day.
- **Combine hands-on and digital learning.** Print learner sheets, take-home tasks and assessments separately from adult guides. Assign digital lessons and quizzes in your home-hosted Kolibri classroom.
- **See progress over time.** Save a first draft, give feedback and compare it with the revision. Record an unexpected learning moment even if it was never on the plan.
- **Prepare for a review.** Choose one learner, a date range and the work you want to show. Preview the selection before printing it or saving a PDF.
- **Learn with people you trust.** Organise a co-op day, agree on boundaries and choose which work to share with a tutor. Direct connections to education partners are planned.

Inspired by Christian faith, Flask and Lamp takes its name from Jesus’ parable in Matthew 25:1–13. Families of all beliefs are welcome. You can choose Bible-based resources, general materials or your own mix.

## Try it offline

1. [Download the Family Preview RC3 ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc3.zip) and extract the whole folder.
2. Open `docs/start-here.html` in your browser. Try **A picnic for everyone** with a pencil and twelve marks.
3. Choose **Record the lesson and review it**. Add a fictional observation, save an encrypted copy and reopen it in a second tab before closing the first.

Once downloaded, this activity works without an account, server or internet connection. For paper alone, [print a blank week](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/materials/planning/family-week.pdf) or [browse the demonstration PDFs](materials/README.md).

## The paper bridge challenge

Watch a family move a lesson, try a quiz and choose work for a review. The video uses a local presentation setup. Internet filtering, bedtime and My Lamp requests are simulated.

**Try it with an educator.** Extract the full RC3 ZIP and open `docs/educator-demo.html`. Try a fictional lesson, print the learner page and choose which observations to share. [Follow the five-minute walkthrough](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/educator-demo.md).

## See a family week

[![Play the recorded family week demonstration](docs/demo/learning-week.jpg)](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.mp4)

**[Watch the recording (2 min 18 sec)](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.mp4)** · [Transcript](docs/demo/learning-week.md) · [Captions](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.vtt)

Can a paper bridge hold six pencils? In this recorded demo, Sam counts the pencils and Alex graphs the results. Their parent prints the experiment, records what Sam noticed and prepares a question for a tutor about making the next test fairer.

| Learner view | Parent view |
| --- | --- |
| ![A lesson in the learner’s classroom](portal/preview/page0.png) | ![A parent reviewing classroom progress](portal/preview/report.png) |

## Start with your own materials

[How to bring your own materials](docs/own-materials.md) · [Print a blank week](materials/planning/family-week.pdf)

Keep preview data separate from existing installations. Back up before changing versions.

- **Start blank.** In the [RC3 planner](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/parent-planner.md#plan-a-family-week), choose **Empty week** and add your own activities, books or worksheet references. For a new [RC3 classroom](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/parent-setup.md), choose **Blank classroom** to skip sample accounts and lesson imports.
- **Bring a lesson pack.** Download a [compatible JSON file](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/provider-format.md) from an educator or repository you trust. In **Provider library**, preview the source, edition and lessons before saving locally. Print a sheet or add a lesson to the week. Repository updates are manual.
- **Add digital resources.** Import channels through **Device → Channels** in Kolibri. The classroom and planner have separate libraries. Imported classroom resources work without internet while the server and local network are running.

## Homeschooling records and reviews

**Australia and the Philippines.** RC3 includes tools for all Australian states and territories and a [Philippine school portfolio and letter of intent](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/educator-demo.md#philippines). These are working drafts. Check current requirements with your authority or school. We welcome [contributors](CONTRIBUTING.md) familiar with other countries.

The [Australian offline kit in this preview](materials/pilot/australia.zip) helps you draft learning plans, organise work samples and choose which observations and photos to include. Print a plan or selected evidence, or choose **Save as PDF** in your browser.

In the extracted kit, open `docs/australia.html` for **optional NAPLAN planning**. Print a practice plan or note arrangements you’ve confirmed. The tool does not register a child or retrieve results.

### New in the development preview

- **Fit practice into the week.** [Preview new practice](docs/parent-planner.md#choose-what-to-practise-next-week) alongside a learner’s saved activities. Check times, materials and clashes before adding it.
- **Choose a paperwork guide.** [Open a blank worksheet](docs/parent-planner.md#open-a-blank-worksheet) in the browser planner. **Save preferences** keeps only your choice of guide. Save the answers separately before closing the worksheet.
- **Share only what you choose.** In the [private planner](docs/parent-planner.md), select work for one learner. Add feedback or follow-up separately for each record. Preview the copy before sharing.
- **Correct a practice form.** Reopen an unchanged copy from the [PDF editor](docs/pdf-practice.html), check the learner and save a new file. School PDFs need their own editor.
- **Check a backup set.** Compare the encrypted classroom, certificate and planner copies with a [separate receipt](docs/recovery.md#check-the-three-files-against-a-receipt). Keep offline drafts, photos and originals separately. Rehearse a restore before relying on the copies.

### Planner tools in RC3

- Prepare a [weekly, term or yearly progress report](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/parent-planner.md#make-a-dated-progress-report) for one learner.
- [Transfer selected plans and attempts](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/parent-planner.md#transfer-to-offline-evidence) to the evidence organiser using a private file. A planned activity stays separate from completed work. Check Kolibri results manually.

You assemble the final review pack yourself. Check the preview for private notes and other children’s details. Confirm current requirements with your education authority. Flask and Lamp cannot guarantee acceptance or submit forms for you.

## Work with trusted families and educators

**Publishing your own resources?** [Design a pack for paper and screen](docs/provider-design.md). Give families a printable or notebook option where it helps, explain when a device is needed and keep adult answers separate.

Use the [co-op guide](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/materials/families/learning-coop.pdf) to organise a shared project, pool supplies and agree on supervision. The [optional parent questionnaire](docs/family-forms.md) covers faith, learning goals, media choices and boundaries. Choose the questions you want and share them on paper, by email or through Google Forms or Microsoft Forms. No Flask and Lamp account is needed. If a form asks the other parent to sign in, offer paper or email.

For a tutor, [prepare a handover](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/parent-planner.md#prepare-an-educator-handover-without-sharing-a-login) with selected work and a specific question. Send it yourself without giving anyone your login. Educators can [try a sample pack and a correction](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/provider-pilot.md).

## Guides and setup

**Linux setup preview on this branch** · [Open the local setup wizard](docs/parent-setup.md) after preparing the computer. The [USB kit](docs/portable-kit.md) is for private testing.

[RC3 guide by task](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/README.md) · [Educator walkthrough](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/educator-demo.md) · [RC2 family guides archived with RC3](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/guides/README.md)

Use the guide for your download. The RC2 family guides describe an earlier setup path. For the current checkout, [start here](docs/README.md).

- **Weekly planner only.** On a separate Linux test account with Python 3.10 or newer, open the extracted RC3 folder in a terminal. Run `python3 parent/dashboard.py` and open the [private link](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/parent-planner.md#open-a-private-session) it displays. Keep the terminal open.
- **Classroom.** For a new RC3 installation, follow the [Ubuntu checklist](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/ubuntu-setup.md) and [guided setup](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/first-run.md). Use a Git checkout for recovery. Verify the HTTPS certificate before signing in. Stop if the browser shows a warning.
- **Existing installation.** Keep the original project folder and storage. Read the [recovery guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/recovery.md) before changing versions.

### Optional setup with an AI assistant

**AI assistance is optional.** If you already use an assistant on your computer, try this setup prompt.

```text
Help me set up Flask and Lamp from this RC3 checkout.
Stop if docs/assisted-setup.md is missing. Do not switch versions.
Read docs/assisted-setup.md first. Run python3 -B classroom/start.py --check.
Keep any existing classroom and files intact. If this is a new setup,
explain Demo and Blank and let me choose. Ask before installing system tools.
Keep it local. Never read my passwords or account files or change browser trust.
Verify the classroom, then show me how to finish privately in plain language.
```

[What the assistant will do](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/assisted-setup.md) · [Finish privately](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/assisted-setup.md#finish-privately) · [Set up without AI](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/first-run.md#choose-a-classroom-path)

An assistant without computer access can walk you through the steps. You can use the classroom without AI after setup.

## Private access away from home

With your home server and remote device online, you can use [Tailscale for the classroom](docs/classroom-https.md#optional-private-tailscale-access) and [pair the Android apps](docs/android.md#pair-over-tailscale). Set up classroom access and app pairing separately. Allow only trusted devices and keep the classroom off the public internet.

## Optional Android apps and home network controls

Give one child an [offline My Lamp checklist](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/my-lamp.md#prepare-a-learning-day) from RC3. Ticks clear when the child leaves the screen. Parents record completed work separately.

With a compatible setup, the [parent app](docs/android.md) and [My Lamp](docs/my-lamp.md) support time requests and approvals. [OpenWrt controls](docs/parent-planner.md) can schedule pauses for new IPv4 internet connections through the managed router. Existing connections, mobile data, other networks and offline apps can remain available. The classroom works without these controls.

[Watch the device demo](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/flask-and-lamp.mp4) · [Read the limits](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/pilot-support.md)

## Privacy and recovery

- Keep the classroom on your private network. Never forward its ports to the internet. Keep personal files out of the shared resource library. Keep independent households on separate installations.
- Adults decide how to assess work. The RC3 planner can record a [private note about AI assistance](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc3/docs/parent-planner.md#record-an-optional-declaration-about-assistance). It does not send submissions to an AI service for marking.
- [Check what to leave out of a support request](docs/private-sharing.md).
- **Back up the classroom, planner and offline evidence separately.** Keep readable exports private. Protect evidence backups with a passphrase and keep original photos separately. [Practise restoring fictional records](docs/recovery-check.md) before relying on a backup.

## What’s next

- **Education partners.** We’re exploring [independent resource repositories](https://github.com/nissifield/flask-and-lamp/issues/196) and easier ways to arrange tutoring. Families will choose what to share.
- **Forms and review packs.** We’re exploring [more editable Word and PDF forms](https://github.com/nissifield/flask-and-lamp/issues/149) and a guided review pack. This preview can [export one supported Victorian subject plan](docs/australian-home-education.md#make-a-victorian-subject-plan-in-word) for editing in Word. The [offline PDF editor](docs/pdf-practice.html) works only with its A4 and US Letter practice records.
- **Optional hosting.** A hosted classroom is a long-term idea for families who prefer to skip server maintenance. The self-hosted option stays free.
- **Decentralised Education and Family Sovereignty.** The [long-term roadmap](https://github.com/nissifield/flask-and-lamp/issues/135) covers portable records, independent recovery, signed curriculum packs and optional verification of portfolios. Families, churches and co-ops could run their own hubs and exchange approved resources privately. Joining a network would be optional.

## Get involved

Parents, educators and developers are welcome. Help us check a local form, test a printout, try a screen reader or improve a guide. To suggest support for another country, [open an issue](https://github.com/nissifield/flask-and-lamp/issues/new) with the country, the task a parent needs to complete and a public link to the official guidance. Leave out children’s information.

[Contributing guide](CONTRIBUTING.md) · [Report a security or privacy concern privately](SECURITY.md)

## Licences

Original software uses [GNU AGPL v3 only](LICENSE). Original educational materials and documentation use [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). Keep credits and identify changes when sharing adaptations. See [permissions and exclusions](docs/permissions.md) for third-party works, branding and family records.
