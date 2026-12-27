# Flask and Lamp

![Flask and Lamp: Equipping minds. Nurturing faith. Preparing hearts. Christian family learning, inspired by Matthew 25:1–13.](docs/images/flask-and-lamp-banner.png)

**Equipping minds. Nurturing faith. Preparing hearts.**

Flask and Lamp brings academic homeschooling and Christian discipleship together in a home-hosted classroom. Parents and children can explore Scripture, practise reading and mathematics, and discover the world together.

Inspired by Jesus' parable of the ten virgins in Matthew 25:1–13, the name reflects a desire to nurture faith, grow in biblical knowledge and prepare with wisdom as we look to Christ.

**Early preview:** This project supports family learning; it is not a complete homeschooling curriculum. Start with fictional accounts. The portal and parent guide are in English; the classroom has a language selector.

[Watch the family demo](docs/demo/flask-and-lamp.mp4) · [Transcript and captions](docs/demo/README.md) · [Preview the classroom](portal/preview/home.png)

## Learn together

The starter unit connects the Good Samaritan with reading, equal sharing and plant growth. Using [Kolibri](https://learningequality.org/kolibri/about-kolibri/), parents can assign lessons and quizzes and review progress. The public practice activities do not require sign-in or save progress.

Once imported, resources are available without internet while the server and local network are running. Internet is needed for the initial download.

## Get started

On a Linux computer, install [Podman](https://podman.io/docs/installation), Python 3 and [podman-compose](https://pypi.org/project/podman-compose/) 1.6.0. Leave ports 8080 and 8081 free. Run as your regular user:

```sh
git clone https://github.com/nissifield/flask-and-lamp.git
cd flask-and-lamp
podman-compose up -d --wait --wait-timeout 180
```

On Fedora, install Podman and pipx with `sudo dnf install podman pipx`, then install the Compose provider with `pipx install podman-compose==1.6.0`. Ensure `~/.local/bin` is on your PATH.

When the services are healthy, run `python3 classroom/install.py` to install the starter classroom on a **new, unconfigured server**. Keep it on loopback during setup. The installer downloads three English picture books and refuses an existing facility or account file.

Open [the portal](http://127.0.0.1:8080/) and select **Open classroom**. The initial learner, parent and admin passwords are stored in `~/.local/share/flask-and-lamp/accounts.json` on the server; keep them private. This file does not track later password changes. The [guided tour](http://127.0.0.1:8080/preview/) shows fictional accounts.

- **Learner:** Open **Family** and start **The Good Samaritan**.
- **Parent:** Open **Coach → Lessons** or **Coach → Quizzes** for reports.
- **Admin:** Use **Facility** for accounts and classes, or **Device** to import resources.

For manual setup, troubleshooting and other options, see the [detailed setup reference](docs/setup-reference.md).

## Family technology

The [Family hub](http://127.0.0.1:8080/family/) links to classroom reports and can prepare device rules; its rule builder does not apply them. The separate [parent planner](docs/parent-planner.md) and [Android parent app](docs/android.md) support schedules and controls with the required setup. [My Lamp](docs/my-lamp.md) lets a child open the classroom and request extra time.

OpenWrt pauses cover new IPv4 internet connections through the managed home network. Mobile data, other networks and offline apps are outside this control. Review the linked guides before enabling controls.

## Privacy and care

- The default preview uses **unencrypted HTTP**. Use fictional data, keep it on a trusted private network, and avoid port forwarding. For other household devices, follow the [HTTPS setup guide](docs/classroom-https.md).
- Exact local resource links may still provide access without sign-in. Keep confidential material out of the library. Coaches can see their class learners' progress; administrators have wider access. Use separate installations for independent household data.
- **Do not remove the `classroom` volume.** Before updating, stop the stack and back up the entire volume, including hidden files. Follow the [backup and recovery guide](docs/recovery.md). Docker and Podman use separate storage; follow the migration guide before switching.
- Update notices are disabled; check upstream releases manually. Original project files still need an open-source licence.

[Detailed setup and privacy](docs/setup-reference.md) · [Family pilot](docs/family-appliance.md) · [Development handoff](docs/handoff.md) · [Platform comparison](docs/research.md)
