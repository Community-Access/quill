# Issue plan reader check

Record each run in [verification issue #2296](https://github.com/Community-Access/quill/issues/2296).
Keep it open. A passing automated test does not establish what a reader said.

Use an installed reader and a braille display. Record the Windows version,
build SHA, product, reader version and settings, display model and driver.
Run the keyboard journey in QUILL and QUILL Lite. For each step write down
the keys, exact speech, braille cells, focus before and after, and any
missing or repeated words. Record an unavailable device as untested.

| Application | Reader | Version | Speech | Braille | Evidence |
| --- | --- | --- | --- | --- | --- |
| QUILL | NVDA | | Not run | Not run | |
| QUILL | JAWS | | Not run | Not run | |
| QUILL | Narrator | | Not run | Not run | |
| QUILL Lite | NVDA | | Not run | Not run | |
| QUILL Lite | JAWS | | Not run | Not run | |
| QUILL Lite | Narrator | | Not run | Not run | |

## Read without changing a repository

1. For an offline native-control check, run `python -m tests.workbench_tree_spike`.
   Its local rows exercise focus, three levels, a deep branch, title changes
   and insertions. It does not connect to GitHub or cover the Workbench commands.
2. In each product open GitHub Workbench, then Community-Access/quill,
   Issues. Choose View > Show > As Tree. Use issue #2273 as a read-only
   example when available. Press F6 to reach the issue pane.
3. Use Right and Down to reach three levels. Check that the reader gives
   level, position and expanded state once. Try Left, Home, End, title
   type-ahead and Alt+Up. Alt+Up retains its Navigator action.
4. Try Alt+Shift+PageDown and Alt+Shift+PageUp. They should skip descendants
   to find siblings. Ctrl+Alt+Home should reach the root of this branch.
   Try F8 and Shift+F8 on loaded open issues. Compare Alt+1, Alt+3 and Alt+4
   with the visible path, state and progress. Record any missing readout.
5. Compare Applications, Shift+F10 and Item on a parent, leaf, locked issue
   and closed issue. Check that each disabled reason is given once. Test
   arrow access to flat-menu rows without a letter. Escape cancels.
6. Set high contrast, 200 percent display scaling and a 125 percent font.
   Check the outlines, mark indicator, status, help and prompts. Read each
   result on braille and verify focus stays where the action says it is.

## Simulated changes only

Use synthetic rows and a stub transport. If a suitable interactive fixture is
unavailable, record the step as not run. Never try a write on #2273.

1. Move the second sibling with Alt+Shift+Up and Alt+Shift+Down. Cancel once.
   Confirm a move, check its position, then press Ctrl+Z. A stale sibling
   list must stop the write and refresh. Check that a failed move leaves no
   successful Undo record.
2. Use Space on three issues. Check Alt+2, Ctrl+A twice, Shift+Down,
   Shift+Up and Escape. Verify that collapse preserves hidden marks.
   Preview Close, cancel, then simulate a confirmed first change and a
   network failure on the second. Check that Details distinguishes the
   third untouched issue. No retry should reverse the first result.
3. Expand slowly, collapse before the answer and repeat with an error.
   Press Enter on Retry. Check that page one survives a page-two failure.
   Low rate limits should stop automatic expansion. Verify no extra focus
   speech when the placeholder changes.
4. Pending journeys include the master-plan shortcut, moving between
   parents by Cut and Paste, Undo for a group, and final-child progress
   speech. Keep each open until the feature and its reader record exist.

Attach the completed evidence to #2296. Repeat failed steps on the corrected
build. Phase 2 needs the Phase 1 native-reader record.
