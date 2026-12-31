# Flask and Lamp

**Plan the week, teach together and keep a record of what each child learned.**

Flask and Lamp is a free, open-source platform for home education. Run it on your own computer. Bring your own materials, plan for different ages, combine paper lessons with a digital classroom and prepare a review for one learner. You choose what to teach and what to share.

[Download RC10.2](#flask-and-lamp--family-preview-rc102) · [Try it offline](#try-it-offline) · [Try Office files](#try-office-files) · [See the educator demo](#the-paper-bridge-challenge) · [Find your guide](docs/README.md)

> [!IMPORTANT]
> **Desktop preview · Use fictional records only.** The included lessons, activities, PDFs, quizzes, assessments and answer guides demonstrate the software. They do not form a complete curriculum. Use your own materials for teaching and grading. Keep test work separate from household records.

![An earthen flask and an oil lamp resting on books](docs/images/flask-and-lamp-family-banner.png)

## About Flask and Lamp

Use the downloaded tools offline. The desktop trial runs on one computer. A separately configured classroom can run on a home network or over a [private Tailscale network](docs/classroom-https.md#optional-private-tailscale-access). Local use requires no subscription, cloud account or AI service.

**Trying the paper tools without installing?** Extract the source ZIP and open `docs/start-here.html`. Parents can try a paper activity. Educators can edit a lesson and see which observations a family chooses to share. Neither demo needs installation or an account. [Give feedback](docs/guides/feedback.md) using invented details.

Try the [offline recovery checklist](docs/recovery-check.html) after restoring fictional records. Check every file before switching computers. The organiser now blocks a known sibling’s transfer before showing the activity titles. Check the learner yourself if there is no link yet.

[Match your download to its guide](docs/release-candidate.md) · [Developer source ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc10.2.zip) · [Release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc10.2) · [Follow the RC10 desktop work](https://github.com/nissifield/flask-and-lamp/issues/268)

## How it helps your family

- **Plan once for different ages.** Choose a shared activity, give each child a different goal and check what you need. If plans change, move unfinished work to another day.
- **Combine hands-on and digital learning.** Print learner sheets, take-home tasks and assessments separately from adult guides. Assign digital lessons and quizzes in your home-hosted Kolibri classroom.
- **See progress over time.** Save a first draft, give feedback and compare it with the revision. Record an unexpected learning moment even if it was never on the plan.
- **Prepare for a review.** Choose one learner, a date range and the work you want to show. Preview the selection before printing it or saving a PDF.
- **Learn with people you trust.** Organise a co-op day, agree on boundaries and choose which work to share with a tutor. Direct connections to education partners are planned.

Inspired by Christian faith, Flask and Lamp takes its name from Jesus’ parable in Matthew 25:1–13. Families of all beliefs are welcome. You can choose Bible-based resources, general materials or your own mix.

## Try it offline

1. On GitHub, select the branch or tag you want and choose **Code → Download ZIP**. For a release, use its **Source code (zip)**. Extract the whole folder. If you already have a checkout, use it directly.
2. Open `docs/start-here.html` in your browser. Try **A picnic for everyone** with a pencil and twelve marks.
3. Choose **Record the lesson and review it**. Add an invented observation and download an encrypted copy. Reopen the file in a second tab and check each learner’s work before closing the first.

This example needs no account, server or internet after download. You can also [print a blank week](materials/planning/family-week.pdf) or [browse the demonstration PDFs](materials/README.md). For digital lessons, [choose the right setup](#guides-and-setup).

## Try Office files

Choose **Office files** in the launcher and save a blank file. Open **Home → Flask and Lamp Office** to find your numbered copy. Use the Office window for the current status of any optional trial.

For a source ZIP, open [docs/office-start.html](docs/office-start.html) from the extracted folder, or choose **Read the guide (new tab)** under **Try the office preview with a copy** in new classroom setup. Try a blank DOCX, XLSX or PPTX in your own editor. Record two attempts in the private planner and check which file matches. No classroom or internet needed.

Use a separate test account. RC4 and earlier cannot reopen plans containing Office records. Back up the plan and files separately. A fingerprint can identify a copy but cannot restore it.

[Two adults can try live editing](docs/workspace-runtime.md) on an isolated Linux test computer. The trial discards edits. A connection loss can leave [incomplete work even when the editor says it saved](https://github.com/nissifield/flask-and-lamp/issues/227). There is no learner access, chat, video calling or automatic suite installation.

## The paper bridge challenge

**In this version**, open `docs/educator-demo.html` from the full folder. Try a fictional lesson, print the learner page and choose which observations to share. [Follow the five-minute walkthrough](docs/educator-demo.md).

**RC3 archive** · [Standalone family demo](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc3/family-demo.zip) · [90-second video](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc3/paper-bridge.mp4) · [32-second short](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc3/paper-bridge-short.mp4) · [Captions and transcripts](docs/demo/paper-bridge.md)

[![Two books, six pencils and a paper bridge. Play the RC3 demo.](docs/demo/paper-bridge.png)](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc3/paper-bridge.mp4)

Extract the standalone ZIP and open `index.html`. Move a lesson, try a filter and approve extra time in My Lamp. These older screens simulate device controls. [Demo guide and downloads](docs/demo/README.md).

## See a family week

This earlier recording shows a fictional household.

[![Play the recorded family week demonstration](docs/demo/learning-week.jpg)](docs/demo/learning-week.mp4)

**[Watch the recording (2 min 18 sec)](docs/demo/learning-week.mp4)** · [Transcript](docs/demo/learning-week.md) · [Captions](docs/demo/learning-week.vtt)

Can a paper bridge hold six pencils? In this recorded demo, Sam counts the pencils and Alex graphs the results. Their parent prints the experiment, records what Sam noticed and prepares a question for a tutor about making the next test fairer.

| Learner view | Parent view |
| --- | --- |
| ![A lesson in the learner’s classroom](portal/preview/page0.png) | ![A parent reviewing classroom progress](portal/preview/report.png) |

## Start with your own materials

[How to bring your own materials](docs/own-materials.md) · [Print a blank week](materials/planning/family-week.pdf)

Keep preview data separate from existing installations. Back up before changing versions.

- **Start blank.** In the [planner](docs/parent-planner.md#plan-a-family-week), choose **Empty week**. For a [new classroom](docs/parent-setup.md), choose **Blank classroom** to skip sample accounts and lesson imports.
- **Bring a lesson pack.** Download a [compatible JSON file](docs/provider-format.md) from a trusted educator or repository. In **Provider library**, preview the source, edition and lessons before saving locally. Print a sheet or add a lesson to the week. Repository updates are manual.
- **Add digital resources.** Import channels through **Device → Channels** in Kolibri. The classroom and planner have separate libraries. Imported classroom resources work without internet while the server and local network are running.

## Homeschooling records and reviews

**Australia and the Philippines.** Try the [Australian planning tools](docs/australian-home-education.md) for all states and territories or the [Philippine school portfolio and letter of intent](docs/educator-demo.md#philippines). These are working drafts. Confirm current requirements with your authority or school. We welcome [contributors](CONTRIBUTING.md) familiar with other countries.

The [Australian offline kit in this preview](materials/pilot/australia.zip) helps you draft learning plans, organise work samples and choose which observations and photos to include. Print a plan or selected evidence, or choose **Save as PDF** in your browser.

In the extracted kit, open `docs/australia.html` for **optional NAPLAN planning**. Print a practice plan or note arrangements you’ve confirmed. The tool does not register a child or retrieve results.

- **Plan the next week.** [Preview practice](docs/parent-planner.md#choose-what-to-practise-next-week) alongside saved activities. Check times, materials and clashes.
- **Prepare paperwork.** [Open a worksheet](docs/parent-planner.md#open-a-blank-worksheet) from the planner. Save your answers separately. The [practice PDF editor](docs/pdf-practice.html) reopens its own unchanged files.
- **Show progress.** Prepare a [weekly, term or yearly report](docs/parent-planner.md#make-a-dated-progress-report). Select work for one learner and choose which feedback to include.
- **Keep evidence private.** [Transfer selected plans and attempts](docs/parent-planner.md#transfer-to-offline-evidence) using a private file. Plans stay separate from completed work. Check Kolibri results manually.

You assemble the final review pack yourself. Check the preview for private notes and other children’s details. Confirm current requirements with your education authority. Flask and Lamp cannot guarantee acceptance or submit forms for you.

## Work with trusted families and educators

**Publishing your own resources?** [Design a pack for paper and screen](docs/provider-design.md). Give families a printable or notebook option where it helps, explain when a device is needed and keep adult answers separate.

Use the [co-op guide](materials/families/learning-coop.pdf) to organise a shared project, pool supplies and agree on supervision. The [optional parent questionnaire](docs/family-forms.md) covers faith, learning goals, media choices and boundaries. Choose the questions you want and share them on paper, by email or through Google Forms or Microsoft Forms. No Flask and Lamp account is needed. If a form asks the other parent to sign in, offer paper or email.

For a tutor, [prepare a handover](docs/parent-planner.md#prepare-an-educator-handover-without-sharing-a-login) with selected work and a specific question. Send it yourself without sharing a login. Educators can [try a sample pack and a correction](docs/provider-pilot.md).

## Guides and setup

Use a separate Linux account or test computer. A new folder alone can still open an existing family plan. [Browse guides by task](docs/README.md).

- **Ubuntu desktop installer.** Use the [published RC10.2 instructions](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/desktop-install.md). [Return to your classroom](docs/guides/administrator.md#return-to-the-classroom) from Applications using the same account.
- **Planner only.** In the extracted source folder or checkout, run `python3 -B parent/dashboard.py` with Python 3.10 or newer. Copy the [one-time link](docs/parent-planner.md#open-a-private-session) from the terminal into a browser on that computer. Keep the terminal open. No classroom is needed.
- **Manual setup from source.** Ask a helper to [prepare Ubuntu](docs/ubuntu-setup.md) and check out the exact [reviewed tag or revision](docs/release-candidate.md#review-an-exact-revision) with Git. An ordinary source ZIP lacks the history needed for guided recovery. Follow the [setup wizard](docs/parent-setup.md) and verify the HTTPS certificate before signing in. Stop on a browser warning.
- **Existing manual setup.** Keep the original account, folder and storage. [Reopen the classroom](docs/parent-setup.md#come-back-tomorrow) or [review recovery options](docs/recovery.md) before changing anything. The [USB kit](docs/portable-kit.md) remains a separate private trial.

### Optional setup with an AI assistant

This optional prompt is for a manual Git checkout. Skip it if you installed the desktop app.

```text
Help me set up Flask and Lamp from this Git checkout.
Stop if docs/assisted-setup.md is missing. Do not switch versions.
Read docs/assisted-setup.md first. Run python3 -B classroom/start.py --check.
Keep any existing classroom and files intact. If this is a new setup,
explain Demo and Blank and let me choose. Ask before installing system tools.
Keep it local. Never read my passwords or account files or change browser trust.
Verify the classroom, then show me how to finish privately in plain language.
```

[What the assistant will do](docs/assisted-setup.md) · [Finish privately](docs/assisted-setup.md#finish-privately) · [Set up without AI](docs/first-run.md#choose-a-classroom-path)

An assistant without computer access can walk you through the steps. You can use the classroom without AI after setup.

## Private access away from home

For a separately configured home server, keep both devices online. You can use [Tailscale for the classroom](docs/classroom-https.md#optional-private-tailscale-access) and [pair the Android apps](docs/android.md#pair-over-tailscale). Set up classroom access and app pairing separately. Allow only trusted devices and keep the classroom off the public internet.

## Optional Android apps and home network controls

Give one child an [offline My Lamp checklist](docs/my-lamp.md#prepare-a-learning-day). Ticks clear when the child leaves the screen. Parents record completed work separately.

With a compatible setup, the [parent app](docs/android.md) and [My Lamp](docs/my-lamp.md) support time requests and approvals. [OpenWrt controls](docs/parent-planner.md) can schedule pauses for new IPv4 internet connections through the managed router. Existing connections, mobile data, other networks and offline apps can remain available. The classroom works without these controls.

[Watch the earlier device demo](docs/demo/flask-and-lamp.mp4) · [Read the limits](docs/pilot-support.md)

## Privacy and recovery

- Keep the classroom on your private network. Never forward its ports to the internet. Keep personal files out of the shared resource library. Keep independent households on separate installations.
- Adults decide how to assess work. The planner can record a [private note about AI assistance](docs/parent-planner.md#record-an-optional-declaration-about-assistance). It does not send submissions to an AI service for marking.
- [Check what to leave out of a support request](docs/private-sharing.md).
- **Desktop installer.** Use the backup guide for [RC9.1.1](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.1.1/docs/desktop-recovery.md) or [RC10.2](docs/desktop-recovery.md). Keep the installer and both backup folders. The example classroom and separate downloads are excluded.
- **Manual setup.** [Check the classroom, certificate and planner backups](docs/recovery.md#check-the-three-files-against-a-receipt). Keep offline evidence, photos and Office files separately. Protect the backups and [practise restoring fictional records](docs/recovery-check.md) before relying on them.

## What’s next

- **Recovery and handover.** [Test the installed classroom](https://github.com/nissifield/flask-and-lamp/issues/173) with fictional records before a family pilot. Independent checks on replacement hardware are still needed.
- **Education partners.** We’re exploring [independent resource repositories](https://github.com/nissifield/flask-and-lamp/issues/196) and easier ways to arrange tutoring. Families will choose what to share.
- **Forms and review packs.** We’re exploring [more editable Word and PDF forms](https://github.com/nissifield/flask-and-lamp/issues/149) and a guided review pack. This preview can [export one supported Victorian subject plan](docs/australian-home-education.md#make-a-victorian-subject-plan-in-word) for editing in Word. The [offline PDF editor](docs/pdf-practice.html) works only with its A4 and US Letter practice records.
- **Optional hosting.** A hosted classroom is a long-term idea for families who prefer to skip server maintenance. The self-hosted option stays free.
- **Decentralised Education and Family Sovereignty.** The [long-term roadmap](https://github.com/nissifield/flask-and-lamp/issues/135) covers portable records, independent recovery, signed curriculum packs and optional verification of portfolios. Families, churches and co-ops could run their own hubs and exchange approved resources privately. Joining a network would be optional.

## Get involved

**Tried Flask and Lamp at home or with a group?** [Tell us what worked and what got in the way](docs/guides/feedback.md). One example from your day can help us decide what to improve next.

Parents, educators and developers are welcome. Help us check a local form, test a printout, try a screen reader or improve a guide. To suggest support for another country, [open an issue](https://github.com/nissifield/flask-and-lamp/issues/new) with the country, the task a parent needs to complete and a public link to the official guidance. Leave out children’s information.

[Contributing guide](CONTRIBUTING.md) · [Report a security or privacy concern privately](SECURITY.md)

## Flask and Lamp · Family Preview RC10.2

**[Ubuntu Desktop 24.04 (.deb)](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc10.2/flask-and-lamp-rc10.2-ubuntu24.04-amd64.deb)** · **[Fedora Linux 45 (.rpm)](https://github.com/nissifield/flask-and-lamp/releases/download/family-preview-rc10.2/flask-and-lamp-rc10.2-fedora45-x86_64.rpm)** · **[RC10.2 activities and source (ZIP)](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc10.2.zip)**

[Check the download](docs/check-download.html) · [Try a lesson](docs/desktop-install.md) · [Release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc10.2) · [Give feedback](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc10.2/docs/guides/feedback.md)

**Try a lesson without installing anything.** Extract the whole RC10.2 ZIP and open `docs/start-here.html` in a browser. It works offline after download. GitHub’s **Code** button on `main` gives you an earlier version.

**Try the classroom.** Use a fresh test account on an x86-64 PC with Firefox, permission to install software and internet through first setup. Plan for 4 GiB of memory and 20 GiB free. After setup, reopen the example offline. The [offline USB installer](https://github.com/nissifield/flask-and-lamp/issues/251) remains a private trial.

**Moving from RC10 or RC10.1?** Keep the original installation and both backup folders. [Try the backup](docs/desktop-recovery.md#earlier-desktop-backups) in a fresh account on a clean computer running the same operating system. Changes do not copy back.

## The RC10.2 launcher

Try the fictional classroom or start blank. These optional tools are available from the launcher.

| Choose | Try it |
| --- | --- |
| **[Include free resources](docs/free-resources.md)** | Prepare or import a separate folder from an independently approved free-only publisher. Paid or mixed collections are blocked. No publisher comes approved. |
| **Learning tools** | Print a week, try a form or prepare a review for one learner. Save your evidence before closing the temporary Firefox window. |
| **Office files** | Save a blank Word, Excel or PowerPoint file to edit in your own app. A separate [two-adult editing trial](#try-office-files) needs extra setup. |
| **Phones and family controls** | Rehearse a website rule or pause and check a My Lamp day file. The rehearsal leaves your router and phones unchanged. |

## Licences

Original software uses [GNU AGPL v3 only](LICENSE). Original educational materials and documentation use [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). Keep credits and identify changes when sharing adaptations. See [permissions and exclusions](docs/permissions.md) for third-party works, branding and family records.
