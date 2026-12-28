# Back up or move a classroom

**HTTPS installations** · Back up [the certificate volume](classroom-https.md#recovery) separately from the classroom. Keep both offline during a backup. Use the original HTTPS Compose files when restarting. Base-only examples below are for isolated HTTP previews. Never serve an HTTP restore on the LAN.

## Podman

Use the same Linux account that runs the server. Sign everyone out, note a lesson title and a report result, and plan for a short outage. The full volume contains accounts, sessions, progress, books and device identity. The archive is unencrypted, so store it privately outside Git and keep an encrypted copy off the server. Keep the original stopped while the restored device is active.

Run these commands from the project directory in one shell, stopping on any error. The default project uses `flask-and-lamp_classroom`. If you changed the project name, check the volume with `podman volume ls` and substitute the correct name.

```sh
umask 077
backup_dir=$(mktemp -d "$HOME/classroom-backup.XXXXXXXX")
printf '%s\n' "$backup_dir"
podman-compose stop
podman volume export flask-and-lamp_classroom > "$backup_dir/classroom.tar"
tar -tf "$backup_dir/classroom.tar" | grep -E '(^|/)(db.sqlite3|\.node_id)$'
```

Confirm both files are listed. For a backup only, resume with `podman-compose start`. To rehearse a restore, leave the original stopped. Choose a fresh project name for each trial. [Podman import](https://docs.podman.io/en/latest/markdown/podman-volume-import.1.html) merges contents, so the commands below import only if creation of a new volume succeeds.

```sh
trial=lamp-rehearsal
if podman volume create "${trial}_classroom"; then
  podman volume import "${trial}_classroom" "$backup_dir/classroom.tar"
fi
```

After a successful import, start the trial on loopback. Use a checkout without LAN overrides for this rehearsal.

```sh
PORTAL_IP=127.0.0.1 podman-compose -p "$trial" -f compose.yaml up -d --wait --wait-timeout 180
PORTAL_IP=127.0.0.1 sh tests/smoke.sh
```

Expect sign-in. If you see initial setup, stop and check the selected volume. Verify the book and report with the existing logins. Stop the trial with `podman-compose -p "$trial" -f compose.yaml down` before restarting the original. Keep the trial volume until you have checked the original.

## Move from Docker to Podman

Use the Docker backup procedure below through step 1. Keep Docker stopped. On the Podman host, use the same pinned project version and an unused volume. From the shell containing the backup path, run the following.

```sh
gzip -dc "$backup_dir/classroom.tgz" > "$backup_dir/classroom.tar"
if podman volume create flask-and-lamp_classroom; then
  podman volume import flask-and-lamp_classroom "$backup_dir/classroom.tar"
fi
```

Continue only after all commands succeed. If the volume already exists, investigate it before proceeding. For HTTPS restore the matching certificate volume before startup and use `podman-compose -f compose.yaml -f compose.https.yaml up -d --wait --wait-timeout 180`. Keep any previous LAN override before the HTTPS file. The tested provider ignored `COMPOSE_FILE` inside `.env` when selecting files.

Check the address, sign-in, book, learner progress and coach report before resuming use. Do not run the starter installer on a restore. To roll back before making new changes, stop the Podman project, then restart the original Docker project. Keep the original volume and backup. Any later edits made under Podman will exist only in the new volume.

The initial password file lives outside the volume in `~/.local/share/flask-and-lamp/accounts.json`. When changing hosts, transfer that file privately if needed and check local network settings separately.

## Existing Docker installations

Use fictional accounts on one computer. Start in the project folder with Docker Compose and a working classroom. Make a visible lesson, complete it and check the coach report first. Write down the expected resource title and completion count. Allow time for an outage. No one should use the classroom during this exercise.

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
# For HTTPS, use the saved classroom root and original hostname.
PORTAL_SCHEME=https PORTAL_IP=localhost CURL_CA_BUNDLE="$HOME/.local/share/flask-and-lamp/classroom.crt" sh tests/smoke.sh
```

Confirm the trial is stopped before starting the original. Check the original report again. The trial volume remains separate so you can investigate a failed restore. Record its project name privately. Remove only the disposable trial data after checking its identity. Never remove the original volume.

The rehearsal covers a compatible restore on one host. Before using personal data, arrange protected transport, independently stored encrypted backups, key recovery and a replacement-host drill.
