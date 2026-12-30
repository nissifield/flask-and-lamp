# Release rights register

For [#116](https://github.com/nissifield/flask-and-lamp/issues/116) and [#29](https://github.com/nissifield/flask-and-lamp/issues/29). This is a review aid for a specific checkout. The owner approved AGPL-3.0-only for original software and CC-BY-SA-4.0 for original teaching and documentation on 29 December 2026. **Distribution review remains pending** for each specific package, including embedded and third-party materials.

See the [owner decision record](permissions.md#owner-decision-record) and [package evidence](package-evidence.md). Each offline kit now includes the printable [source sheet](../CREDITS.html).

## Finding the source and credits

A family can match a printed page to a project, week, activity and edition in [Materials](../materials/README.md). Check [corrections](review.md#teaching-resource-review-and-corrections) and any credits on the item. For downloaded books use the credits inside that edition and compare the [creator list](family-appliance.md#book-dash-credits). A household's purchased or borrowed resources remain separate.

Use the [repository](https://github.com/nissifield/flask-and-lamp) at the **exact revision** listed in the review output. Use `git show REVISION:portal/term.html` for the Willow Bend source, substituting the commit hash. When permission is established, give the title, creators and roles, edition, original source, licence name and link, changes and required notices beside the copy. Keep that information accessible offline. Ask the rights holder before assuming an unlabelled item can be copied, changed, sold or republished.

## Review inputs

Run `python3 tests/rights_register.py --json` from a clean candidate checkout with Git and Poppler tools installed. This joins the reviewed commit, exact classroom digests, Android versions, archive members, PDF hashes, embedded font names, tracked images and media, book references and four teaching samples. The [existing package checks](review.md#check-the-unsigned-parent-package) also need to run against the actual unsigned build. Keep the output privately alongside the reviewed artefacts. Rerun for each candidate or changed dependency.

The report reads this register and the materials from the same commit. To check `register_sha256`, replace `REVISION` with the report’s `revision` and run `git show REVISION:docs/rights-register.md | sha256sum` on Linux. In a disposable checkout, change a credit locally without committing and repeat the check. The reported digest and `review` rows should stay identical until the reviewed revision changes.

Compare `licence_sha256` with the two licence texts and the full Android notice. The check stops if a file differs from the recorded copy, even when the same change appears in a kit. For the parent app, `decoder` records the expected download URL, JAR checksum and notice checksum. Check the cached JAR and the unsigned APK separately. Review any change to these files before updating the recorded values.

The [ZXing 3.5.3 licence file](https://github.com/zxing/zxing/blob/zxing-3.5.3/LICENSE) includes a separate section for jai-imageio. The [Core module](https://github.com/zxing/zxing/blob/zxing-3.5.3/core/pom.xml) lists one direct dependency, JUnit for tests. Compare the libraries actually shipped in the APK with the notices before distribution.

The register below supplies the review questions for those files. The source and licence links are leads for comparison with the exact edition. A current upstream page cannot identify an old embedded font, installed book, transitive dependency or actual bundled licence. A reviewer must inspect those separately. No source, book, feed or container is fetched by this check.

| Key | Route and modifications to check | Creator or attribution evidence | Terms to compare | Open decision or missing evidence |
| --- | --- | --- | --- | --- |
| software | Checkout, private planner, classroom helpers, original Android code and app packages | [Repository history](https://github.com/nissifield/flask-and-lamp/commits/development/family-roadmap/) and each contributor’s grants | [AGPL-3.0-only](../LICENSE) for original software | Verify contributor rights, corresponding source for the exact build, network offers where applicable and installation information for covered devices. |
| lessons | [Original projects](../materials/README.md), HTML, translated text, worksheets, answer keys, print files and both offline kits | Check each author, contributor and quotation source with the [project guides](curriculum.md) | [CC-BY-SA-4.0](../LICENSES/CC-BY-SA-4.0.txt) for original teaching material and documentation | Separate scripture references from quoted editions, third-party extracts and original wording. Check adaptations and intended printing or sharing. |
| channel | Generated HTML and question archives for [the starter channel](../classroom/channel.py) | Flask and Lamp author field and [generation inputs](../classroom/resources.py) | Channel owner metadata blank | Confirm exact item rights before applying metadata. Distinguish original CC BY-SA text, software and third-party resources. |
| art | [Lamp artwork](../portal/lamp.svg), Android vector, screenshots, preview images and banners in the checkout or APK | Identify artist, permission record and embedded third-party UI for each path in the media inventory | Permissions unverified | Review marks, displayed data and embedded assets individually. Exclude uncleared illustrations and screenshots. |
| film | [Published demo files](demo/), stills and captions | Record each editor, performer, voice, audio and image source | Permissions unverified | Check exact edits, credits and publication scope including any soundtrack. Keep working media separate. |
| liberation | PDF subsets of Liberation Serif and Sans | [Liberation project licence and copyright list](https://github.com/liberationfonts/liberation-fonts/blob/main/LICENSE) | Upstream SIL OFL 1.1 lead | Identify the actual font package version, notices, changes and embedding conditions for each build. |
| noto | PDF subsets of Noto Sans and Noto Sans Mono | [Noto project authors](https://github.com/notofonts/latin-greek-cyrillic/blob/main/OFL.txt) | Upstream SIL OFL 1.1 lead | Match regular, bold, italic, semibold and monospaced builds to their own sources and notices. |
| decoder | ZXing Core 3.5.3 fetched and compiled into the parent APK by [build.sh](../android/build.sh) | ZXing authors and [bundled notice](../android/NOTICE) | [Upstream licence](https://github.com/zxing/zxing/blob/zxing-3.5.3/LICENSE) | Compare JAR, modifications, final notices and actual package with the recorded source. |
| classroom | Kolibri and Caddy images pulled by [digest](../compose.yaml) | Learning Equality and Caddy project leads | [Kolibri](https://github.com/learningequality/kolibri/blob/v0.19.5/LICENSE) and [Caddy](https://github.com/caddyserver/caddy/blob/v2.11.9/LICENSE) | Inventory selected architecture, image layers, base OS packages, corresponding source, changes and notices before preloading. |
| feeds | Optional runtime [HaGeZi feeds](../parent/hagezi.py) rendered into resolver rules | HaGeZi project and upstream contributors | [Upstream licence](https://github.com/hagezi/dns-blocklists/blob/main/LICENSE) | Record download date, revision, transformations and applicable terms. Keep fetched feeds out of packaged builds pending review. |
| zenande | Fetched by Kolibri, referenced by [assessment](../portal/assessment.js) | [Zenande’s helping hands](https://bookdash.org/books/zenandes-helping-hands/) and [creators](family-appliance.md#book-dash-credits) | [Book Dash CC BY 4.0 lead](https://bookdash.org/who-we-are/open-content-partners/) | Check installed edition, illustrations, attribution and changes before attaching any pages. |
| zanele | Fetched by Kolibri, referenced by assessment | [Zanele sees numbers](https://bookdash.org/books/zanele-sees-numbers/) and [creators](family-appliance.md#book-dash-credits) | [Book Dash CC BY 4.0 lead](https://bookdash.org/who-we-are/open-content-partners/) | Compare installed language, edition, illustrations, credit line and licence version. |
| seed | Fetched by Kolibri, referenced by assessment | [A Tiny Seed](https://bookdash.org/books/a-tiny-seed/) and [creators](family-appliance.md#book-dash-credits) | [Book Dash CC BY 4.0 lead](https://bookdash.org/who-we-are/open-content-partners/) | Confirm installed text and art, creator credits and any adaptation or translation. |
| hardware | Future appliance or recovery image only | [Proposed parts](family-appliance.md#before-distributing-a-kit) and supplier documentation needed | No final image or supplier list | Record exact board, firmware, bootloader, router packages, modifications, OS, applications and content. Check all notices, build sources and offline access independently. |

## Check a portable classroom ZIP

Work in a trusted checkout of the exact build revision with Git, Python and Poppler installed. Use a private working folder. Replace `RECORDED_SHA256` with the full checksum saved separately by the builder. Run this before extracting the ZIP. Keep the report only if the command succeeds.

```sh
umask 077
python3 -B tests/portable_rights.py ../classroom-kit.zip RECORDED_SHA256 --json > ../portable-review.json
```

- `members` lists every ZIP file relative to `Flask-and-Lamp/`, with its hash and a group for review. The check compares the source files with Git, allowing the builder’s local image IDs and offline pull settings in Compose. It checks both licence texts and the full Android notice against recorded hashes and requires the credits, permissions and register. Investigate any change before updating these checks.
- `source_review` includes the two matching worksheet archives and their contents, plus the register’s credit and font checks. References to downloads such as books and the decoder describe build or setup inputs. Look in `members` to see what this ZIP carries.
- `containers` records the declared registry pins and checks the actual OCI manifests, Linux processor, image config IDs and layer hashes. Compare each config ID with an independently verified image for that platform and pin. Inspect the software, notices and source for each layer separately. The checker leaves layers packed.

The check runs offline and executes no kit code. CI uses its own build receipt to catch packaging mistakes. Verify the builder and checksum independently for a received copy. File groups help assign reviewers. **Distribution review remains pending** until the actual contents, permissions and source have been checked.

## Decisions to record

- **Owner** — Keep the [approved scope](permissions.md#owner-decision-record) with each reviewed revision. Check contributor permissions, exclusions, exceptions and conflicts individually. Record package decisions separately.
- **Release reviewer** — For each actual route and asset, record the revision and digest, creator, rights holder, permission evidence, modifications, allowed use, source location, credit or notice in the delivered copy, reviewer and decision date. List exclusions, replacements, unresolved questions and the next review trigger. Keep private permission correspondence outside Git. Leave missing or contradictory evidence pending for qualified review.
- **Second reviewer** — Reproduce the inventory. Trace a book to its installed credits, a PDF to its font sources, an image to the original, the decoder to the packaged notice and a lesson to both print editions. Repeat from the actual package without internet. Check corresponding source and directions as applicable. A printed page or extracted kit alone may lack the repository credits. Keep that route pending until the required information accompanies it.

The automatic check verifies selected relationships and reports unknown permissions. It cannot make a rights decision. Update this register with reviewed decisions and evidence before changing any route's status.
