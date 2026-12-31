# Player Classic Keyboard Mode acceptance and startup benchmark

## Scope and evidence

Local model tests, source lint, guide and inventory tests cover exact contextual
keys and ordinary-mode isolation. Native Player construction and timing are
instrumented in `tests/unit/apps/test_player_classic_mode.py`; no display was
available in the headless development environment. No native speedup or
screen-reader behavior is claimed without Windows results.

The bounded cold-start candidate defers main Playlist presentation, Getting
Started field, AI line, Chapter tree, Bookmark list/buttons, and Advanced read-only page. It keeps the existing
PlayerPanel engine, Deck, chapter/bookmark models, DSP and effects,
menus' command metadata, real session restoration, media keys, and timers
ready. Classic Playlist and EQ surfaces construct widgets on demand; only
lightweight guide imports are prewarmed on the GUI idle queue. No background
thread constructs wx widgets. The larger engine/fully model-only split is
deferred because the existing audio chain still reads state from DSP controls.

## Windows setup

Use the shipping Python/runtime and wxPython 4.4 candidate when available,
same fixed hardware, identical local fixture files, and a fresh isolated
QUILL_DATA_DIR. Compare current main's normal startup to this candidate's
normal and opted-in Classic startup. Never run the benchmark on a person's
actual listening profile. Use separate fresh processes (not just alternating
within the same wx.App) and alternate order to reduce machine warm-up bias.

Run the native smoke for both parameter variants with stdout visible:

```powershell
py -m pytest -q -s "tests/unit/apps/test_player_classic_mode.py"
```

Repeat each individual parametrized node ID at least 10 times in new Python
processes, first after a cold machine restart and then warm. Record median,
p95 and peak working set for:

- Process launch to focused, usable Deck with its real track/status readout.
- First F1 and Ctrl+F1 (typed search, matching current context, Escape back).
- First Ctrl+P/Ctrl+Comma Preferences (category keyboard focus, Cancel back).
- First Alt+E/Alt+G (playlist and real EQ ready, audio unaffected).
- First Alt+L independent Library window (search field focused; no network search performed).
- First normal expansion (Ctrl+Alt+Shift+K) and first Advanced tab, then repeat.
- Normal startup regression (same app build, no opt-in).

Also record errors, active window, visible control count, whether a pending
callback duplicates widget creation, installed runtime/version, and first-play
session restore state. Do not adopt a broader lazy-start architecture unless
it measurably improves startup without a material first-use latency regression;
use the first focused usable control, not only constructor completion.

## Native accessibility acceptance

- JAWS and NVDA keyboard/speech/braille: minimal Deck only, normal ALT+F4,
  recovery F10/Alt+F and Ctrl+Alt+Shift+K; Tab does not reach hidden fields.
- Alt+E/Alt+G windows are independent, Ctrl+Tab cycles, Ctrl+F4/Escape closes;
  Alt+W/Ctrl+Alt+P returns to reachable Deck. Playlist editing and context menus
  work, including Mark Tracks after its separate draft is integrated.
- Verify all 20 EQ band keys, boost, N, preset chooser and actual filtered audio,
  respecting unsupported backend warnings.
- Verify Ctrl+P/Ctrl+Comma and searchable F1 from each window, including dialog
  focus restoration and checked chapter popup when its draft is integrated.
- Repeat enter/exit and startup/restore with playing, paused, stopped,
  shuffled, local resume, and media keys; no special mode, stop marker,
  effects setting, playback position, queue, selection, or logical focus is lost.
- Safe Mode always restores normal view. Native startup preference is opt-in.
- Deliberately unsupported or different: physical rename, visual skins/video,
  implicit creation of preset associations, last-window hiding. A is now explicit Classic-only opt-in for remembered setups. Library stays in the persistent modeless cycle and
  retains ordinary Tab and keyboard search behavior.
