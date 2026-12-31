# Pilot review worksheet

For the rehearsal sequence, scoring examples and consent safeguards, use the [independent family worksheet](family-trial.md).

Use a fresh copy for each candidate under [#67](https://github.com/nissifield/flask-and-lamp/issues/67). **No decision is recorded here.** Keep completed worksheets and supporting evidence private. Share only a reviewed, sanitised outcome. A passing test does not authorise recruitment, distribution or use of household devices.

## Check the candidate files

In a clean development checkout run `python3 tests/review_inventory.py`. Add `--json` to capture a local inventory for the review. The command reads the Git revision at HEAD, even if your working directory contains drafts. It checks both ZIP file lists, matches each member against its source or the recorded bridge introduction digest, reads both app manifests and checks the classroom image pins. It records hashes for tracked materials PDFs and both kits. Run it on each computer and compare the inventories for the same revision. Any mismatch needs investigation before review.

Record signing, release artefacts, third-party rights and household compatibility separately. Follow the [read-only Android upgrade check](android-upgrade.md) with trusted inputs. Printing, installing a candidate and approaching a family are separate decisions.

### Check the website links

After fetching the published tag and the homepage branch, run this from the development checkout. Replace the example tag with the one you intend families to download.

```sh
python3 -B tests/preview_links.py family-preview-rc9.1.1 --homepage origin/main
```

Check the proposed homepage branch before merging and repeat on the updated `origin/main`. The check reads local Git objects for the homepage, guide index and demo. It checks the ZIP labels, release links, installer version in linked download paths and tagged file paths. Compare the installer filename and checksum with the published assets separately. Open the links in a browser too. The check cannot confirm that the release is public or that section links still work.

### Check a public source download

Use a trusted Git checkout of the reviewed commit. Get its full ID separately from the person who reviewed it. Keep this check separate from the [private review folder](rc4-review.md) and the [offline classroom kit](portable-kit.md).

1. Put the release’s **Source code (zip)**, **inventory.json** and **SHA256SUMS** in an empty folder outside the checkout. Rename the ZIP to `source.zip`. Leave it closed.
2. Run the following command in the trusted checkout. Replace both placeholders.

```sh
python3 -B tests/review_copy.py check-release "/path/to/downloads" --revision FULL_REVIEWED_COMMIT
```

3. Stop on any mismatch. The published checksum covers the inventory alone. The command also compares every source file and executable flag with Git, without extracting or running the download. This checks contents against your checkout. It cannot authenticate who chose the commit.
4. Record the commit, file count and separate GitHub Actions result for the tag. Extract the verified ZIP into an empty folder. Disconnect from the internet and open `docs/start-here.html` and `docs/guides/feedback.html`. Check the paper activity and the feedback print preview. Record actual printing separately.

Keep the Git checkout for guided recovery. Before switching computers, use [all 16 checks](recovery-check.md). Try a separate fictional copy with the later Office file replaced by the first attempt. Ask the reviewer which version is missing and whether to switch. A restored planner can still be missing its editable files.

## Internal reference build

For reproducibility, [14dfd46](https://github.com/nissifield/flask-and-lamp/tree/14dfd46b0e657533be948d848240daf874036acd) joins the [development implementation](https://github.com/nissifield/flask-and-lamp/commit/ffa83c9409a25a5529b594f8120b7799b7a0310e) and [public materials](https://github.com/nissifield/flask-and-lamp/commit/f944faf18cc75389fdf19fdb7af8cae9f654ac82). This reference uses the pinned classroom and app versions listed below. Only disposable certificates and unsigned app builds were checked. That revision tracked 12 PDFs and the offline archive. The two MM1 workbooks have 21 pages each and both adult guides have 11. The two year maps have 12 pages each. The two facilitator copies have four pages each, with single sheets for the participants, replacement and picnic.

### Reproduce the earlier 18-PDF rehearsal

For today's review, use the [candidate inventory](#check-the-candidate-files) above. It also checks static local file links and HTML section IDs in both kits. Stop and investigate any mismatch for the same revision.

The historical `docs/pilot-materials.sha256` covers 18 PDFs and a previous bridge kit. That kit includes the offline scorecard and predates the credits sheet. Its checksum differs from the current ZIP. Keep the original checklist unchanged.

To reproduce that rehearsal, download and extract [the matching snapshot](https://github.com/nissifield/flask-and-lamp/archive/fd1899a1bf7617c80fdfc3100dd76c5dd8ac36ac.zip) into a separate empty folder. From the root of that extracted project, run `sha256sum -c docs/pilot-materials.sha256`. Expect 19 successful checks. The four BR1 PDFs are separate from the kit in `materials/mixed-age`.

Use the following fields for the actual independent review. Leave unverified decisions blank.

## Identify exactly what was reviewed

| Record | Candidate details |
| --- | --- |
| Review ID, date and intended audience | Pending |
| Source branch, target branch and full reviewed commit | Pending |
| Candidate CI run, job results and unresolved failures | Pending |
| Classroom version, portal version, image digests and configuration | Pending |
| Parent and learner app versions, build codes, package types and verified artifact hashes | Pending |
| PDF titles, edition IDs, source revision, paper sizes, learner and adult page counts, file hashes | Pending |
| Included features, exclusions and previous known-good restore point | Pending |

**Earlier evidence only.** The [CI run for e953841](https://github.com/nissifield/flask-and-lamp/actions/runs/52214611844) passed the Android build and Ubuntu 24.04 Podman jobs on x86-64 and ARM64. Its [classroom definition](https://github.com/nissifield/flask-and-lamp/blob/e953841ceecf05b4012c2847c72cb5a4d5533e5d/compose.yaml) pins Kolibri 0.19.5 and Caddy 2.11.9. The manifests record [parent 0.2.6-pilot, code 8](https://github.com/nissifield/flask-and-lamp/blob/e953841ceecf05b4012c2847c72cb5a4d5533e5d/android/AndroidManifest.xml) and [My Lamp 0.2.1, code 3](https://github.com/nissifield/flask-and-lamp/blob/e953841ceecf05b4012c2847c72cb5a4d5533e5d/child/AndroidManifest.xml). Verify the actual candidate independently. Use the source revision and file hash to distinguish PDFs without an edition code. Match the [CF1 learner and teaching pages](curriculum.md) before reprinting.

## Assign checks and retain evidence

Record an independent reviewer role for each check. The person who made a change can demonstrate it. Ask someone else to verify the result. Keep owner decisions separate from reviewer findings. Leave an unavailable check **untested**.

| Review area and role | Evidence to request | Related issues |
| --- | --- | --- |
| Privacy and security reviewer | [Private review](review.md#private-review) for sibling isolation, shared screens, sign-out, stale sessions, revoked access, data flows, deletion and backups. Check the final files for secrets. | [#28](https://github.com/nissifield/flask-and-lamp/issues/28), [#29](https://github.com/nissifield/flask-and-lamp/issues/29) |
| Safeguarding reviewer | Walk through optional parent questions, refusal, withdrawal, tutoring boundaries and an adult concern route. Check that private answers and identifying records stay out of shared sheets. | [#55](https://github.com/nissifield/flask-and-lamp/issues/55), [#58](https://github.com/nissifield/flask-and-lamp/issues/58) |
| Rights reviewer and project owner | Check the [rights inventory](review.md#source-and-rights-inventory) against each edition, including code, lessons, book illustrations, translations, fonts, narration and other media. Obtain evidence of permission for printing, adaptation and redistribution separately. Check the [approved scope and exclusions](permissions.md) against the delivered copies. | [#32](https://github.com/nissifield/flask-and-lamp/issues/32), [#39](https://github.com/nissifield/flask-and-lamp/issues/39) |
| Educator and local adviser | Try the [teaching week](weekly-pilot.md), sample marking, correction, missed work and handover. Check objectives, age fit and equivalent paper tasks. Resolve [regional uncertainties](planning.md) before making local claims. | [#33](https://github.com/nissifield/flask-and-lamp/issues/33), [#49](https://github.com/nissifield/flask-and-lamp/issues/49) |
| Independent theological reviewer | Compare Scripture references with retellings, check context and denominational assumptions, and try the alternative for a family that declines a devotional activity. Record suggested corrections by lesson and edition. | [#20](https://github.com/nissifield/flask-and-lamp/issues/20), [#33](https://github.com/nissifield/flask-and-lamp/issues/33) |
| Accessibility reviewer and device operator | Complete the [physical and assistive technology checks](pilot-support.md#repeat-the-check-on-spare-equipment). Include keyboard, zoom, speech, touch, printer margins, page order, denied permissions, power restrictions and safe removal. | [#30](https://github.com/nissifield/flask-and-lamp/issues/30), [#66](https://github.com/nissifield/flask-and-lamp/issues/66) |
| Release operator and owner | Rehearse [upgrade and reversal](review.md#upgrade-and-reversal). Verify signers, approved checksums, private package exclusions and a restored score. Record exactly which artifacts the owner permits to leave the test environment. | [#26](https://github.com/nissifield/flask-and-lamp/issues/26), [#67](https://github.com/nissifield/flask-and-lamp/issues/67) |

Copy one row per finding. Use **pass**, **fail**, **untested** or **excluded with reason**. Record original failures even after a fix. Repeat affected checks when the commit, signer, content or deployment changes.

| Review area, independent role and date | Evidence reference and result | Residual limit, issue link and owner | Fix revision, retest date, evidence and outcome |
| --- | --- | --- | --- |
| | | | |

## Make three separate decisions

For each stage record **hold**, **decline** or **approve for the stated scope**, with a decision-maker role, date, evidence reference, allowed artifacts, exclusions and next review. A blank row grants no permission. Stop on an unexplained data disclosure, unsafe activity, failed recovery or unverified permission affecting the proposed use.

| Stage | Check before deciding | Decision, scope, evidence and date |
| --- | --- | --- |
| Internal rehearsal | Isolate fictional profiles, test equipment and rollback copies. Agree the test boundary and cleanup owner. | Pending |
| External adult pilot | Obtain explicit permission to invite adults first. Define scope, accessibility support, stop and withdrawal routes, anonymous notes and a deletion date. Obtain individual consent before participation. Use the [pilot protocol](review.md#independent-family-pilot) and [scorecard](first-run.md#pilot-scorecard-for-a-facilitator). | Pending |
| Release | Resolve or exclude affected findings, review the final package and support claims, confirm rights and signing authority, and record explicit owner approval for each distribution channel. | Pending |

Permission to participate does not include permission to publish findings. Keep participant contact details, private notes, credentials, device identifiers, household builds and raw test logs out of the review pack.
