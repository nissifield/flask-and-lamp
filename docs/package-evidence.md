# Package evidence for the rights review

**Pending for all routes.** This sample for [#116](https://github.com/nissifield/flask-and-lamp/issues/116) records what a recipient could receive. It grants no permission to distribute. Keep the [rights register](rights-register.md) and the final package review together.

The operator checked [development revision `afd4e7f86c20b57f7c1fa91f79f0236eb603639f`](https://github.com/nissifield/flask-and-lamp/tree/afd4e7f86c20b57f7c1fa91f79f0236eb603639f). At [main revision `a7418adce2a05b4abe20feb21110395048d5a186`](https://github.com/nissifield/flask-and-lamp/tree/a7418adce2a05b4abe20feb21110395048d5a186), the parent build omits `learning.js` and `providers.js`, and four HTML files differ inside `australia.zip`. Repeat the review on the actual candidate.

The table describes the earlier revision above. The candidate has 20 members in the Australian ZIP and 14 in the bridge ZIP. Each includes the updated printable `CREDITS.html`, `LICENSE` and `LICENSES/CC-BY-SA-4.0.txt`. Compare every member with the matching revision. The original PDFs are unchanged. Keep the sheet with printed copies and check embedded items separately.

## What to review before sharing

| Route | Observed in this sample | Pending decision |
| --- | --- | --- |
| Unsigned parent APK | ZXing Core 3.5.3, attributed to the ZXing authors in [android/NOTICE](../android/NOTICE). The cached JAR matched the [build pin](../android/build.sh). The packaged `assets/NOTICE` matched byte for byte. | Compare with the [versioned upstream terms](https://github.com/zxing/zxing/blob/zxing-3.5.3/LICENSE), document changes and make the notice easy to find offline. Recheck the signed package separately. Exclude household routes and certificates. |
| Kolibri image, Linux AMD64 | 10 layers, Debian 13.6, 87 package records. The [Kolibri source revision](https://github.com/learningequality/kolibri/tree/da33c75add4575bd3e1b84b19cbdaa924003243d) is from its image label. The installed wheel lists 59 files called `METADATA`, including its own. Nested notices cover Django 3.2.25, SQLAlchemy 1.4.52 and Django admin fonts, images and jQuery. | Inspect the embedded packages under `kolibri/dist/` as well as the OS packages. Match exact sources, notices and modifications before preloading. A top-level Python package list misses nested copies. |
| Caddy image, Linux AMD64 | 5 layers, Alpine 3.24.4, 32 package records. The image label gives no source revision. The Alpine package database marks BusyBox 1.37.0-r31 as GPL-2.0-only. | Obtain the exact image build recipe, package sources and patches. Review notices and corresponding-source delivery for the shipped binaries. Check other architectures separately. |
| Offline kits and paper | `australia.zip` has 17 members and `bridge-kit.zip` has 11. `materials/terms/willow-bend-learner-a4.pdf` and `materials/practice/bridges-week-teaching-guide.pdf` include subsets of Noto Sans Regular and Liberation Serif Bold. Neither kit lists a separate credits file. | Match the actual font builds to evidence and check embedding terms. Decide which credits must accompany the printout or ZIP. Trace lessons and illustrations separately. The three referenced Book Dash editions remain unverified. |

## Repeat offline

Use a clean disposable checkout of the development revision above. Keep output private. Use Python 3, Poppler, JDK 17, Android SDK Platform 35 and Build Tools 35.0.0, unzip and a previously cached JAR. Disconnect networking first. Stop if an input is missing. No signing or phone is required.

```sh
set -eu
test "$(git rev-parse HEAD)" = afd4e7f86c20b57f7c1fa91f79f0236eb603639f
test -z "$(git status --porcelain)"
python3 -B tests/review_inventory.py
python3 -B tests/rights_register.py
jarfile="${XDG_CACHE_HOME:-$HOME/.cache}/flask-and-lamp/core-3.5.3.jar"
test -f "$jarfile"
android/build.sh --unsigned
python3 -B tests/parent_package.py
unzip -p android/build/Flask-and-Lamp-unsigned.apk assets/NOTICE | cmp - android/NOTICE
```

The package test also rejects a missing notice, a stale asset and a fictional household route. To inspect the two sample PDFs, run `pdffonts` on each named path. A successful comparison establishes only which bytes were reviewed.

For the images, use a separate disposable Linux AMD64 host with both [Compose pins](../compose.yaml) already cached in rootless Podman. These commands inspect the installed filesystems without starting classroom services, publishing ports or mounting household data.

```sh
set -eu
kolibri=ghcr.io/learningequality/kolibri@sha256:19810f674f1e94a4f925f4f45f8a45de1735310e83540361c4e8614eca34a9fe
caddy=docker.io/library/caddy@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0
test "$(podman info --format '{{.Host.Security.Rootless}}')" = true
for image in "$kolibri" "$caddy"
do
  grep -Fqx "    image: $image" compose.yaml
  test "$(podman image inspect --format '{{.Os}}/{{.Architecture}}' "$image")" = linux/amd64
  podman image inspect --format '{{.Digest}} {{len .RootFS.Layers}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$image"
done
inspect_package() {
  podman run --rm --pull=never --network=none --read-only --image-volume=ignore \
    --cap-drop=all --security-opt=no-new-privileges --entrypoint /bin/sh "$1" -ec "$2"
}
inspect_package "$kolibri" '
  cat /etc/debian_version
  grep -c "^Package:" /var/lib/dpkg/status
  python -B -c "import importlib.metadata as m
files = m.distribution(\"kolibri\").files
print(sum(p.name == \"METADATA\" for p in files))
for p in files:
    if p.name.startswith(\"LICENSE\"):
        print(p)"
'
inspect_package "$caddy" '
  cat /etc/alpine-release
  grep -c "^P:" /lib/apk/db/installed
  sed -n "/^P:busybox$/,/^$/p" /lib/apk/db/installed | grep -E "^[PVL]:"
'
```

The checks exited 0 on the reviewed inputs. No ARM64 image, signed APK, installed book, physical printout or complete layer-by-layer source inventory was assessed. Unknown rights, missing credits or changed inputs leave that route pending for an independent reviewer.
