# RC4 engineering review and private review folder

**RC4 source published for engineering review only.** [Family Preview RC4](https://github.com/nissifield/flask-and-lamp/releases/tag/family-preview-rc4) identifies commit `7317d721c46eb48ece62b2cc8c5dc0743d2f435a`. Use [the public download instructions](release-candidate.md#review-an-exact-revision) for that release. [The decision in #213](https://github.com/nissifield/flask-and-lamp/issues/213) covers the source, inventory and its checksum. Use fictional records. Independent approvals and family trials remain separate.

The steps below describe the **private review folder** prepared for reviewers. The public source archives do not include `REVIEW.txt` or the reviewer's four-file package.

## Try the reviewed copy

1. Ask the reviewer for the full commit ID and the verified folder for that build. Compare the ID with `REVIEW.txt`. Stop if they differ.
2. Extract `source.zip` into an empty folder. Open `flask-and-lamp/docs/start-here.html` in a browser. Try a paper activity without internet.
3. Use the [family trial](family-trial.md) with two fictional learners. Change a plan, record what happened and preview just one learner’s work. Check the printout for missing items, private notes and other learners’ names.
4. End the session. Check Downloads and paper copies separately. For a withdrawal, use the original worksheet number and discard any earlier summaries.

For the full trial, the [classroom](first-run.md) and [planner](parent-planner.md) start separately. This source ZIP includes no classroom images or signed phone apps. Use the matching Git checkout for [recovery](recovery.md) and [upgrades](upgrade.md). Keep the original installation and separate evidence files intact.

## Prepare and verify a review folder

Use Python 3.10+ and Git in a trusted Linux checkout. The original [RC4 pull request](https://github.com/nissifield/flask-and-lamp/pull/206) records the review history. Match the exact commit to the release or review record. Check the authors, tracked files and change list first. The helper packages **every committed file**. It cannot tell if someone committed personal information.

Set `REVISION` to the reviewed commit. Confirm that `git rev-parse HEAD` matches and `git status --short` is empty. Run these commands from the project root.

```sh
REVISION=REPLACE_WITH_FULL_COMMIT_ID
FOLDER="$HOME/lamp-review-$REVISION"
python3 -B tests/review_copy.py make "$FOLDER" --revision "$REVISION"
```

Choose a new folder for each build. On a second computer, use the same trusted checkout and independently obtained revision. Set `FOLDER` to the received directory. Before extracting anything, run

```sh
python3 -B tests/review_copy.py check "$FOLDER" --revision "$REVISION"
```

The check rebuilds the expected source ZIP, `inventory.json`, instructions and `SHA256SUMS` from Git and compares all four files. It skips uncommitted edits, ignored builds and local settings. A checksum sent beside a file cannot establish where it came from. On a mismatch, leave the files unopened and ask for a fresh verified copy. Do not replace the checksums by hand.

## Decide what is ready

Use the [pilot review record](pilot-review.md) for **this commit**. Run [the automated checks](handoff.md) and keep untested items visible. Repeat the [Ubuntu rehearsal](handoff.md#ubuntu-restart-and-recovery-rehearsal) for the selected revision. A virtual test on one computer leaves the physical checks below open.

| Check | What still needs independent evidence |
| --- | --- |
| [Privacy and safeguarding](review.md) | Have an independent reviewer check who can see or change each learner’s records. Revoke access, restore a backup and try the shared device again. Keep sensitive findings private. |
| [Recovery](recovery-check.md) | A different adult restores fictional records without the original host. Check the original certificate, the learner’s result and separate files. Test missing drives before stopping services. |
| [Demonstration materials](pilot-review.md) | Ask a qualified educator to check accuracy, sequence, workload and adaptations. Arrange a separate theological review of Bible material. |
| [Setup and devices](pilot-support.md) | Restart a physical Ubuntu Desktop host. Try home Wi-Fi, phone downloads and signed upgrades. |
| [Family trial](family-trial.md) | Observe an independent parent. Listen to the screen reader and check real A4 and Letter output. |
| [Regional paperwork](paperwork-sources.md) | Confirm current authorities, editions and school instructions. Review the Word layout in Microsoft Word. Try the PDF editor only with its own A4 and Letter examples. |
| [Redistribution](rights-register.md) | Check the actual package, licences, corresponding source and permissions. Record the release decision separately. |

Use the core classroom without optional collaboration. Keep hosted services, new teaching content and other [held work](issue-review.md#work-on-hold) outside this review. A successful test run does not approve release.

## Earlier pull requests

On 30 December 2026 [the comparison](https://github.com/nissifield/flask-and-lamp/compare/e5f33ef...56b444c) included the tip of main at `e5f33ef`. The starting integration commit `56b444c` contained 29 of the 32 earlier open PR heads. The three exceptions need different treatment.

| Earlier PR | Review decision |
| --- | --- |
| [#73](https://github.com/nissifield/flask-and-lamp/pull/73) at `a3556bd6a` | Keep the [current walkthrough](../README.md#homeschooling-records-and-reviews), classroom pictures, PDF links and manual pack steps. The older branch points to an earlier setup and uses a different screenshot selection. |
| [#143](https://github.com/nissifield/flask-and-lamp/pull/143) at `be87f5b7b` | Keep the [roadmap link](../README.md#whats-next) and the deferred status of [#135](https://github.com/nissifield/flask-and-lamp/issues/135). Leave the extended architectural proposal in the roadmap. |
| [#182](https://github.com/nissifield/flask-and-lamp/pull/182) at `30dfdf8fb` | `b14ab48e1` is included. The second change and `851bd20` have the same stable Git patch ID. Reapplying the branch would repeat the fixture change. |

For the other heads below, `git merge-base --is-ancestor HEAD_FROM_TABLE 56b444c` returned success. This proves ancestry only. Before merging, refresh the PR heads, check for edits and review the combined files and test results. Keep older PRs open until their disposition is confirmed.

- [#133](https://github.com/nissifield/flask-and-lamp/pull/133) at `6a449c6b4` · [#144](https://github.com/nissifield/flask-and-lamp/pull/144) at `a2650926d` · [#145](https://github.com/nissifield/flask-and-lamp/pull/145) at `bbb45f374` · [#146](https://github.com/nissifield/flask-and-lamp/pull/146) at `52ad30287` · [#148](https://github.com/nissifield/flask-and-lamp/pull/148) at `9798fd3fd`
- [#154](https://github.com/nissifield/flask-and-lamp/pull/154) at `fd5c64fa4` · [#174](https://github.com/nissifield/flask-and-lamp/pull/174) at `5d4534336` · [#175](https://github.com/nissifield/flask-and-lamp/pull/175) at `755380077` · [#176](https://github.com/nissifield/flask-and-lamp/pull/176) at `fb0c3487d` · [#177](https://github.com/nissifield/flask-and-lamp/pull/177) at `4aa584dc8`
- [#178](https://github.com/nissifield/flask-and-lamp/pull/178) at `59b29b281` · [#179](https://github.com/nissifield/flask-and-lamp/pull/179) at `d80db94b7` · [#183](https://github.com/nissifield/flask-and-lamp/pull/183) at `402715351` · [#184](https://github.com/nissifield/flask-and-lamp/pull/184) at `e111dddab` · [#185](https://github.com/nissifield/flask-and-lamp/pull/185) at `70e152567`
- [#186](https://github.com/nissifield/flask-and-lamp/pull/186) at `07283bbf7` · [#187](https://github.com/nissifield/flask-and-lamp/pull/187) at `232b2618f` · [#188](https://github.com/nissifield/flask-and-lamp/pull/188) at `0e5a9886f` · [#189](https://github.com/nissifield/flask-and-lamp/pull/189) at `e807f8e0d` · [#190](https://github.com/nissifield/flask-and-lamp/pull/190) at `c1e0f4b24`
- [#191](https://github.com/nissifield/flask-and-lamp/pull/191) at `8ca89d135` · [#192](https://github.com/nissifield/flask-and-lamp/pull/192) at `2a8305603` · [#193](https://github.com/nissifield/flask-and-lamp/pull/193) at `7177ae95f` · [#194](https://github.com/nissifield/flask-and-lamp/pull/194) at `ef4def231` · [#195](https://github.com/nissifield/flask-and-lamp/pull/195) at `a703989ea`
- [#197](https://github.com/nissifield/flask-and-lamp/pull/197) at `5150fb604` · [#203](https://github.com/nissifield/flask-and-lamp/pull/203) at `37f04ffc7` · [#204](https://github.com/nissifield/flask-and-lamp/pull/204) at `19403cf64` · [#205](https://github.com/nissifield/flask-and-lamp/pull/205) at `309128a9a`
