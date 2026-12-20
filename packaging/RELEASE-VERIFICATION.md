# Release verification for every QUILL installer

The release owner completes this checklist for each product, edition and channel on every release. Record evidence in the release ticket. Stop on any missing approval, failed check or unexplained mismatch. Publication requires separate approval.

## Identify the offer

- [ ] Record the source commit, product key, edition, channel, version, tag, expected Windows publisher and exact asset URL before packaging. Match the product registry behind `quill.tools.release_feed.APPS` and the installed client's update route. Keep held products on hold.
- [ ] For v2, select that product's `updates/v2/<app>.json` and `.json.sig`. For example, the full editor uses `quill`, Lite uses `quilllite` and Radio uses `radio`. Check the requested channel's current non-revoked build. A repository-wide latest release or a different app's feed cannot establish the offer.
- [ ] For a catalogue-based installer, identify its own approved signed release catalogue and exact product entry. Verify any referenced product feed separately. If a route has no approved signing and verification process, stop and ask the release owner to establish it.

## Before publication

- [ ] Use the distribution process to code-sign the final Windows installer. Run `signtool verify /pa /v` on that file. Require a valid chain and compare the signer with the approved publisher. Check product, edition, version and filename against the build record.
- [ ] Run `Get-FileHash -Algorithm SHA256 -LiteralPath $Installer` and record the final byte count and digest. Verify the exact downloadable artifact in approved staging against those values. Repeat after any byte change. Manifest signing cannot establish the Windows publisher.
- [ ] Use the approved release signing process for the product metadata. Keep signing credentials in the protected release environment. Verify staged bytes using the trusted keys shipped with the supported client. Never import a replacement key from the candidate.
- [ ] For v2 run `python scripts/feed_tool.py verify` in the staged checkout, then `python scripts/feed_tool.py show --app radio` with the intended app key substituted. Require the signed index and app list, advancing sequence, valid expiry, correct channel, version, installer kind, URL, size and SHA-256.
- [ ] For the QuillVille catalogue run `quill.core.quillville.signature.verify_catalogue_text` on the staged bytes using its default key and inspect the validated product record. For other catalogues use that client's approved verifier. Require a valid signature and matching installer metadata.
- [ ] For the full editor 1.0 legacy transition only, run `python -m scripts.validate_legacy_pages --help`. Supply the staged site root, local installer, approved version, channel, URL, installer digest and exact legacy manifest digest. Require both signatures and matching assets. The helper performs no publication or publisher check.

## After separately authorized publication

- [ ] Retrieve the exact served manifest, signature and installer through the URLs used by the client. Record redirects and final URLs. Compare bytes with staging. Repeat Authenticode, publisher, version, size, digest and catalogue checks on the served files.
- [ ] For v2 call `quill.core.updater.feed_fetch.fetch_feed(app_key)` from the supported client environment without a feed override. Require status `ok` and inspect `result.feed.current(channel)`. Reject cached, missing, stale or unverifiable results. Confirm the exact release is offered.
- [ ] For legacy editor clients check `https://community-access.github.io/quill/updates/.quill-update-feed-v1.json` through its real redirect. Use `quill.core.updates.parse_update_manifest` on the served UTF-8 text and require `verify_manifest_ed25519(manifest) is True`. Repeat the 1.0 helper against the downloaded site files.
- [ ] On a disposable Windows installation of a supported previous version, use Check for Updates. Confirm product, edition, channel, version and publisher, then complete the approved upgrade and verify startup and retained settings. Record client versions, results, date and reviewer.
- [ ] In an isolated strict-mode rehearsal confirm missing, invalid and expired test metadata cannot offer an update. Keep strict enforcement off by default until the signed route and backward-compatible upgrade have passed for that product. Require separate approval for a later default change.
- [ ] On failure halt promotion and report the broken route. Use the approved correction or revocation process with a fresh signed sequence. Never republish retired builds or substitute unsigned metadata.
