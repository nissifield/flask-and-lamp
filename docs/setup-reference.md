# Detailed setup and reference

This guide preserves the detailed setup, privacy and maintenance instructions previously in the README.

# Flask and Lamp

![Flask and Lamp: Equipping minds. Nurturing faith. Preparing hearts. Christian family learning, inspired by Matthew 25:1–13.](../docs/images/flask-and-lamp-banner.png)

**Equipping minds. Nurturing faith. Preparing hearts.**

Flask and Lamp is a Christian family learning project that brings academic homeschooling and discipleship together. It offers a home-hosted classroom where parents and children can explore Scripture, practise reading and mathematics, and discover the world together.

Inspired by Jesus’ parable of the ten virgins in Matthew 25:1–13, the name reflects a desire to help families prepare: nurturing faith, growing in knowledge of the Bible and encouraging wisdom for everyday life. The flask and lamp remind us to be ready and watchful as we look to Christ.

## Learning together

- **For children:** Read and explore, ask questions, practise new skills and discover how biblical teaching connects with everyday choices.
- **For parents:** Guide learning, share conversations about faith and use lessons, quizzes and reports to support your child's progress.
- **For the family:** Build a learning routine that brings academic discovery, Christian character and thoughtful technology use together.

The starter classroom includes a Good Samaritan Bible lesson, reading comprehension, equal-sharing mathematics and an introduction to plant growth. It uses [Kolibri](https://learningequality.org/kolibri/about-kolibri/) to organise lessons, quizzes and progress reports. Once resources have been imported, they can be accessed without internet while your server and local network are running.

Flask and Lamp is designed to support parents in educating and discipling their children. This is an early preview. The bundled teaching materials demonstrate the software. They are not intended for use as classroom lessons or assessments.

**Early preview.** Start on one computer with fictional accounts. The portal and parent guide are in English. The classroom has its own language selector. Each family runs its own server.

[**Watch the 75-second family demo**](../docs/demo/flask-and-lamp.mp4) · [Transcript and captions](../docs/demo/README.md)

![Flask and lamp family classroom with the Good Samaritan unit](../portal/preview/home.png)

Preview the [Bible lesson](../portal/preview/page0.png), [learner dashboard](../portal/preview/learner.png), [parent report](../portal/preview/report.png) and [administrator library](../portal/preview/admin.png) on GitHub. These examples use fictional accounts.

## Start on one computer

Use [Podman](https://podman.io/docs/installation) as your regular Linux user with [podman-compose](https://pypi.org/project/podman-compose/) 1.6.0, curl and Python 3.10 or later. Leave ports 8080 and 8081 free. On Fedora, install Podman with `sudo dnf install podman pipx` and the Compose provider with `pipx install podman-compose==1.6.0`. Make sure `~/.local/bin` is on your PATH. Run the commands below on the server. Other devices need only a browser.

```sh
git clone --single-branch --branch family-preview-rc2 https://github.com/nissifield/flask-and-lamp.git
cd flask-and-lamp
python3 classroom/start.py
```

For offline lessons, [download the RC2 source ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/tags/family-preview-rc2.zip), extract the whole folder and open <code>docs/start-here.html</code>. Guided recovery needs a Git checkout to identify the version.

### Install the starter classroom

Open the [guided tour](https://localhost:8080/preview/) to see the learner, parent and administrator screens before signing in. The tour uses screenshots from a disposable classroom. Select **Open classroom** to use your own installation.

For a new, unconfigured server, choose **2** and confirm setup once. Follow [the certificate verification instructions](first-run.md#trust-this-classroom) before opening any classroom link. The guide runs the starter installer for you. This imports a local unit and downloads three English picture books from the Book Dash channel. It needs internet during setup. It refuses an existing facility or account file. Keep the server on loopback until setup ends.

Open [the portal](https://localhost:8080/) and select **Open classroom**. The installer saves three randomly generated passwords in `~/.local/share/flask-and-lamp/accounts.json` on the server, readable only by its owner. Store them privately. The file contains the initial values and does not track password changes.

| Username | First task |
| --- | --- |
| `learner` | Open **Family** and start **The Good Samaritan**. Select **I finished this activity**, then read the book. |
| `parent` | Open **Coach → Lessons** or **Coach → Quizzes** to see the Family class reports. |
| `admin` | Open **Facility** to manage classes and accounts, or **Device** to import more materials. |

The four lessons cover Bible study with an optional prayer, reading comprehension, equal sharing and plant growth. The six-question quiz covers the first three lessons. The public **Practice together** pages and home activities work without sign-in and save no progress. Classroom sign-in requires passwords. Registration and guest access are off, and learners see assigned resources only.

### Set up a blank classroom manually instead

Use this route on a **fresh computer or isolated test installation** to skip the starter accounts, lessons and books. It leaves the public demo pages available. It does not clear an existing classroom. If you already have a classroom, keep its storage and use **Device → Channels → Import** to add resources.

[Install the prerequisites](first-run.md#choose-a-classroom-path) and stop before the numbered menu. In the project folder, run these commands as your regular Linux user. Stop at the first error. The checks are for a new, default local installation only.

```sh
python3 classroom/preflight.py &&
podman-compose -f compose.yaml -f compose.https.yaml up -d --wait --wait-timeout 180 &&
python3 classroom/certificate.py
```

1. [Verify the certificate](first-run.md#trust-this-classroom) before opening the portal. Keep both ports on this computer. The first person to complete setup becomes the administrator.
2. Read the portal’s **Parent guide**. Choose **Open classroom**, then **Group learning** and create a new facility. Disable guest access and self-registration. Require learner passwords. Save your administrator password privately. There is no starter login file.
3. To try an import, choose **Device → Channels → Import** and select a Kolibri channel from an available source. Check one resource before assigning it to a fictional learner. The [planner’s lesson packs](own-materials.md#import-a-lesson-pack) are separate.

To pause, sign out and run `podman-compose -f compose.yaml -f compose.https.yaml stop`. To resume, use the same Linux account and folder. Run `podman-compose -f compose.yaml -f compose.https.yaml start`, wait for the services and run `python3 classroom/certificate.py` again. Stop if verification fails. Skip the numbered starter menu for this manual installation.

## Family hub

Open the [Family hub](https://localhost:8080/family/) from the home page. Sign in to the classroom to use its reports and settings. The public rule builder works locally in a browser. It can prepare a disabled OpenWrt internet schedule for a group of devices, an AdGuard Home block list for one client or a Firefox website policy. Review each file before installing it. The hub has no control over the router or devices.

[Home Wi-Fi and Tailscale](../docs/android.md#enable-both-connections) can share one phone pairing. Use home Wi-Fi without a VPN, or connect through Tailscale away from home. The [HTTPS classroom](../docs/classroom-https.md) also supports an optional private Tailscale connection.

On a learner’s Android phone, [My Lamp](../docs/my-lamp.md) shows home internet time and optional screen time, opens the classroom and lets a child request 30 more minutes.

Use the [Android parent app](../docs/android.md) or a laptop to [manage several devices](../docs/parent-planner.md#manage-several-devices). Each device can use one restricted key for both pauses and local website filtering. Parents can set [daily limits, bedtime and school hours](../docs/parent-planner.md#daily-budgets-bedtime-and-school-hours), opt into [request notifications](../docs/android.md#request-notifications) and choose a phone lock, app PIN or supported biometrics. Website settings stay private to parents. The optional [Google Family Link guide](../docs/android.md#use-google-family-link-alongside-the-planner) helps parents manage separate Google restrictions.

The [private family planner](../docs/parent-planner.md) runs separately on a trusted Linux account. Use `python3 parent/dashboard.py` on the server or install the [Linux laptop shortcut](../docs/parent-planner.md#linux-laptop-shortcut). Refresh DHCP leases with a dedicated read-only key, save device assignments, build shared domain lists, preview overnight pauses and review disabled OpenWrt drafts. Saved drafts leave the network unchanged. [Apply local website lists](../docs/parent-planner.md#filter-websites-locally) to one spare device using OpenWrt and the existing router DNS service. No additional account is required. For [manual pauses](../docs/parent-planner.md#pause-and-resume-on-demand), pair one device once, then pause it for 30 minutes or resume early. You can add [weekly hours](../docs/parent-planner.md#run-a-weekly-schedule-on-one-device) to the same pairing after a separate review. A separate [ten-minute trial](../docs/parent-planner.md#test-one-device-on-openwrt) is available. Both cover new IPv4 internet connections. Use [NextDNS list review](../docs/parent-planner.md#publish-custom-lists-to-nextdns) offline or start the planner with `--nextdns` to publish to a dedicated profile. Publishing does not change device routing.

Run the [disposable family test](../docs/handoff.md#reproduce-the-family-pilot) to exercise the classroom, router and parent controls with fictional accounts. See the [OpenWrt and Raspberry Pi pilot](../docs/family-appliance.md) for a test plan, software and book credits, and the proposed hardware kit. See [project licences and exclusions](permissions.md) for original code, teaching materials, documentation and separately reviewed components.

## Other devices and families

For home devices, follow [Encrypted classroom on the home LAN](../docs/classroom-https.md) to protect sign-in and embedded activities on both ports. A dedicated browser profile can trust the classroom certificate without changing system trust.

The [HTTPS guide](classroom-https.md#switch-an-existing-classroom) explains how to set the private LAN address and verify both ports. The base file alone permits only a local HTTP preview with fictional data. Keep all services off public Wi-Fi and the public internet. Never forward these ports from your router.

The assigned-only setting controls classroom browsing. On the local network, someone with an exact resource link can still retrieve an activity or quiz file without signing in. Use the quiz for practice and keep confidential materials out of the library.

Start with one class per household and [class coaches](https://kolibri.readthedocs.io/en/latest/manage/user_roles.html) assigned only to their own class. All coaches of a shared class can see its learners’ progress. Administrators have broad access. Use separate installations for households that need independent data boundaries. Sign out before handing a device to someone else.

With sign-in required, learners may still browse the shared library. For assigned materials only, an administrator can choose the [assigned-only option in Device → Settings](https://kolibri.readthedocs.io/en/latest/manage/device.html). It applies to the entire server. Coaches must also turn on [lesson visibility](https://kolibri.readthedocs.io/en/latest/coach/lessons.html). Walk through the [parent guide](https://localhost:8080/guide.html) on the host to check both settings.

## Data and maintenance

Kolibri stores accounts, progress, resources and device identity in the Compose volume `classroom`. **Never remove this volume on a valued installation.** Before updating, stop the stack and back up the complete volume including hidden files to protected storage away from this computer. Keep the same user and project name when upgrading. [Kolibri database backups](https://kolibri.readthedocs.io/en/latest/manage/command_line.html) alone omit resources. See the [backup and recovery guide](../docs/recovery.md).

**Already running Docker?** Keep using `docker compose` with the current volume until you [migrate the classroom](../docs/recovery.md). Podman and Docker have separate storage. Switching commands alone starts an empty classroom. For a fresh Docker installation only, use `FLASK_LAMP_ENGINE=docker python3 classroom/install.py`. The installer defaults to `podman-compose` and never silently switches engines.

The [official Kolibri container](https://github.com/learningequality/kolibri/tree/v0.19.5/docker) and [Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) are pinned by digest. Caddy serves the home page and routes requests to Kolibri. Kolibri handles all accounts. Statistics pingback and Zeroconf discovery are disabled. This also disables Kolibri update notices, so check upstream releases manually. Online imports still contact external services.

[Platform comparison](../docs/research.md) · [Resume development](../docs/handoff.md) · [Ponytail team](../AGENTS.md)
