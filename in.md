# QUILL release work log

Updated 2026-12-12 UTC. Starting point on main was `8faee30`. This log supplements
[the master plan](https://github.com/Community-Access/quill/issues/2273) and
[the release program](https://github.com/Community-Access/quill/issues/2262).
GitHub issues remain the record of decisions and verified exits.

## Work order and evidence

1. **Cast** under [the joint review](https://github.com/Community-Access/quill/issues/4164).
   Check shared library preservation, feed dates, scheduling, download destinations,
   private feed credentials, watched folders and exports. Test follow, refresh,
   download, play, resume and lineup transfer. Record results in
   [Cast 2.0](https://github.com/Community-Access/quill/issues/2250).
   Earshot sync remains Michael's follow-up outside the Beta gate.
2. **Radio** shares that library. Initial inspection found a non-strict load before
   writing the check interval in radio_preferences_load.py. Test unreadable data,
   interrupted writes and concurrent edits first. Then test Find Streams, tuning,
   device changes, recording stop and restart. Record upgrade evidence in
   [Radio 4.0](https://github.com/Community-Access/quill/issues/2249).
3. **Capture** under [Audio Sources](https://github.com/Community-Access/quill/issues/4163).
   Main already has multi-app selection, levels, mute and separate tracks through
   8faee30. Recheck before editing. Outstanding areas include system audio with
   disclosure, early inclusion, verified presets, pan by source or track, tests,
   live rehearsal, original samples and comparison with undo.
4. **Weather** needs a reproduction of blank braille and a check of speech parity.
5. **Scan** needs blank-page tests against faint and sparse originals. Never
   discard a page on uncertain evidence.

## Open gates

- Preserve the Weather, Converter, Radio, Cast release sequence. Radio receives
  Cast lineups. A joint announcement and narrower scope require owner decisions.
  The live review families #3806 through #3814 have 96 unchecked rows across
  nine issues. Reconcile by cause against #3843 through #3869. Closed consolidated
  children do not prove a fix. Coordinate with open PRs #4145, #4147 and #4148
  on secrets and shortcuts. Keep unrelated product and deferred work open.
- Resolve iHeart authorization (#3955) and explicit secret read-back (#3813).
  Check redirects, credential scope, redacted errors and safe recovery. Complete
  audits, app issues, green checks and documentation (#2222 and #2223).
- Windows verification outstanding (#3964, #2257 and #2258). Record exact merged
  commit, hashes, signatures, runtime inventory, feed dry run, launch time,
  installed and portable clean launch, persistence and clean exit including tray.
  Upgrade real Radio 3.0.4, compare stations, favorites and settings, recover
  after failure, and check coexistence and uninstall. Check shared channel data
  and separate runtime slots. A shared runtime defect holds both promotions.
- Record keyboard, speech, focus and braille on NVDA, JAWS and Narrator (#2261)
  for both apps, including transfer and restart. Real audio devices, scanner
  hardware, braille displays and approved live integrations remain untested.
  Each app needs a separate week of Beta observation, staggered entry and its
  own exit evidence. No builds or channel changes are authorized by this log.
