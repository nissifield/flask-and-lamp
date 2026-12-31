# Flask and Lamp

**Plan the week, teach together and keep a record of what each child learned.**

Flask and Lamp is a free, open-source homeschooling platform you can run at home. It brings weekly planning, printable activities, a digital classroom and learning records together on your own computer.

Use your own materials, plan a project with trusted families or prepare a progress update for a tutor. You decide what to teach and what to share.

**Learn offline or online.** Use downloaded activities without internet. The desktop trial runs on one computer. A separately configured classroom can run on a home network or over a [private Tailscale network](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/classroom-https.md#optional-private-tailscale-access). Local use requires no subscription or cloud account.

**Planned** · Families may eventually share resources between independent communities or choose a hosted service. Neither feature has a release date.

[Download the preview](#flask-and-lamp--family-preview-rc102) · [Try a paper lesson](#try-it-offline) · [Try Office files](#try-office-files) · [Educator walkthrough](#the-paper-bridge-challenge) · [Find your guide](docs/README.md)

> [!IMPORTANT]
> **For adults testing with fictional records only.** The lessons, activities, PDFs and assessments demonstrate the software. They do not form a curriculum. Keep the preview separate from real family records.

![An earthen flask and an oil lamp resting on books](docs/images/flask-and-lamp-family-banner.png)

## How it helps your family

- **Plan once for different ages.** Choose a shared activity, give each child a different goal and check what you need. If plans change, move unfinished work to another day.
- **Combine hands-on and digital learning.** Print learner sheets, take-home tasks and assessments separately from adult guides. Assign digital lessons and quizzes in your home-hosted Kolibri classroom.
- **See progress over time.** Save a first draft, give feedback and compare it with the revision. Record an unexpected learning moment even if it was never on the plan.
- **Prepare for a review.** Choose one learner, a date range and the work you want to show. Preview the selection before printing it or saving a PDF.
- **Learn with people you trust.** Organise a co-op day, agree on boundaries and choose which work to share with a tutor. Direct connections to education partners are planned.

Inspired by Christian faith, Flask and Lamp takes its name from Jesus’ parable in Matthew 25:1–13. Families of all beliefs are welcome. You can choose Bible-based resources, general materials or your own mix.

## Try it offline

1. [Download the RC10.2 ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc10.2.zip) and extract the whole folder.
2. Open `docs/start-here.html` in your browser. Try **A picnic for everyone** with a pencil and twelve marks.
3. Choose **Record the lesson and review it**. Add an invented observation and download an encrypted copy. Reopen the file in a second tab and check each learner’s work before closing the first.

This example needs no account, server or internet after download. You can also [print a blank week](https://raw.githubusercontent.com/nissifield/flask-and-lamp/family-preview-rc10.2/materials/planning/family-week.pdf) or [browse the demonstration PDFs](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/materials/README.md). For digital lessons, [choose the right setup](#guides-and-setup).

## Try Office files

Choose **Office files** in the launcher, select a document, spreadsheet or presentation and choose **Save a blank file**. Open **Home → Flask and Lamp Office** to find the numbered DOCX, XLSX or PPTX. Edit it in your own app. For the browser walkthrough, open `docs/office-start.html` in the extracted ZIP.

Record two attempts in the private planner and check which file matches. Save the originals separately. A fingerprint can identify a copy but cannot restore it. RC4 and earlier cannot reopen plans containing Office records.

**Show optional two-adult trial** opens [live editing checks](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/workspace-runtime.md) for a separately prepared Linux test computer. The trial discards edits. If the connection drops, [work can be incomplete even after a save message](https://github.com/nissifield/flask-and-lamp/issues/227). There is no learner access, chat, video calling or automatic suite installation.

## The paper bridge challenge

In the extracted RC10.2 folder, open `docs/educator-demo.html` in your browser. Try a fictional lesson, print the learner page and choose which observations to share. [Follow the five-minute walkthrough](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/educator-demo.md).

**[Try the RC10.2 educator demo](docs/demo/README.md)** · [Watch the 90-second video](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/paper-bridge.mp4) · [Watch the 32-second short](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/paper-bridge-short.mp4) · [Transcripts and captions](docs/demo/paper-bridge.md)

The recordings show an earlier preview. To try simulated internet filters and My Lamp time requests, use the [archived family tour](docs/demo/README.md#earlier-standalone-tour). The tour leaves your network unchanged.

[![Two books, six pencils and a paper bridge. Play the 90-second Flask and Lamp demo.](docs/demo/paper-bridge.png)](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/paper-bridge.mp4)

## See a family week

This earlier recording follows one lesson through to a review pack.

[![Play the recorded family week demonstration](docs/demo/learning-week.jpg)](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.mp4)

**[Watch the recording (2 min 18 sec)](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.mp4)** · [Transcript](docs/demo/learning-week.md) · [Captions](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/learning-week.vtt)

Can a paper bridge hold six pencils? In this recorded demo, Sam counts the pencils and Alex graphs the results. Their parent prints the experiment, records what Sam noticed and prepares a question for a tutor about making the next test fairer.

| Learner view | Parent view |
| --- | --- |
| ![A lesson in the learner’s classroom](portal/preview/page0.png) | ![A parent reviewing classroom progress](portal/preview/report.png) |

## Start with your own materials

[How to bring your own materials](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/own-materials.md) · [Print a blank week](https://raw.githubusercontent.com/nissifield/flask-and-lamp/family-preview-rc10.2/materials/planning/family-week.pdf)

Keep preview data separate from existing installations. Back up before changing versions.

- **Start blank.** In the [planner](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#plan-a-family-week), choose **Empty week**. For a [new classroom](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-setup.md), choose **Blank classroom** in the manual setup wizard to skip sample accounts and lesson imports. In the desktop app, choose **Start a blank classroom**.
- **Bring a lesson pack.** Download a [compatible JSON file](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/provider-format.md) from a trusted educator or repository. In **Provider library**, preview the source, edition and lessons before saving locally. Print a sheet or add a lesson to the week. Repository updates are manual.
- **Take free resources offline.** Choose [Include free resources](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/free-resources.md) to copy selected packs from a signed folder to a USB drive. A trusted reviewer must approve the same edition on each computer. No publishers are approved by default. A collection with any paid or restricted items is blocked.
- **Add digital resources.** Import channels through **Device → Channels** in Kolibri. The classroom and planner have separate libraries. Imported classroom resources work without internet while the server and local network are running.

## Homeschooling records and reviews

**Australia and the Philippines.** Try the [Australian planning tools](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/australian-home-education.md) for all states and territories or the [Philippine school portfolio and letter of intent](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/educator-demo.md#philippines). These are working drafts. Confirm current requirements with your authority or school. We welcome [contributors](CONTRIBUTING.md) familiar with other countries.

The [Australian offline kit in this preview](https://raw.githubusercontent.com/nissifield/flask-and-lamp/family-preview-rc10.2/materials/pilot/australia.zip) helps you draft learning plans, organise work samples and choose which observations and photos to include. Print a plan or selected evidence, or choose **Save as PDF** in your browser.

In the extracted kit, open `docs/australia.html` for **optional NAPLAN planning**. Print a practice plan or note arrangements you’ve confirmed. The tool does not register a child or retrieve results.

- **Plan the next week.** [Preview practice](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#choose-what-to-practise-next-week) alongside saved activities. Check times, materials and clashes.
- **Prepare paperwork.** [Open a worksheet](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#open-a-blank-worksheet) from the planner. Save your answers separately. The practice PDF editor (`docs/pdf-practice.html`) reopens its own unchanged files.
- **Show progress.** Prepare a [weekly, term or yearly report](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#make-a-dated-progress-report). Select work for one learner and choose which feedback to include.
- **Keep evidence private.** [Transfer selected plans and attempts](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#transfer-to-offline-evidence) using a private file. Plans stay separate from completed work. Check Kolibri results manually.

You assemble the final review pack yourself. Check the preview for private notes and other children’s details. Confirm current requirements with your education authority. Flask and Lamp cannot guarantee acceptance or submit forms for you.

## Work with trusted families and educators

**Publishing your own resources?** [Design a pack for paper and screen](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/provider-design.md). Give families a printable or notebook option where it helps, explain when a device is needed and keep adult answers separate. To offer a free collection for offline sharing, [prepare a signed folder for review](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/free-source-review.md).

Use the [co-op guide](https://raw.githubusercontent.com/nissifield/flask-and-lamp/family-preview-rc10.2/materials/families/learning-coop.pdf) to organise a shared project, pool supplies and agree on supervision. The [optional parent questionnaire](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/family-forms.md) covers faith, learning goals, media choices and boundaries. Choose the questions you want and share them on paper, by email or through Google Forms or Microsoft Forms. No Flask and Lamp account is needed. If a form asks the other parent to sign in, offer paper or email.

For a tutor, [prepare a handover](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#prepare-an-educator-handover-without-sharing-a-login) with selected work and a specific question. Send it yourself without sharing a login. Educators can [try a sample pack and a correction](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/provider-pilot.md).

## Guides and setup

Use a separate Linux account or test computer. A new folder alone can still open an existing family plan. [Browse guides by task](docs/README.md).

- **Ubuntu desktop installer.** [Start the example or a blank classroom](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/desktop-install.md). Return from Applications using the same account. Use the [desktop backup and recovery guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/desktop-recovery.md). Keep the installer and both backup folders. Use the matching installer unless you are following the [earlier-backup steps](docs/README.md#try-an-earlier-desktop-backup).
- **Fedora desktop installer.** [Follow the Fedora 45 guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/fedora-install.md). Use the Firefox RPM and fictional records. Keep existing backups with the computer and version that made them.
- **Planner only.** In the extracted source folder or checkout, run `python3 -B parent/dashboard.py` with Python 3.10 or newer. Copy the [one-time link](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#open-a-private-session) from the terminal into a browser on that computer. Keep the terminal open. No classroom is needed.
- **Manual setup from source.** Ask a helper to [prepare Ubuntu](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/ubuntu-setup.md) and check out the [RC10.2 source](https://github.com/nissifield/flask-and-lamp/tree/family-preview-rc10.2) with Git using `--branch family-preview-rc10.2`. An ordinary source ZIP lacks the history needed for guided recovery. Follow the [setup wizard](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-setup.md) and verify the HTTPS certificate before signing in. Stop on a browser warning.
- **Existing manual setup.** Keep the original account, folder and storage. [Reopen the classroom](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-setup.md#come-back-tomorrow) or [review recovery options](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/recovery.md) before changing anything. The [USB kit](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/portable-kit.md) remains a separate private trial.

### Optional setup with an AI assistant

This optional prompt is for a manual Git checkout. Skip it if you installed the desktop app.

```text
Help me set up Flask and Lamp from the family-preview-rc10.2 Git checkout.
Stop if docs/assisted-setup.md is missing. Do not switch versions.
Read docs/assisted-setup.md first. Run python3 -B classroom/start.py --check.
Keep any existing classroom and files intact. If this is a new setup,
explain Demo and Blank and let me choose. Ask before installing system tools.
Keep it local. Never read passwords, account files or family records.
Do not change browser trust.
Verify the classroom, then show me how to finish privately in plain language.
```

[What the assistant will do](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/assisted-setup.md) · [Finish privately](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/assisted-setup.md#finish-privately) · [Set up without AI](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/first-run.md#choose-a-classroom-path)

An assistant without computer access can walk you through the steps. You can use the classroom without AI after setup.

## Private access away from home

For a separately configured home server, keep both devices online. You can use [Tailscale for the classroom](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/classroom-https.md#optional-private-tailscale-access) and [pair the Android apps](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/android.md#pair-over-tailscale). Set up classroom access and app pairing separately. Allow only trusted devices and keep the classroom off the public internet.

## Optional Android apps and home network controls

In **Phones and family controls**, choose [Try family filters](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/guides/devices.md#try-the-desktop-checks) to compare two example devices. To check a file from the planner, choose **Check a My Lamp day**. Anyone with the file can read it. Check the contents yourself before transferring it.

Give one child an [offline My Lamp checklist](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/my-lamp.md#prepare-a-learning-day). Ticks clear when the child leaves the screen. Parents record completed work separately.

With a compatible setup, the [parent app](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/android.md) and [My Lamp](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/my-lamp.md) support time requests and approvals. [OpenWrt controls](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md) can schedule pauses for new IPv4 internet connections through the managed router. Existing connections, mobile data, other networks and offline apps can remain available. The classroom works without these controls.

[Watch the earlier device demo](https://raw.githubusercontent.com/nissifield/flask-and-lamp/main/docs/demo/flask-and-lamp.mp4) · [Read the limits](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/pilot-support.md)

## Privacy and recovery

- Keep the classroom on your private network. Never forward its ports to the internet. Keep personal files out of the shared resource library. Keep independent households on separate installations.
- Adults decide how to assess work. The planner can record a [private note about AI assistance](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/parent-planner.md#record-an-optional-declaration-about-assistance). It does not send submissions to an AI service for marking.
- [Check what to leave out of a support request](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/private-sharing.md).
- **Desktop installer.** [Back up the family classroom and planner](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/desktop-recovery.md). The fictional example stays separate. Save any original files, photos and downloaded work yourself.
- **Manual setup.** [Check the classroom, certificate and planner backups](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/recovery.md#check-the-three-files-against-a-receipt). Keep offline evidence, photos and Office files separately. Protect the backups and [practise restoring fictional records](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/recovery-check.md) before relying on them.

## What’s next

- **Education partners.** We’re exploring ways to [find publishers’ collections online](https://github.com/nissifield/flask-and-lamp/issues/196) and arrange tutoring. Families will choose what to share.
- **Forms and review packs.** We’re exploring [more editable Word and PDF forms](https://github.com/nissifield/flask-and-lamp/issues/149) and a guided review pack. This preview can [export one supported Victorian subject plan](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/australian-home-education.md#make-a-victorian-subject-plan-in-word) for editing in Word. The offline PDF editor works only with its A4 and US Letter practice records.
- **Optional hosting.** A hosted classroom is a long-term idea for families who prefer to skip server maintenance. The self-hosted option stays free.
- **Decentralised Education and Family Sovereignty.** The [long-term roadmap](https://github.com/nissifield/flask-and-lamp/issues/135) covers portable records, independent recovery, signed curriculum packs and optional verification of portfolios. Families, churches and co-ops could run their own hubs and exchange approved resources privately. Joining a network would be optional.

## Get involved

**Tried Flask and Lamp at home or with a group?** [Tell us what worked and what got in the way](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/guides/feedback.md). One example from your day can help us decide what to improve next.

Parents, educators and developers are welcome. Help us check a local form, test a printout, try a screen reader or improve a guide. To suggest support for another country, [open an issue](https://github.com/nissifield/flask-and-lamp/issues/new) with the country, the task a parent needs to complete and a public link to the official guidance. Leave out children’s information.

[Contributing guide](CONTRIBUTING.md) · [Report a security or privacy concern privately](SECURITY.md)

## Flask and Lamp · Family Preview RC10.2

**[Ubuntu Desktop 24.04 (.deb)](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc10.2/flask-and-lamp-rc10.2-ubuntu24.04-amd64.deb)** · **[Fedora Linux 45 (.rpm)](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc10.2/flask-and-lamp-rc10.2-fedora45-x86_64.rpm)** · **[RC10.2 activities and source (ZIP)](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc10.2.zip)**

[Check the download and try a lesson](docs/README.md#check-the-download) · [Release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc10.2) · [Give feedback](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/guides/feedback.md)

**Try a lesson without installing anything.** Extract the whole RC10.2 ZIP and open `docs/start-here.html` in a browser. It works offline after download. GitHub’s **Code** button on `main` gives you an earlier version.

**Try the classroom.** Use a fresh test account on an x86-64 PC with Firefox, permission to install software and internet through first setup. Plan for 4 GiB of memory and 20 GiB free. After setup, reopen the example offline. The [offline USB installer](https://github.com/nissifield/flask-and-lamp/issues/251) remains a private trial.

**Moving from an earlier preview?** Keep the original installation, installer and both backup folders. [Check which backups you can try](docs/README.md#try-an-earlier-desktop-backup) on a clean computer running the same operating system. Changes do not copy back.

## The RC10.2 launcher

Start with a fictional example or a blank classroom. Adding resources is optional.

| Choose | Try it |
| --- | --- |
| **Include free resources** | After setup, preview an approved folder offline and choose which units to save to your family planner. Nothing starts selected. |
| **Learning tools** | Print a week, try a form or prepare a review for one learner. Save your evidence before closing the temporary Firefox window. |
| **Office files** | Save a blank Word, Excel or PowerPoint file to edit in your own app. A separate [two-adult editing trial](#try-office-files) needs extra setup. |
| **Phones and family controls** | Rehearse a website rule or pause and check a My Lamp day file. The rehearsal leaves your router and phones unchanged. |

## Licences

Original software uses [GNU AGPL v3 only](LICENSE). Original educational materials and documentation use [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). Keep credits and identify changes when sharing adaptations. See [permissions and exclusions](docs/permissions.md) for third-party works, branding and family records.
