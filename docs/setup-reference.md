# Detailed setup and reference

**Installed from an Ubuntu `.deb`?** [Choose your desktop guide](release-candidate.md). The commands below are for a separate source installation. Keep the app and its saved classroom in their original desktop account.

[Prepare Linux](ubuntu-setup.md) · [Start on one computer](#start-on-one-computer) · [Reopen or recover](first-run.md#return-or-recover) · [Add another device](#other-devices-and-families) · [Back up or update](#data-and-maintenance)

## Flask and Lamp

Use fictional accounts. This guide matches the files in this checkout. If you have a published version, [follow its own setup instructions](release-candidate.md).

## Learning together

The optional Demo uses [Kolibri](https://learningequality.org/kolibri/about-kolibri/) for digital lessons, quizzes and reports. Sample lessons, activities and PDFs demonstrate the software. To use your own resources, [start with an empty classroom](#set-up-a-blank-classroom-manually-instead) or [plan a week](own-materials.md). Downloaded lessons work without internet while the classroom is running. Another device also needs a connection to the classroom computer.

[Watch the earlier family demo](demo/flask-and-lamp.mp4) · [Transcript and captions](demo/README.md) · [Preview the learner dashboard](../portal/preview/learner.png) · [Preview the parent report](../portal/preview/report.png)

## Start on one computer

- **Paper only.** Open [the offline start page](start-here.html) in the extracted folder. No installation is needed.
- **New Linux classroom.** [Prepare Ubuntu](ubuntu-setup.md), then [open the wizard](parent-setup.md). For the [portable kit](portable-kit.md), verify the ZIP and extracted folder first. Use the kit wizard to load the software and create a blank classroom.
- **Existing classroom.** Stay in the same Linux account, folder and installation. [Return or recover](first-run.md#return-or-recover) before attempting setup.

For other Linux hosts, use [rootless Podman](https://podman.io/docs/installation), [podman-compose](https://pypi.org/project/podman-compose/) 1.6.0, Python 3.10 or later, a shell and curl. Leave ports 8080 and 8081 free. Install Git for a source checkout and GnuPG for recovery. On Fedora an administrator can install Podman and pipx with `sudo dnf install podman pipx`. As the regular user run `pipx install podman-compose==1.6.0` and confirm `~/.local/bin` is on your PATH.

### Install the starter classroom

For a new Git installation, open Terminal in the reviewed checkout. Run `python3 -B classroom/start.py` and choose **2**. This creates the sample accounts, imports a local unit and downloads three English picture books. It needs internet during setup. Keep both ports on this computer. Do not run this after using the wizard.

[Verify the certificate](first-run.md#trust-this-classroom) before opening any classroom link. The [guided tour](https://localhost:8080/preview/) shows the learner, parent and administrator screens before sign-in.

Open [the portal](https://localhost:8080/) and select **Open classroom**. The installer saves three randomly generated passwords in `~/.local/share/flask-and-lamp/accounts.json` on the server, readable only by its owner. Open this file privately. It contains only the initial values. Save later password changes separately.

| Username | First task |
| --- | --- |
| `learner` | Open **Family** and start **The Good Samaritan**. Select **I finished this activity**, then read the book. |
| `parent` | Open **Coach → Lessons** or **Coach → Quizzes** to see the Family class reports. |
| `admin` | Open **Facility** to manage classes and accounts, or **Device** to import more materials. |

The four lessons cover Bible study with an optional prayer, reading comprehension, equal sharing and plant growth. The six-question quiz covers the first three lessons. The public **Practice together** pages and home activities work without sign-in and save no progress. Classroom sign-in requires passwords. Registration and guest access are off, and learners see assigned resources only.

### Set up a blank classroom manually instead

Use this route on a **fresh computer or isolated test installation** to skip the starter accounts, lessons and books. It leaves the public demo pages available. It does not clear an existing classroom. If you already have a classroom, keep its storage and use **Device → Channels → Import** to add resources.

[Install the prerequisites](ubuntu-setup.md) and stop before launching the wizard or numbered menu. In the reviewed Git checkout, run the following as the regular Linux user. Use this only for a new local classroom. Read the check result before creating anything.

```sh
python3 -B classroom/start.py --check
```

Continue only with **Ready for a new local classroom** and the owner’s approval. This next command starts setup immediately. It checks both HTTPS ports and exports the public certificate.

```sh
python3 -B classroom/start.py --create blank
```

[Verify the certificate and finish privately](assisted-setup.md#finish-privately). The first person to finish becomes administrator. Import classroom resources through **Device → Channels → Import**. The [planner’s lesson packs](own-materials.md#import-a-lesson-pack) are separate.

To pause, sign out and run `podman-compose -f compose.yaml -f compose.https.yaml stop`. To resume, use the same Linux account and folder. Stay signed in to Linux. Run `timeout 180s podman-compose -f compose.yaml -f compose.https.yaml start --wait`. Only after that succeeds, run `python3 -B classroom/start.py --check` again. Stop on any warning. Never run the Demo installer or its retry on a blank classroom.

## Family hub

The [Family hub](https://localhost:8080/family/) links to classroom reports and settings. Its public rule builder prepares draft schedules and website lists in your browser. Review each file before installing it. The hub cannot change your network.

The [private planner](parent-planner.md#open-a-private-session) runs separately on a trusted Linux account. A classroom login cannot open it. Phone apps and network controls are optional.

- [Pair an Android parent phone](android.md) or [open My Lamp](my-lamp.md).
- [Manage several devices](parent-planner.md#manage-several-devices), [review weekly hours](parent-planner.md#run-a-weekly-schedule-on-one-device) or [filter websites locally](parent-planner.md#filter-websites-locally). Test only on a spare device. Internet pauses cover new IPv4 connections through the managed router. Other connections may continue.
- [Review a disposable family trial](handoff.md#reproduce-the-family-pilot), the [equipment pilot](family-appliance.md) and [project licences and exclusions](permissions.md).

## Other devices and families

For home devices, follow [Encrypted classroom on the home LAN](../docs/classroom-https.md) to protect sign-in and embedded activities on both ports. A dedicated browser profile can trust the classroom certificate without changing system trust.

The [HTTPS guide](classroom-https.md#switch-an-existing-classroom) explains how to set the private LAN address and verify both ports. The base file alone permits only a local HTTP preview with fictional data. Keep all services off public Wi-Fi and the public internet. Never forward these ports from your router.

The assigned-only setting controls classroom browsing. On the local network, someone with an exact resource link can still retrieve an activity or quiz file without signing in. Use the quiz for practice and keep confidential materials out of the library.

Start with one class per household and [class coaches](https://kolibri.readthedocs.io/en/latest/manage/user_roles.html) assigned only to their own class. All coaches of a shared class can see its learners’ progress. Administrators have broad access. Use separate installations for households that need independent data boundaries. Sign out before handing a device to someone else.

With sign-in required, learners may still browse the shared library. For assigned materials only, an administrator can choose the [assigned-only option in Device → Settings](https://kolibri.readthedocs.io/en/latest/manage/device.html). It applies to the entire server. Coaches must also turn on [lesson visibility](https://kolibri.readthedocs.io/en/latest/coach/lessons.html). Walk through the [parent guide](https://localhost:8080/guide.html) on the host to check both settings.

## Data and maintenance

[Inventory your records](recovery.md#where-are-our-records) before changing anything. Keep both the `classroom` volume with accounts, progress, resources and identity and the `classroom_tls` volume with private signing keys. **Never remove either volume to fix a problem.** A database copy alone omits resources. Keep the planner, offline evidence, downloads and originals separately. [Rehearse recovery](recovery-check.md) before [updating](upgrade.md).

**Already running Docker?** Keep using `docker compose` with the current volumes until you [migrate the classroom](recovery.md#move-from-docker-to-podman). Podman and Docker have separate storage. Changing commands alone can start an empty classroom.

In a Git checkout the [official Kolibri container](https://github.com/learningequality/kolibri/tree/v0.19.5/docker) and [Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) are pinned by digest. The portable kit uses local image IDs. Caddy serves the home page and routes requests to Kolibri. Kolibri handles all accounts. Statistics pingback and Zeroconf discovery are disabled. This also disables Kolibri update notices, so check upstream releases manually. Online imports still contact external services.

[Platform comparison](../docs/research.md) · [Resume development](../docs/handoff.md) · [Ponytail team](../AGENTS.md)
