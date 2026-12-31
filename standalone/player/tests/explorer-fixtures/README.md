# QUILL Player Explorer test pack

This directory is for user-requested, manual developer testing of #5396. It is not installed, executed, registered or included in a release automatically.

## Fixtures and full acceptance plan

Extract `QUILL-Player-Explorer-Test.zip` into a disposable local directory using Explorer's Extract All. It contains 51 files: synthetic non-musical test signals, local playlists, mixed and empty folders, nested tracks, 25-track stress selection, checksums and the keyboard-first test plan. No copyrighted recordings or personal data are included. See `TEST PLAN.md` in this directory or within the ZIP.

Fixture archive SHA-256: `d8e898250ba3f93ee5dae5223ad8f066e43d58c17631e3339d7ebe79b11ffa6c`.

## Native selection-only review (separate, unsigned x64 developer build)

`QUILL-Player-Explorer-Native-Review-95fb2ca.zip` is the exact six-file archive verified from [Windows native review run 52958961039](https://github.com/Community-Access/quill/actions/runs/52958961039), source commit `95fb2cad5e39f404838a4624dbab14c54292cda8` on draft PR #5403. This CI passed actual compilation of both native executables and out-of-process COM activation with Shell selection arrays, Unicode and spaces, repeated selection, oversized refusal and cleanup. The unsigned archive is intentionally an explicit developer test fixture, not production installation or trust onboarding. Verify SHA-256 before running it; it includes its own six-file instructions and five-entry checksum manifest. Do not use it with older Player production builds or personal media.

Helper archive SHA-256: `db5ac0e46bcd1b48561bcc8db9c677a2fbee6d0694401aa07f7783d67fb9076a`.
Helper executable SHA-256: `e6cb88c2aa987c98c1eed14ac17b6fb0a1ddbfa9f9e34de41edeeff7fb720d84`.
Test executable SHA-256: `a3026029f9e2243d1add3e58d04b5d9288e765211f6bd4826a5c8886a957edfe`.

1. Extract the native review archive into a separate disposable folder; keep it there. Read its TESTING.txt and check SHA256SUMS.txt.
2. Open PowerShell/Command Prompt in that folder. Run `py -3 manual_player_explorer_review.py enable` to register the unique **test-only** current-user verb. No admin or default-app changes.
3. In Explorer select two or more of the supplied synthetic fixtures using keyboard multi-selection. Press Applications or Shift+F10, choose Show more options if required, then activate **QUILL Player native multi-select review**.
4. Run `py -3 manual_player_explorer_review.py show` to read the count/order/exact path report. Rename the report before another test. Report your JAWS/NVDA results without personal paths.
5. Before moving or deleting the folder, run `py -3 manual_player_explorer_review.py disable` to remove only the verified test registration.

The dry run captures selection paths locally; it does not start Player, play audio, change default apps or upload anything. Full playback/queue integration and native JAWS/NVDA acceptance remain distinct and require a matching separately approved developer Player build. No Player code, installers, dependencies, or production configuration changes are made by this fixture-only PR.
