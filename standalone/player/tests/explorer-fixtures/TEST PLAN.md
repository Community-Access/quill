# QUILL Player 1.1 — Explorer integration acceptance plan

**Goal:** Prove that Windows Explorer hands the complete selection to Player in one request, that playback is predictable, and that both JAWS and NVDA make the commands usable. This is for the developer test build of #5396 / #5403, not a released installer. Wait for the verified test executable and registration instructions before running the tests.

**Preparation**
1. Extract the companion test folder into a disposable local folder. Use only these test fixtures, not your music library.
2. Record Windows version, Player build/commit, helper build/checksum and JAWS/NVDA version. Close other Player instances and back up any existing Player settings if using your regular installation; a disposable installed test profile is preferred.
3. Follow the build-specific instructions to register the test handler for your Windows user only. Confirm Player's existing default app choices are unchanged. In Windows 11, test Shift+F10 / Show more options as applicable. Do not run unsigned/unverified executables from another source.

**Core cases (repeat keyboard interactions with JAWS and NVDA)**
1. Single file: select 01 Alpha.wav, open the context menu, choose Play with QUILL Player. Expected: Alpha starts and focus/now-playing are correct.
2. Queue without interrupting: play 00 Long listening test.wav, wait a few seconds, switch to Explorer, select 02 Bravo.wav and choose Add to Queue. Expected: position advances normally, Bravo is appended once, no restart.
3. Play Next: while Long plays, choose Play Next on 03 Café.wav. Expected: Café goes immediately after the current track, not appended at the tail; current audio continues.
4. Non-contiguous selection: choose 01 Alpha.wav, 03 Café.wav and 05 Echo.wav using Ctrl+Arrow / Ctrl+Space in Explorer. Choose Add to Queue once. Expected: all three arrive together, exactly once, in the on-screen selection order Windows supplies; no separate launch or duplicate. Repeat Play and Play Next using a fresh queue; test a single existing Player instance and a cold launch.
5. Folder: select Tracks folder using context menu. Play/queue should include only supported files, skip notes.txt, keep natural order, and not include nested files unless recursive mode is requested. Try Empty folder and expect a clear message, no queue change. Mixed selection of two files and one folder must add the entire reviewed batch or report a failure, never silently lose items.
6. Mixed folder: choose Mixed Playlist Folder. It contains loose tracks and two playlists in different orders. Expected: accessible choice of a named playlist versus loose audio; no automatic duplication. Playlist-only folder offers playlist choices. Verify M3U/M3U8/PLS/XSPF files preserve their declared order; repeat with a missing-reference playlist and expect a clear report, never an unrelated track. Test spaces, Unicode and punctuation in filenames.
7. Stopped Player: cold launch using Add to Queue. Expected: queue populated without audio starting; close/reopen in paused/stopped state, confirm the queue survives. With explicit Play, playback starts. Cancel any folder or playlist chooser and verify no changes.
8. Settings: disable Play Next and check that it disappears from the menu; keep Play and Add to Queue working. Enable optional recursive and Add to Playlist actions where available, exercise them, then restore defaults. Adding to an existing playlist as a copy must preserve the original and refuse overwriting an existing destination.
9. Stress: select all five short tracks; repeat with a larger selection, rapid consecutive actions, the app already running, and Classic Keyboard Mode. Check no duplicate operations, no unexpected audio interruption, and normal focus after Player returns. Cancel a scan and verify no partial or late action.
10. Cleanup: use supplied uninstall/unregister instructions. Confirm test verbs disappear, no orphaned helper remains, default app choice and other QUILL apps stay intact.

**Accessibility pass conditions:** menus and submenus are named, keyboard reachable, correctly announced; Preferences and choices have meaningful labels; success/failure reporting identifies count and action; focus returns predictably; no freezing or repeated speech. Record any difference between JAWS and NVDA.

**Report:** case number, pass/fail, exact spoken feedback or error, expected versus actual, app/helper build, and whether Player was running. Please don’t include private paths or recordings. A failed case is useful; don't keep repeating a potentially destructive or stuck action.
