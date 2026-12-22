# Flask and lamp

A self-hosted learning portal for a family or trusted parent group. Explore the Good Samaritan, reading and math together, then use [Kolibri](https://learningequality.org/kolibri/about-kolibri/) to assign lessons, run quizzes and review progress. Once imported, resources live on your server. A browser can reach them without internet while the server and local network are running.

**Early preview.** Start on one computer with fictional accounts. The portal and parent guide are in English. The classroom has its own language selector. The repository contains software and instructions only. Each family runs its own server.

![Flask and lamp family classroom with the Good Samaritan unit](portal/preview/home.png)

Preview the [Bible lesson](portal/preview/page0.png), [learner dashboard](portal/preview/learner.png), [parent report](portal/preview/report.png) and [administrator library](portal/preview/admin.png) on GitHub. These examples use fictional accounts.

## Start on one computer

Install [Docker with Compose](https://docs.docker.com/compose/install/) using a current Docker Engine (28 or newer). Leave ports 8080 and 8081 free. Start Docker, then run these commands in a terminal.

```sh
git clone https://github.com/nissifield/flask-and-lamp.git
cd flask-and-lamp
docker compose up -d --wait
```

You can also [download the ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/heads/main.zip), extract it and run the last command inside the extracted folder.

### Install the starter classroom

Open the [guided tour](http://127.0.0.1:8080/preview/) to see the learner, parent and administrator screens before signing in. The tour uses screenshots from a disposable classroom. Select **Open classroom** to use your own installation.

For a new, unconfigured server, run `python3 classroom/install.py` from this folder after Docker starts. This imports a local unit and downloads three English picture books from the Book Dash channel. It needs internet during setup. It refuses an existing facility or account file. Keep the server on loopback until setup ends.

Open [the portal](http://127.0.0.1:8080/) and select **Open classroom**. The installer saves three randomly generated passwords in `~/.local/share/flask-and-lamp/accounts.json` on the server, readable only by its owner. Store them privately. The file contains the initial values and does not track password changes.

| Username | First task |
| --- | --- |
| `learner` | Open **Family** and start **The Good Samaritan**. Select **I finished this activity**, then read the book. |
| `parent` | Open **Coach → Lessons** or **Coach → Quizzes** to see the Family class reports. |
| `admin` | Open **Facility** to manage classes and accounts, or **Device** to import more materials. |

The four lessons cover Bible study with an optional prayer, reading comprehension, equal sharing and plant growth. The six-question quiz covers the first three lessons. The public **Practice together** pages and home activities work without sign-in and save no progress. Classroom sign-in requires passwords. Registration and guest access are off, and learners see assigned resources only.

### Set up a blank classroom manually instead

1. Open [Flask and lamp](http://127.0.0.1:8080/) on that computer. Select **Parent guide** for the walkthrough. Keep this address bookmarked.
2. The first visitor to finish classroom setup becomes administrator. Select **Group learning** for managed accounts. Disable guest access and self-registration and require learner passwords. These are choices in the wizard.
3. Import one small resource and create a class. Preview materials before assigning them. The three home activities work separately and never save progress.

Run `docker compose stop` to pause and `docker compose up -d --wait` to resume. For troubleshooting use `docker compose ps` and `docker compose logs --tail 50`. Keep logs private. Run `sh tests/smoke.sh` with curl on the host to check a default install.

## Other devices and families

After setup, an adult can opt into a **trusted private network**. Put the host computer’s private IPv4 address in a file named `.env` beside `compose.yaml`, for example `PORTAL_IP=192.168.1.42`. Run `docker compose up -d --wait` again. Open `http://192.168.1.42:8080/` with your actual address on the host and other devices. Allow only trusted devices to reach both ports. Port 8081 serves embedded activities. Remove the setting and repeat the command to return to host-only mode.

This preview uses HTTP. Traffic, including sign-in, is unencrypted. Use test data. Avoid public Wi-Fi, port forwarding and internet exposure. See [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/). A secure remote deployment is future work.

The assigned-only setting controls classroom browsing. On the local network, someone with an exact resource link can still retrieve an activity or quiz file without signing in. Use the quiz for practice and keep confidential materials out of the library.

Start with one class per household and [class coaches](https://kolibri.readthedocs.io/en/latest/manage/user_roles.html) assigned only to their own class. All coaches of a shared class can see its learners’ progress. Administrators have broad access. Use separate installations for households that need independent data boundaries. Sign out before handing a device to someone else.

With sign-in required, learners may still browse the shared library. For assigned materials only, an administrator can choose the [assigned-only option in Device → Settings](https://kolibri.readthedocs.io/en/latest/manage/device.html). It applies to the entire server. Coaches must also turn on [lesson visibility](https://kolibri.readthedocs.io/en/latest/coach/lessons.html). Walk through the [parent guide](http://127.0.0.1:8080/guide.html) on the host to check both settings.

## Data and maintenance

Kolibri stores accounts, progress, resources and device identity in the Compose volume `classroom`. **Never run `docker compose down -v` on a valued installation.** Before updating, stop the stack and back up the complete volume including hidden files to protected storage away from this computer. Keep the same Compose project name when upgrading. [Kolibri database backups](https://kolibri.readthedocs.io/en/latest/manage/command_line.html) alone omit resources. A [same-machine restore rehearsal](docs/recovery.md) preserved a book and progress with fictional accounts. Recovery on another host and automatic failover remain untested.

The [official Kolibri container](https://github.com/learningequality/kolibri/tree/v0.19.5/docker) and [Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) are pinned by digest. Caddy serves the home page and routes requests to Kolibri. Kolibri handles all accounts. Statistics pingback and Zeroconf discovery are disabled. This also disables Kolibri update notices, so check upstream releases manually. Online imports still contact external services.

[Platform comparison](docs/research.md) · [Resume development](docs/handoff.md) · [Ponytail team](AGENTS.md)
