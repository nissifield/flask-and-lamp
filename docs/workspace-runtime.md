# Two adults try Office on one computer

This optional preview uses fictional accounts and files. It starts a temporary Nextcloud and Euro-Office on the same Linux desktop and deletes the workspace on normal exit. **Keep real documents, family records and passwords out.** Run it separately from the classroom. Ordinary teaching needs none of these tools.

**Before choosing an editor**, keep the original and work on a separate copy. In this trial a Word field lost its text restriction, chart bars disappeared and a slide title could be cut short. Reopen your copy in the original desktop app. Check the fields, chart bars and both slide titles. A save message or printed PDF cannot confirm that the editable file is intact. See [the compatibility checks](https://github.com/nissifield/flask-and-lamp/issues/227).

**If a window disconnects, stop the trial.** After reconnecting, the editor showed “All changes saved” even though part of one person’s edit was missing in all three formats. For work you need to keep, use a separate copy in your desktop app.

Wait until the Office files window or terminal says **River and Garden are connected** before typing. After opening both editors, the trial gives both windows up to one minute to show two writers. If it cannot confirm both writers, or detects a connection loss during startup or editing, it stops both windows. A quick reconnect does not clear the warning. Check the final message before starting again with a blank file. The trial cannot detect every stall or recover lost work.

## Prepare the lab once

An administrator needs Linux on AMD64, local rootless Podman with memory and CPU limits, OpenSSL, NSS `certutil`, Python with venv, curl and a working sandboxed Chromium desktop. The automated print check also needs LibreOffice and Poppler's `pdftotext`. The three cached container images total about 4.6 GB on the test machine. Leave extra space for downloads, Chromium and temporary data. The editor and Files containers have 2400 MiB and 1200 MiB limits respectively. Allow additional memory for the browser, proxy and host. These figures describe the test, not a supported hardware minimum.

Run from the checkout in a personal shell. These preparation commands download third-party software. Read the [Nextcloud integration notes](https://nextcloud.com/blog/how-to-install-euro-office/), [connector listing](https://apps.nextcloud.com/apps/eurooffice) and [document server release](https://github.com/nextcloud-releases/Office-DocumentServer/releases/tag/v9.3.10) first. Keep the cache outside the checkout and any synced folder. Do not run as root.

```sh
umask 077
cache="$HOME/.cache/flask-RC5-operator"
mkdir -p "$cache"
python3 -m venv "$cache/venv"
. "$cache/venv/bin/activate"
python -m pip install playwright==1.66.1 python-docx==1.2.0 openpyxl==3.1.5 python-pptx==1.0.2 Pillow==12.3.0
python -m playwright install chromium

# Use the same exact image digests as the local launcher.
python - <<'PY'
from workspace.runtime.lab import NEXT, DOCS, PROXY
import subprocess
for image in (NEXT, DOCS, PROXY):
    subprocess.run(["podman", "--remote=false", "pull", image], check=True)
PY

curl -q --proto '=https' -fsSL --compressed \
  https://apps.nextcloud.com/api/v1/platform/33.0.12/apps.json -o "$cache/apps.json"
curl -q --proto '=https' -fsSL \
  https://github.com/nextcloud-releases/eurooffice/releases/download/v11.0.7/eurooffice-v11.0.7.tar.gz \
  -o "$cache/eurooffice-v11.0.7.tar.gz"
```

The launcher checks the archive digest, the connector certificate and revocation list against the pinned Nextcloud image, and the App Store signature before unpacking. Nextcloud also checks app integrity. If verification fails or a release disappears, stop. Do not extract by hand, bypass trust or substitute a newer package.

## Try the preview

For the desktop trial, create the environment above with the system Python under the same test user as the desktop app. Keep the environment private. The app checks its location, ownership, permissions and Python interpreter before use. If the check fails, use the preparation steps on a separate test account. Keep using **Save a blank file** without the trial.

Leave ports 18443 and 19443 free on 127.0.0.54. Do not forward them or add a system certificate. Follow the [desktop steps](workspace.md#separate-adult-trial). The check reads local prerequisites. The app checks again before each confirmed start. Each trial uses a fresh blank file, separate from anything saved in the desktop app.

For a terminal trial, activate the same virtual environment on later visits. Start with the check.

```sh
python workspace/try_office.py --check
python workspace/try_office.py --try docx
```

Choose `xlsx` or `pptx` instead of `docx` to try a different file. The temporary browser profiles know the private names and trust the temporary CA. Do not browse other sites, upload personal files or save downloads. Close either trial browser to discard the session, or press Enter in the terminal for a command-line trial.

## After a crash or power failure

Use the same Linux account. Check `podman --remote=false ps -a` and `podman --remote=false network ls`. Look for an abandoned network named `lamp-test-` followed by twelve random hex digits. Verify the time, exact names and images. Leave other runs alone. If unsure, stop here.

Replace the example below with **that one network name**. Close only its trial windows first. These commands discard this run's edits. Skip a command if the matching resources have already gone.

```sh
run=lamp-test-0123456789ab
podman --remote=false stop --ignore "$run-proxy" "$run-files" "$run-office"
podman --remote=false rm --ignore "$run-proxy" "$run-files" "$run-office"
podman --remote=false network rm "$run"
```

Use the file manager to check your temporary directory (usually `/tmp`). Delete only the folder beginning with the same exact run name and matching time. It holds trial certificates and temporary browser trust. Browser tools can also leave temporary profiles. Do not share raw logs, reuse a profile or run a system-wide prune.

## Reproduce the engineering check

```sh
python tests/workspace_runtime.py
python tests/workspace_trial.py
python tests/workspace_coedit.py
python tests/workspace_revisions.py
```

The engineering run used Fedora Linux 45 on AMD64 with 8 logical CPUs, 15.3 GiB of RAM, rootless Podman 6.2.1 and Playwright Chromium 161.0.8219.4 in headless mode. A single reading during the spreadsheet test showed about 385 MB for Files, 671 MB for the editor and 24 MB for the proxy. This excludes the browser and is neither a peak nor a sizing recommendation.

The co-edit test runs on desktop Chromium at a fixed viewport. It verifies file access before sharing, rejection of duplicate uploads, a file-only edit grant, exclusion of an uninvited account and revocation after both editors close. Each writer sees two participants and edits a different cell or slide title. The test downloads the saved revisions from Files over verified HTTPS, reopens them in LibreOffice and checks four PDF pages. A changed canvas layout can move the click targets. Inspect the saved results before updating the test.

When editing slide titles, click outside the title and check both views before closing. In one early run the downloaded second title was incomplete even though the editor showed a save message. The check now waits for the changed thumbnail on both screens and verifies each downloaded title.

**Compatibility limits.** In the test build, Euro-Office kept the Word field named Span with value 12 but dropped its plain-text restriction. The normal strict file check still rejects that change. The browser comparison reports this one exception separately. The sheet showed the total 8, yet its chart bars were missing in the browser. Chart XML and printed labels alone cannot establish visual fidelity. This preview cannot establish suitability for official forms, accessible use, mobile editing, printed output, Microsoft Office or family use.

### Check a lost connection and restore one version

`tests/workspace_revisions.py` uses the same isolated lab. For each of the three formats the browser tried to upload an edit while offline. The server copy stayed intact. The owner saved a separate edit. After reconnecting, a conditional upload from the old copy was refused. The test checked the new edition, removed the share, verified a separate private copy and restored the original using the [Nextcloud versions API](https://docs.nextcloud.com/server/stable/developer_manual/client_apis/WebDAV/versions.html). Both files matched byte for byte. The other two accounts could read neither.

This checks file transfers on the pinned server. A live editor handles keystrokes separately.

### Test an interruption during typing

First check the guided trial with `python3 -B tests/workspace_trial.py`. This simulates a disconnect during startup, a quick reconnect and a connection loss at the same time as a window closes. In a separate disposable lab, we stopped just the test editor while both writers were connected. Both windows closed, the file share was revoked and the guest still had no access. This check concerns the end of a trial. It cannot confirm the contents of a saved file.

Use the prepared, isolated lab above. Run the normal two-writer check first. After it exits, run this separate test. It deliberately keeps the editors open after a disconnect to measure the underlying behaviour outside the guided trial.

```sh
python3 -B tests/workspace_interruption.py
```

One adult finishes an edit. The test disconnects the other browser during typing, allows a new connection, then closes both windows. It checks each person’s edit in the returned file, a copy reopened in LibreOffice and a PDF. It reports the save label separately. It exits unsuccessfully if either mark is incomplete or the socket does not reopen.

**Known failure under [#227](https://github.com/nissifield/flask-and-lamp/issues/227).** The edit from the writer who stayed online survived. The interrupted edit was incomplete in the document, spreadsheet and slides. This test checks the final result. It cannot tell which keystrokes the editor accepted during the interruption. Keep this workflow out of family use.

### Check the planner without the workspace

The co-edit test stops all workspace services before taking the three edited copies into a temporary planner. It checks their fingerprints and sends a single selected record to the offline review organiser. It checks the print preview separately from the editor PDFs. The browser hands over only the selected record. Shared originals, notes, file names and fingerprints stay out of the report.

## What runs

* Nextcloud 33.0.12 with SQLite, Euro-Office connector 11.0.7 and document server 9.3.10 use disposable storage. The lab creates no persistent volumes, opens no classroom files and uses no live accounts.
* The Caddy proxy binds only to loopback. Files and the editor use separate private HTTPS origins and leaf certificates. The proxy uses HTTP inside the isolated network. The editor signs requests and allows callbacks only to the Files origin. Public link sharing and resharing are off.
* Containers start from cached images with pulling disabled on an internal network without DNS or a default route. Temporary browser contexts restrict web requests to the two lab origins. This does not disconnect the computer or isolate other desktop apps.
* Chat, calls, learners, public access, lasting storage, updates and recovery are outside this test. See [the remaining validation work](workspace-validation.md).
