"""The transcript reader's keys: one table for the window, its menu and the docs.

Plan appendix C.3. The shared transcript reader (``quill/ui/transcript_reader.py``)
is a **read-only** text box, so a letter typed there can never insert anything:
that is what makes single letters safe for the most frequent moves, the way a
screen reader's own browse mode uses H and P. These keys belong to the reader
window only. They are not editor keys (family rule 7), never reach a document,
and are not in :data:`quill.core.keymap.DEFAULT_KEYMAP`.

The reader's char hook, its Navigate menu (and Cast's Transcript menu bar),
``docs/keyboard-reference.md`` and the documentation chord gate all read this
table, so a key cannot be taught in one place and bound in another.

Changes from the C.3 proposals, each for a reason:

* **Find Previous, Shift+F3**, added beside F3, because every Find in the
  family has both directions.
* **Show Only This Speaker, F**, the C.3 "optional view" given a key: F for
  filter, pressed again (or Escape) to show everyone.
* **Say the Speaker's Name on Every Paragraph, Ctrl+Shift+N**, the C.3 setting
  given a key so its menu row has one: N for name. Ctrl+Shift+S would have been
  the obvious letter, and it is Save As in the programs people come from.
* **List Links, Ctrl+Shift+L**, the reader's existing key, listed so the menu
  shows it.
* **Speakers List, Ctrl+Shift+F** (2026-12-16), beside Sections List: F is this
  speaker, Ctrl+Shift+F every speaker, as H is the next section and
  Ctrl+Shift+H every section. The editor's Ctrl+Shift+F (Selection Font) means
  nothing in a read-only reader (family rule 7).
* **Save As moves its access key from S to A** (``Save &As...``): Alt+S is Same
  Speaker's Next Turn while the transcript has focus, and an access key that
  works only from the buttons is one GATE-14 would call a duplicate.
* Down and Up are the text box's own keys and stay unbound here (``native``):
  one turn or paragraph is one line, so the box already moves by turns.

Pure and wx-free.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "READER_KEYS",
    "SEPARATOR",
    "ReaderKey",
    "chord_for",
    "command_for_chord",
    "describe_key",
    "menu_label",
]

#: A separator in the menu, by its command name.
SEPARATOR = "-"


@dataclass(frozen=True, slots=True)
class ReaderKey:
    """One reader command: what it runs, how its menu row reads, its key."""

    #: The reader method this runs, or :data:`SEPARATOR`.
    command: str
    #: The menu row, with its access key.
    label: str = ""
    #: The key, as the menu and the docs write it ("" for none).
    key: str = ""
    #: One sentence for F1 and the docs.
    help: str = ""
    #: A check item: a view or a setting that is on or off.
    check: bool = False
    #: The text box's own key, documented here and never bound by the reader.
    native: bool = False


_SEP = ReaderKey(SEPARATOR)

#: Menu order. The keyboard reference and the guides' tables follow it.
READER_KEYS: tuple[ReaderKey, ...] = (
    ReaderKey(
        "next_turn",
        "Next Turn",
        "Down",
        "Moves to the next line: the next turn, or the next paragraph of a long one.",
        native=True,
    ),
    ReaderKey(
        "previous_turn",
        "Previous Turn",
        "Up",
        "Moves to the line above.",
        native=True,
    ),
    ReaderKey(
        "next_speaker_change",
        "Next &Speaker Change",
        "S",
        "Moves to the next time somebody else starts speaking, skipping the rest "
        "of this speaker's paragraphs.",
    ),
    ReaderKey(
        "previous_speaker_change",
        "&Previous Speaker Change",
        "Shift+S",
        "Moves back to where the previous speaker started.",
    ),
    ReaderKey(
        "next_same_speaker",
        "Same Speaker's Ne&xt Turn",
        "Alt+S",
        "Moves to the next turn by the person speaking on this line.",
    ),
    ReaderKey(
        "previous_same_speaker",
        "Same Speaker's Pre&vious Turn",
        "Alt+Shift+S",
        "Moves to the previous turn by the person speaking on this line.",
    ),
    _SEP,
    ReaderKey(
        "next_section",
        "&Next Section",
        "H",
        "Moves to the next section heading, which says when the section starts.",
    ),
    ReaderKey(
        "previous_section",
        "Previous Sec&tion",
        "Shift+H",
        "Moves to the heading of the section you are in, or the one before it.",
    ),
    ReaderKey(
        "show_sections",
        "Sections &List...",
        "Ctrl+Shift+H",
        "Lists every section with its time. Enter goes to the one you choose.",
    ),
    ReaderKey(
        "show_speakers",
        "Speakers L&ist...",
        "Ctrl+Shift+F",
        "Lists each speaker in the order first heard, with how long they talk, their share "
        "of the talking and their number of turns. Enter goes to their next turn.",
    ),
    ReaderKey(
        "go_to_time",
        "&Go to Time...",
        "Ctrl+G",
        'Goes to a time you type: minutes ("10"), minutes and seconds ("10:00"), '
        'or hours, minutes and seconds ("1:02:30").',
    ),
    ReaderKey(
        "go_to_playing",
        "Go to What's Pla&ying",
        "Ctrl+.",
        "Moves to the line being played now. Playback never moves your place by itself.",
    ),
    _SEP,
    ReaderKey(
        "jump_to_caret",
        "Play from &Here",
        "Enter",
        "Plays from the line you are on, when this transcript's recording is playing.",
    ),
    ReaderKey(
        "where_am_i",
        "&Where Am I",
        "W",
        "Says who is speaking, the section, the time, which turn this is and how long "
        "the turn runs.",
    ),
    _SEP,
    ReaderKey(
        "find",
        "&Find...",
        "Ctrl+F",
        "Finds words in the transcript and says when they were said and by whom.",
    ),
    ReaderKey("find_next", "Find N&ext", "F3", "Finds the same words again, further on."),
    ReaderKey(
        "find_previous", "Find Previ&ous", "Shift+F3", "Finds the same words again, further back."
    ),
    ReaderKey(
        "show_links",
        "Lin&ks...",
        "Ctrl+Shift+L",
        "Lists every web address in the transcript, to open or copy.",
    ),
    _SEP,
    ReaderKey(
        "rename_speaker",
        "&Rename Speaker...",
        "F2",
        "Names the speaker on this line everywhere in the transcript, and keeps the "
        "name for next time. A name another speaker has offers to merge the two.",
    ),
    ReaderKey(
        "toggle_speakers",
        "Show Speakers",
        "V",
        "Show or hide speaker names without moving off the current words.",
        check=True,
    ),
    ReaderKey(
        "choose_timestamps",
        "Timestamps...",
        "T",
        "Choose none, section headings, each turn, each paragraph or a regular interval.",
    ),
    ReaderKey(
        "toggle_timestamps",
        "Show Timestamps",
        "Shift+T",
        "Hide times or restore the last visible timestamp setting.",
        check=True,
    ),
    ReaderKey(
        "toggle_speaker_filter",
        "Show Only This Spe&aker",
        "F",
        "Shows only the turns of the speaker on this line. F again, or Escape, shows everyone.",
        check=True,
    ),
    ReaderKey(
        "toggle_key_describer",
        "Key &Describer",
        "D",
        "Describe a reader key without running it. D or Escape exits.",
        check=True,
    ),
    ReaderKey(
        "toggle_repeat_speaker",
        "Say the Speaker's Na&me on Every Paragraph",
        "Ctrl+Shift+N",
        "Starts every paragraph with the speaker's name, not only the first one "
        "of each turn. Off unless you turn it on; kept for every transcript.",
        check=True,
    ),
)

#: Key names as wx key codes spell them, for :func:`chord_for`.
_NAMED = {
    "return": "Enter",
    "enter": "Enter",
    "numpad_enter": "Enter",
    "escape": "Escape",
    "period": ".",
}


def chord_for(key: str, *, ctrl: bool = False, alt: bool = False, shift: bool = False) -> str:
    """The table's spelling of a key press: ``chord_for("s", alt=True)`` is ``Alt+S``.

    *key* is a printable character or a key name (``F3``, ``Enter``).
    """
    name = _NAMED.get(key.lower(), key)
    if len(name) == 1:
        name = name.upper()
    elif name[:1] in "fF" and name[1:].isdigit():
        name = name.upper()
    parts = [mod for mod, down in (("Ctrl", ctrl), ("Alt", alt), ("Shift", shift)) if down]
    return "+".join([*parts, name])


_BY_CHORD: dict[str, str] = {
    entry.key.casefold(): entry.command
    for entry in READER_KEYS
    if entry.key and not entry.native and entry.command != SEPARATOR
}


def command_for_chord(chord: str) -> str:
    """The reader command a chord runs, or "" when the reader leaves it alone."""
    return _BY_CHORD.get(chord.casefold(), "")


def menu_label(entry: ReaderKey) -> str:
    """The menu row with its key, as a wx menu writes one."""
    return f"{entry.label}\t{entry.key}" if entry.key else entry.label


def describe_key(chord: str) -> str:
    """The family's Key Describer, scoped to the read-only transcript."""
    from quill.core.key_describer import describe

    keys = {row.command: row.key for row in READER_KEYS if row.key}
    labels = {row.command: row.label.replace("&", "").rstrip(".") for row in READER_KEYS}
    return describe(chord, keys, labels)
