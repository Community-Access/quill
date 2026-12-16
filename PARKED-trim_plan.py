import sys
from pathlib import Path

commit = sys.argv[1]
p = Path("player.md")
s = p.read_text(encoding="utf-8")
start = s.index("## 10. The queue, and moving things in it")
end = s.index("### 10.9 Formats and library")
new = f"""## 10. The queue, and moving things in it

**Done in {commit}** (10.1 to 10.8). Winamp's queue is **Up Next**, a second
list straight after the Playlist; the user guide's chapter 3b and the PRD's
section 9.0a say what a listener gets. In brief:

- **The model** is one wx-free `UpNext` in `quill/core/media/up_next.py`, every
  operation answering the words to say. Cast's block moves (`nudge`,
  `place_relative`, `block_to_end`, `block_next_to`) moved into it, and
  `quill/core/podcasts/queue.py` and `queue_selection.py` now call them there;
  Cast's behaviour and tests are unchanged. `quill/core/media/list_moves.py`
  holds the one `ChangeHistory` over both lists, grab mode and Move To's place
  finder. Order rules stay `PlayQueue`'s; persistence is `player_up_next.json`
  through `write_json_atomic`.
- **Keys, as decided:** Q / Shift+Q, Alt+Up/Down, Alt+Page Up/Down,
  Alt+Home/End, **M** Move To..., **Shift+M** grab mode, Ctrl+X / Ctrl+V /
  Ctrl+Shift+V, Delete, Ctrl+Z / Ctrl+Y, and **Ctrl+Shift+Q** to go to Up Next
  (not Alt+U, the Mute button's letter).
- **Between the lists: Ctrl+Shift+Right** (to Up Next) and **Ctrl+Shift+Left**
  (to the Playlist). Ctrl+Shift+Up/Down are speed (R3); Alt+Shift+Up/Down
  already mean "move within a list" in Radio, Cast and Lite; Ctrl+Alt+Up/Down
  are Cast's queue steps. The horizontal pair is bound by no app in the
  family's menus, and Right goes on to what plays next.
- **Cut and the two Pastes** are on the row menus, not the menu bar, which
  already gives Ctrl+V and Ctrl+Shift+V to Stop After Current and Type a Voice
  Command. **Clear Up Next** is Alt+Shift+Delete; **Load Playlist into Up
  Next** and **Save Up Next as Playlist** are Ctrl+Alt+Shift+O and S.
- **Find a Setting or Command** (the Player's Command Palette) is built from
  the menu rows, so it lists every queue command with its key.
- **A held move key** says its first place at once and its last when the key
  rests (`_say_move`), rather than every step.

**Still to do from this section:**

- The Explorer **"Queue in QUILL Player"** verb. The command line it runs
  (`--queue`, `--play-next`) and the hand-over that keeps the window where it
  is are done; registering the verb belongs with the Player's installer, which
  is not in the tree yet.
- **Q in Recently Played**, once Recently Played exists (10.9).
- **Mouse drag-reordering** within and between the lists, with an insertion
  line. Dropping files from Explorer onto Up Next works.
- **"Send to QUILL Player's Up Next"** from Cast and Radio (10.7), later.
- The NVDA and JAWS check of section 12 for the move announcements and grab
  mode.

"""
s = s[:start] + new + s[end:]
p.write_bytes(s.encode("utf-8"))
print("ok")
