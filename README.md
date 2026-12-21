# Flask and lamp

A self-hosted learning portal for a family or trusted parent group. Try three short activities immediately, then use [Kolibri](https://learningequality.org/kolibri/about-kolibri/) to assign lessons, run quizzes and review progress. Once imported, resources live on your server. A browser can reach them without internet while the server and local network are running.

**Early preview.** Start on one computer with fictional accounts. The portal and parent guide are in English. The classroom has its own language selector. The repository contains software and instructions only. Each family runs its own server.

![The family classroom, parent guide and three activities](docs/home.png)

## Start on one computer

Install [Docker with Compose](https://docs.docker.com/compose/install/) using a current Docker Engine (28 or newer). Leave ports 8080 and 8081 free. Start Docker, then run these commands in a terminal.

```sh
git clone https://github.com/nissifield/flask-and-lamp.git
cd flask-and-lamp
docker compose up -d --wait
```

You can also [download the ZIP](https://github.com/nissifield/flask-and-lamp/archive/refs/heads/main.zip), extract it and run the last command inside the extracted folder.

1. Open [Flask and lamp](http://127.0.0.1:8080/) on that computer. Select **Parent guide** for the walkthrough. Keep this address bookmarked.
2. The first visitor to finish classroom setup becomes administrator. Select **Group learning** for managed accounts. Disable guest access and self-registration and require learner passwords. These are choices in the wizard.
3. Import one small resource and create a class. Preview materials before assigning them. The three home activities work separately and never save progress.

Run `docker compose stop` to pause and `docker compose up -d --wait` to resume. For troubleshooting use `docker compose ps` and `docker compose logs --tail 50`. Keep logs private. Run `sh tests/smoke.sh` with curl on the host to check a default install.

## Other devices and families

After setup, an adult can opt into a **trusted private network**. Put the host computer’s private IPv4 address in a file named `.env` beside `compose.yaml`, for example `PORTAL_IP=192.168.1.42`. Run `docker compose up -d --wait` again. Open `http://192.168.1.42:8080/` with your actual address on the host and other devices. Allow only trusted devices to reach both ports. Port 8081 serves embedded activities. Remove the setting and repeat the command to return to host-only mode.

This preview uses HTTP. Traffic, including sign-in, is unencrypted. Use test data. Avoid public Wi-Fi, port forwarding and internet exposure. See [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/). A secure remote deployment is future work.

Start with one class per household and [class coaches](https://kolibri.readthedocs.io/en/latest/manage/user_roles.html) assigned only to their own class. All coaches of a shared class can see its learners’ progress. Administrators have broad access. Use separate installations for households that need independent data boundaries. Sign out before handing a device to someone else.

## Data and maintenance

Kolibri stores accounts, progress, resources and device identity in the Compose volume `classroom`. **Never run `docker compose down -v` on a valued installation.** Before updating, stop the stack and back up the complete volume including hidden files to protected storage away from this computer. Keep the same Compose project name when upgrading. [Kolibri database backups](https://kolibri.readthedocs.io/en/latest/manage/command_line.html) alone omit resources. Recovery and failover still need testing.

The [official Kolibri container](https://github.com/learningequality/kolibri/tree/v0.19.5/docker) and [Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) are pinned by digest. Caddy serves the home page and routes requests to Kolibri. Kolibri handles all accounts. Statistics pingback and Zeroconf discovery are disabled. This also disables Kolibri update notices, so check upstream releases manually. Online imports still contact external services.

[Platform comparison](docs/research.md) · [Resume development](docs/handoff.md) · [Ponytail team](AGENTS.md)
