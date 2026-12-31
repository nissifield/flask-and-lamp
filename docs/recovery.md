# Back up or move a classroom

**Installed the RC9.2 desktop app?** Use [desktop backup and recovery](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/desktop-recovery.md) and keep both folders with the matching installer. For [backups from RC9.1 or RC9.1.1](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/desktop-install.md#bring-a-backup-from-rc91-or-rc911), use a clean destination and keep the original classroom off. For a manual RC9.2 setup, use [the source guide](https://github.com/nissifield/flask-and-lamp/blob/family-preview-rc9.2/docs/recovery.md).

The instructions below are for `main`. Start with fictional records. A working sign-in page alone cannot tell you whether a learner’s work survived.

## What to keep

| Where it lives | What to save |
| --- | --- |
| Classroom volume | Accounts, progress, sessions, books and device identity. Keep the whole volume, including hidden files. |
| HTTPS volume | The matching certificate authority and its private signing keys. Keep this archive off client devices. |
| Server account | Keep the original public `~/.local/share/flask-and-lamp/classroom.crt`, project version, owner and startup settings. A starter’s `accounts.json` holds initial passwords only. Store current logins privately. |
| [Device planner](parent-planner.md) | Preserve `~/.local/share/flask-and-lamp/parent/` separately with its permissions. It may contain plain text and private keys. Keep device and router settings separate from the classroom trial. |
| [Offline evidence](australian-home-education.md) | Save a protected copy for each learner, keep the passphrases separately and check each copy. Keep original work, photos, printed records, drafts and exports separately. |

**The commands below create unencrypted archives.** Use a private encrypted drive outside shared and synced folders. Keep an independent encrypted copy off the computer and store the means to unlock it separately. Never upload archives, keys or [personal details](private-sharing.md) with a support request.

## Podman

These steps are for the default **local HTTPS** installation with rootless Podman. For a custom name, LAN address or different engine, identify the original settings with the owner before proceeding. Never use a starter installer to recover existing data.

### Save both volumes

1. Note a fictional learner’s lesson title, book and reported score. Have everyone sign out. Allow time for an outage.
2. In the original account and project folder, run each line separately in one terminal. Stop on any error. Use the example location only if your home folder is encrypted and private. Otherwise use a dedicated encrypted drive in the `mktemp` command.

```sh
umask 077
backup_dir=$(mktemp -d "$HOME/classroom-backup.XXXXXXXX")
printf '%s\n' "$backup_dir"
cp "$HOME/.local/share/flask-and-lamp/classroom.crt" "$backup_dir/classroom.crt"
podman-compose -p flask-and-lamp -f compose.yaml -f compose.https.yaml stop
podman volume export flask-and-lamp_classroom > "$backup_dir/classroom.tar"
podman volume export flask-and-lamp_classroom_tls > "$backup_dir/classroom_tls.tar"
tar -tf "$backup_dir/classroom.tar" | grep -E '(^|/)(db.sqlite3|\.node_id)$'
tar -tf "$backup_dir/classroom_tls.tar" | grep '/root.crt$'
```

Check for `db.sqlite3`, `.node_id` and a path ending in `root.crt`. Record the backup location privately. These checks only confirm that the files are listed.

**Backup only?** [Restart the original](#restart-the-original). **Testing the copy now?** Leave the original stopped. Two copies of the same classroom identity must never run at once.

### Rehearse a restore

Use the same terminal and a clean folder with the same software version. Leave out any `.env`, LAN settings or Compose overrides. The following uses a fresh project on the same host. [Importing into an existing volume](https://docs.podman.io/en/latest/markdown/podman-volume-import.1.html) could mix records. Continue only if both new volumes and both imports succeed.

```sh
trial="lamp-restore-$(python3 -c 'import secrets; print(secrets.token_hex(6))')"
printf '%s\n' "$trial"
podman volume create "${trial}_classroom" &&
  podman volume create "${trial}_classroom_tls" &&
  podman volume import "${trial}_classroom" "$backup_dir/classroom.tar" &&
  podman volume import "${trial}_classroom_tls" "$backup_dir/classroom_tls.tar"
```

Record the trial name privately. Start on this computer only and verify both ports against the saved public certificate.

```sh
PORTAL_IP=127.0.0.1 podman-compose -p "$trial" -f compose.yaml -f compose.https.yaml up -d --wait --wait-timeout 180
test -s "$backup_dir/classroom.crt" &&
  python3 classroom/certificate.py --project "$trial" --output "$backup_dir/classroom.crt"
```

- Expect **Verified both HTTPS ports** and the original fingerprint. If either check fails, stop the trial. Keep the original certificate.
- In the original classroom browser profile, open [the portal](https://localhost:8080/). Stop on any browser warning. An unexpected setup screen means you should check the imported volumes before continuing.
- Sign in as the fictional learner, open the book and lesson, then sign out. As the coach, compare the learner and score with your notes. Sign out. Changes in this trial stay in the trial.

Check the project name against the trial you recorded. Stop only that project. Keep its volumes until you have checked the original.

```sh
podman-compose -p "${trial:?Check the saved trial name}" -f compose.yaml -f compose.https.yaml down
```

### Restart the original

Confirm the trial has stopped. Return to the original folder and account. Leave both original volumes intact.

```sh
podman-compose -p flask-and-lamp -f compose.yaml -f compose.https.yaml start
```

Wait for startup. Run `python3 classroom/certificate.py` and check the original report again. This rehearsal does not establish recovery on replacement hardware. Plan a separate test with a trusted helper using the independent copy, saved settings and separate family files.

## Move from Docker to Podman

**Older local HTTP trial only.** For an existing HTTPS installation, first arrange a separate backup and restore of the [full certificate volume](classroom-https.md#recovery) with a trusted helper. The Docker example below copies only the classroom.

Use the Docker backup procedure below through step 1. Keep Docker stopped. On the Podman host, use the same pinned project version and an unused volume. From the shell containing the backup path, run the following.

```sh
gzip -dc "$backup_dir/classroom.tgz" > "$backup_dir/classroom.tar"
if podman volume create flask-and-lamp_classroom; then
  podman volume import flask-and-lamp_classroom "$backup_dir/classroom.tar"
fi
```

Continue only after all commands succeed. If the volume already exists, investigate it before proceeding. For this local HTTP trial start with `PORTAL_IP=127.0.0.1 podman-compose -p flask-and-lamp -f compose.yaml up -d --wait --wait-timeout 180`. Keep the trial on the same computer.

Check the address, sign-in, book, learner progress and coach report before resuming use. Do not run the starter installer on a restore. To roll back before making new changes, stop the Podman project, then restart the original Docker project. Keep the original volume and backup. Any later edits made under Podman will exist only in the new volume.

The initial password file lives outside the volume in `~/.local/share/flask-and-lamp/accounts.json`. When changing hosts, transfer that file privately if needed and check local network settings separately.

## Existing Docker installations

**Local HTTP rehearsal only.** Keep HTTPS installations on their original configuration. This example cannot recover their private authority. Use fictional accounts on one computer. Start in the project folder with Docker Compose and a working classroom. Make a visible lesson, complete it and check the coach report first. Write down the expected resource title and completion count. Allow time for an outage. No one should use the classroom during this exercise.

Kolibri stores the library, progress, accounts and device identity together. This exercise uses a [full Docker volume archive](https://docs.docker.com/engine/storage/volumes/#back-up-restore-or-migrate-data-volumes). It also copies existing sessions. Sign out first. The archive is **unencrypted**. Keep it outside the repository on private, protected storage. This same-machine exercise cannot protect against loss of the computer.

## 1. Stop and copy

Use one shell for all steps. If you normally supply a project name or Compose file, use the same settings for the original. Confirm that `docker compose ps` shows your expected services. If a command fails, stop and investigate before continuing.

```sh
docker compose ps
umask 077
backup_dir=$(mktemp -d "$HOME/classroom-backup.XXXXXXXX")
printf '%s\n' "$backup_dir"
docker compose stop
docker compose run --rm --no-deps -T --entrypoint sh kolibri -ec '
  test -s /kolibri/.node_id
  test -s /kolibri/db.sqlite3
  tar -C /kolibri -czf - .
' > "$backup_dir/classroom.tgz"
tar -tzf "$backup_dir/classroom.tgz" > /dev/null
```

Record the printed directory privately. Keep the original stopped. The copied device identity must never be active on two servers at once.

## 2. Restore a trusted copy into an empty volume

Use a fresh project name. The example derives one from the random backup directory. The restore refuses a nonempty volume. The test configuration gives Kolibri an internal network. Caddy also has a network for the host's two loopback ports. The original server stays stopped.

```sh
trial="trial-$(basename "$backup_dir" | tr '[:upper:].' '[:lower:]-')"
cat > "$backup_dir/isolated.yaml" <<'YAML'
services:
  portal:
    networks: [default, local]
networks:
  default:
    internal: true
  local: {}
YAML
trial_compose() {
  PORTAL_IP=127.0.0.1 docker compose -p "$trial" -f compose.yaml -f "$backup_dir/isolated.yaml" "$@"
}
trial_compose run --rm --no-deps -T --entrypoint sh kolibri -ec '
  test -z "$(ls -A /kolibri)"
  tar -C /kolibri -xzf -
' < "$backup_dir/classroom.tgz"
trial_compose up -d --wait
sh tests/smoke.sh
```

Open a fresh browser profile. Sign in with the original fictional learner, reopen the lesson and confirm the book actually renders. Sign out. Sign in as the coach and compare the completion count. If you change anything during this drill, it stays in the trial only.

## 3. Stop the trial before restarting the original

```sh
trial_compose down
trial_compose ps
docker compose start
PORTAL_SCHEME=http PORTAL_IP=127.0.0.1 sh tests/smoke.sh
```

Confirm the trial is stopped before starting the original. Check the original report again. The trial volume remains separate so you can investigate a failed restore. Record its project name privately. Remove only the disposable trial data after checking its identity. Never remove the original volume.

The rehearsal covers a compatible restore on one host. Before using personal data, arrange protected transport, independently stored encrypted backups, key recovery and a replacement-host drill.
