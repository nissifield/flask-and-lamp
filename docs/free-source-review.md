# Prepare a free repository for offline use

For publishers and independent reviewers. Families can use the [resource guide](free-resources.md). No publishers are approved by default.

**Use a separate, entirely free repository.** A single paid, trial, members-only, sign-in or unclassified offer blocks the whole repository. A customer’s purchase or permission to print cannot authorise bundling. A provider with paid materials can maintain a separate free repository with its own identity and review.

The preview reads local folders only. A reviewer must confirm which files and offers belong to the complete source revision. Software can check a signature and compare files. It cannot discover a sale or an omitted dependency elsewhere. If the reviewer cannot establish completeness or permission, stop.

## Publisher

1. Prepare a new flat folder containing only [validated JSON packs or collections](provider-format.md). Use one publisher, one licence and one credit line per repository. Name each file after its ID, such as `pack-id.json`. Use 1–48 files of at most 128 KiB each. Keep prerequisite units together in a collection. Exclude links, Git history, hidden files, answer guides, private records and external dependencies.
2. Confirm permission to redistribute every part. This first version accepts `CC-BY-SA-4.0`, `CC-BY-4.0` and `CC0-1.0`. Include the required credits, provenance and changes in the notice. If these fields cannot preserve all required terms, keep the material separate. Use this exact pattern in the existing `rights` field of each pack and collection unit, replacing the licence and notice as appropriate.

   ```text
   Free access and redistribution permitted. CC-BY-SA-4.0. Creator credit and changes
   ```

3. Run these commands from a trusted project checkout with GnuPG installed. Replace the example names and supply your existing publisher signing key fingerprint. Use a distinct numbered repository revision whenever any terms or file changes. Collections use this revision for display. Their units retain their own editions.

   ```sh
   python3 -B classroom/free_sources.py catalogue /path/to/source example-free 1.0.0 \
     CC-BY-SA-4.0 'Creator credit and changes' --confirm-free-only
   gpg --local-user "$PUBLISHER_FINGERPRINT" --detach-sign \
     --output /path/to/source/catalogue.sig /path/to/source/catalogue.json
   gpg --export "$PUBLISHER_FINGERPRINT" > /path/outside/source/publisher.gpg
   ```

The command reports the SHA-256 digest of the complete catalogue. Publish this exact signed folder. Provide the public key and fingerprint separately to the reviewer. Keep the private key with the publisher.

## Independent review

1. Confirm the publisher’s full primary fingerprint through an established separate channel. Use GnuPG and a single current, unexpired and unrevoked public key. Verify the repository identity and revision against the actual publisher’s source, including offers outside the download. Read each unit and check its credits, rights and any third-party material. Ensure no private content, restrictions, gated dependencies or unlisted offers are hidden. Keep the review evidence privately.
2. Record the digest of the reviewed `catalogue.json` independently with `sha256sum`. Choose a UTC expiry date within 90 days and before any permission or key expires. Fill in the variables from your review. Create a new private review directory outside the source.

   ```sh
   mkdir -m 700 /path/to/new-review
   python3 -B classroom/free_sources.py approve /path/to/source /path/to/new-review \
     /path/outside/source/publisher.gpg "$PUBLISHER_FINGERPRINT" "$CATALOGUE_SHA256" \
     "$EXPIRY_YYYY_MM_DD" --reviewed-free-only
   ```

3. Transfer the resulting repository subfolder independently to each adult account preparing or importing bundles. For the example above the account should have `~/.config/flask-and-lamp/free-sources/example-free/approval.json` and `publisher.gpg` beside it. Keep this directory private and controlled by the trusted adult. Never install approvals supplied by the incoming source or resource stick. Local approval is an administrative decision. Anyone who can replace the account’s approvals can change what it trusts.
4. Check the computer’s date. Approvals stop working at the start of the expiry date in UTC. Replace a reviewed subfolder only after repeating the checks. Remove it immediately if approval is withdrawn. A disconnected computer cannot discover revocations until an adult updates it. Removing approval stops future imports. Existing planner records remain intact.

## Verify the handoff

Use the desktop or these commands. Replace the sample paths and pack ID. The destination must be new and separate from the source, approvals and signed installer files.

```sh
python3 -B classroom/free_sources.py inspect /path/to/source
python3 -B classroom/free_sources.py build /path/to/source /path/to/Resources pack-id
python3 -B classroom/free_sources.py verify /path/to/Resources
```

The signed `free-repository-1` catalogue lists every approved edition, its size, digest, access, licence, permissions, notice and empty external dependency list. The local `free-approval-1` record pins its exact bytes, signature, publisher key, fingerprint, identifier, revision and dates. Only selected files travel with the full catalogue, its signature and a readable `receipt.json`. The receipt records the selection and exclusions. It does not authenticate who selected them. Confirm the list on the receiving computer before importing. Eject the drive safely.

These checks cover the optional bundle path. Manually imported planner files and Kolibri channels have separate workflows.
