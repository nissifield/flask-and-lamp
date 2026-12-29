# Family preview RC3 review

**Published prerelease for engineering review with fictional records only.** Use the [RC3 source folder](https://github.com/nissifield/flask-and-lamp/tree/family-preview-rc3) for the steps below. The [development review](handoff.md) covers later changes. There is no signed release, migration recommendation or permission to recruit families. See the [RC3 release notes](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc3) for the exact revision and test results. [Issue #32](https://github.com/nissifield/flask-and-lamp/issues/32) retains the earlier review history.

## Start with a lesson

Extract the full RC3 source ZIP and open [the educator demo](educator-demo.html). The [meeting guide](educator-demo.md) covers the lesson file, printing, Australian planning and a Philippine school portfolio. Use invented details. The smaller Australian kit has its own starting page and does not contain the educator demo.

[Watch the paper bridge videos](demo/paper-bridge.md). The classroom, planner and worksheets are separate. The filmed device controls are simulations. No live router or phone is needed.

## What to compare

| Family task | What this candidate brings together | What still needs attention |
| --- | --- | --- |
| Start a lesson | [First run](first-run.md), offline starter, Ubuntu prerequisites and local HTTPS | Manual Firefox trust and a second household device. Verify on a clean desktop after reboot. |
| Plan and teach | [Private planner](parent-planner.md), four teaching projects, new year history, printable handouts and a My Lamp checklist | Planner setup and data are separate. A child’s checklist does not write progress back. Keep exported files private. |
| Select evidence | [Offline organiser](evidence-review.html), adult-selected transfers, photos and a review preview | Check the learner, date range and omissions. The adult decides what is shared. Curriculum coverage and regulatory acceptance are outside this check. |
| Recover records | [Three guided copies](recovery.md), status option 5 and [upgrade checks](upgrade.md) | Back up offline evidence, originals and settings separately. Rehearse on replacement hardware before switching. |
| Share material | [Approved terms](permissions.md), printable credits, original source and both offline kits | Verify individual fonts, images, book editions, external packages, attribution, source delivery and exact distribution rights under [#116](https://github.com/nissifield/flask-and-lamp/issues/116). |

## Review an exact revision

Use an unused folder and an isolated machine. Copy the full source revision from the RC3 release notes. These steps check the committed files without starting services. The checks below use Python 3.10+, Git, GnuPG, OpenSSL and Poppler tools. On Ubuntu, add `poppler-utils` to the [prerequisite packages](ubuntu-setup.md#install-the-missing-tools).

```sh
git clone --single-branch --branch family-preview-rc3 https://github.com/nissifield/flask-and-lamp.git lamp-rc3
cd lamp-rc3
git rev-parse HEAD
```

Stop if the displayed revision differs from the review record. With the matching revision, run the following checks. Compare the inventory with the review copy for the same revision.

```sh
git status --short
python3 -B classroom/family_restore.py check
python3 -B tests/review_inventory.py
python3 -B tests/rights_register.py
python3 -B tests/start.py
python3 -B tests/preflight.py
```

Expect a clean checkout, 51 PDFs, two kits and the two app manifests. The Australian folder has 20 entries and the bridge kit has 14. In both, open CREDITS.html and check the two local licence links. The app checks use unsigned builds with disposable inputs. Repeated builds must use the same inputs, tools and public test certificates for a meaningful comparison.

## Stop before changing a household

- Keep the planner, web assets, gateway and worker on the same reviewed version. Saving a new year, provider content or evidence links can produce records older versions cannot read. Reverting the code alone may strand those records. Follow the [isolated upgrade and rollback rehearsal](upgrade.md) with a pre-change snapshot.
- Check the [supported equipment](pilot-support.md), [security review](review.md) and [pilot worksheet](pilot-review.md). Record what was tested and what remains untested separately. Run [physical printing, screen-reader and phone checks](https://github.com/nissifield/flask-and-lamp/issues/131) on the same candidate.
- Obtain independent review of privacy, accessibility, rights and teaching material. Verify signed upgrade continuity separately. This prerelease covers source review. Any broader distribution, deployment or pilot needs a separate owner decision. No appliance image or household-specific Android package is part of this candidate.
