"""Preferences > Speech and Feedback: verbosity, the braille line and the Windows voice.

Joined to the Speech and Feedback page, after its "What the keys say" box, by
:func:`quill.apps.player_preference_pages.add_category` (a page of the same name
gains these rows rather than a second page). Nothing is kept until OK; each
control's F1 help is written where the control is made (GATE-PLAYER-HELP). No
access keys: this window's letters are spent (GATE-14), and Tab arrives.

What each choice does is in :mod:`quill.apps.player_speech`.
"""

from __future__ import annotations

from typing import Any

from quill.apps.player_preference_pages import SPEECH, PlayerCategory, add_category
from quill.apps.player_speech import (
    SELF_VOICE_KEY,
    SELF_VOICE_RATE_KEY,
    SELF_VOICE_VOICE_KEY,
    apply_self_voice,
    braille_fields,
    braille_line_on,
    verbosity,
)
from quill.core.announce.levels import LEVEL_LABELS, LEVELS, level_index
from quill.core.media import braille_status_line as bsl
from quill.core.media.player_verbosity import VERBOSITY_KEY
from quill.platform.windows import self_voice

__all__ = ["BRAILLE_GROUP", "CATEGORY", "VOICE_GROUP", "build_rows"]

BRAILLE_GROUP = "Braille status line"
VOICE_GROUP = "Speech without a screen reader"

_DEFAULT_VOICE = "Windows default voice"


def _voices() -> list[tuple[str, str]]:
    """(id, name) for each installed SAPI voice; none when SAPI is not there."""
    try:
        from quill.platform.windows import sapi5

        return [(voice.id, voice.name) for voice in sapi5.list_voices()]
    except Exception:  # noqa: BLE001 - no voices is an empty list, never an error
        return []


def _labelled(
    wx: Any, parent: Any, sizer: Any, label: str, choices: list[str], help_text: str
) -> Any:
    row = wx.BoxSizer(wx.HORIZONTAL)
    row.Add(wx.StaticText(parent, label=label), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
    choice = wx.Choice(parent, choices=choices)
    choice.SetHelpText(help_text)  # each caller's own sentence, passed in
    choice.SetName(label.rstrip(":"))
    row.Add(choice, 1, wx.EXPAND)
    sizer.Add(row, 0, wx.EXPAND | wx.ALL, 4)
    return choice


def build_rows(host: Any, page: Any, sizer: Any) -> Any:
    """The rows; returns what OK runs."""
    import wx

    from quill.apps.player_transport import save_deck_pref

    level = _labelled(
        wx,
        page,
        sizer,
        "Verbosity:",
        list(LEVEL_LABELS),
        (
            "Verbosity: how much the Player says after each key. Normal says what "
            "changed and where you are. Minimal says only what changed: the title "
            "without the track number, a position without the length. Verbose adds "
            "the time left, the format and the chapter. Error messages, and readouts "
            "you ask for, are the same at every level. Saved for next time."
        ),
    )
    level.SetSelection(level_index(verbosity()))

    box = wx.StaticBox(page, label=BRAILLE_GROUP)
    braille_sizer = wx.StaticBoxSizer(box, wx.VERTICAL)
    sizer.Add(braille_sizer, 0, wx.EXPAND | wx.ALL, 8)
    show_line = wx.CheckBox(box, label="Show playback status on the braille display after each key")
    show_line.SetHelpText(
        "Show playback status on the braille display after each key: after a "
        "playback key, your braille display shows the play state, position, "
        "speed and chapter or track, starting with whatever changed, while "
        "speech says only what changed. It stays until your screen reader's "
        "message time runs out, then the display returns to where you were. It "
        "updates by itself, when a chapter or track changes, only while the "
        "Player is the active window. NVDA and JAWS show it; Narrator cannot "
        "braille without speaking, so under Narrator the display shows the "
        "spoken words. Ctrl+F6 shows the line at any time. Saved for next time."
    )
    show_line.SetValue(braille_line_on())
    braille_sizer.Add(show_line, 0, wx.ALL, 4)
    from quill.ui.accessible_group import describe_group

    describe_group(box, show_line)
    chosen = braille_fields()
    field_checks: dict[str, Any] = {}
    field_help = {
        bsl.STATE: "Play state: Playing, Paused or Stopped, on the braille status line.",
        bsl.POSITION: (
            "Position and length, as a clock, on the braille status line: 0:12:30/1:02:00."
        ),
        bsl.SPEED: "Speed on the braille status line: 1.5x.",
        bsl.PLACE: "Track or chapter on the braille status line: its number, the "
        "count and its title, last because it is the longest.",
    }
    for name in bsl.FIELDS:
        check = wx.CheckBox(box, label=bsl.FIELD_LABELS[name])
        check.SetHelpText(
            f"{field_help[name]} Whatever a key changed is shown even when its box "
            "is clear. Saved for next time."
        )
        check.SetValue(name in chosen)
        braille_sizer.Add(check, 0, wx.LEFT | wx.BOTTOM, 4)
        field_checks[name] = check
        describe_group(box, check)  # "Braille status line" (GATE-GROUP)

    voice_box = wx.StaticBox(page, label=VOICE_GROUP)
    voice_sizer = wx.StaticBoxSizer(voice_box, wx.VERTICAL)
    sizer.Add(voice_sizer, 0, wx.EXPAND | wx.ALL, 8)
    from quill.apps.player_speech import _pref

    mode = _labelled(
        wx,
        voice_box,
        voice_sizer,
        "Speak with the Windows voice:",
        list(self_voice.MODE_LABELS),
        (
            "Speak with the Windows voice: when QUILL Player speaks its messages with "
            "the Windows voice, offline. Only when no screen reader is running, the "
            "choice it starts with: with NVDA, JAWS, Narrator or another screen reader "
            "running, your screen reader speaks them instead. Always speaks them in the Windows "
            "voice instead of the screen reader's, at the same time as the screen "
            "reader reads the window; they are not in your screen reader's speech "
            "history, and any key in the Player window stops the Windows voice. Your braille "
            "display still shows them, except under Narrator. Never leaves them to "
            "your screen reader, or to the status bar; under Never, Windows voice, "
            "Speaking rate and Play a Sample are unavailable. Saved for next time."
        ),
    )
    mode.SetSelection(self_voice.MODES.index(self_voice.normalize_mode(_pref(SELF_VOICE_KEY))))
    installed = _voices()
    voice = _labelled(
        wx,
        voice_box,
        voice_sizer,
        "Windows voice:",
        [_DEFAULT_VOICE] + [name for _id, name in installed],
        (
            "Windows voice: the voice the Player speaks in when the Windows voice "
            "speaks. The list is the Windows voices installed for speech programs; "
            "Narrator's natural voices are not among them. A voice that has been "
            "removed falls back to the Windows default voice. Saved for next time."
        ),
    )
    saved_voice = _pref(SELF_VOICE_VOICE_KEY)
    ids = [voice_id for voice_id, _name in installed]
    voice.SetSelection(ids.index(saved_voice) + 1 if saved_voice in ids else 0)
    rates = list(self_voice.RATE_CHOICES)
    rate = _labelled(
        wx,
        voice_box,
        voice_sizer,
        "Speaking rate:",
        [self_voice.rate_label(value) for value in rates],
        (
            "Speaking rate: how fast the Windows voice speaks, on Windows' own scale "
            "from minus 6 to 10, where 0 is the voice's normal rate. Each voice is a "
            "little different. Saved for next time."
        ),
    )
    try:
        saved_rate = int(_pref(SELF_VOICE_RATE_KEY) or 0)
    except ValueError:
        saved_rate = 0
    rate.SetSelection(min(range(len(rates)), key=lambda i: abs(rates[i] - saved_rate)))
    sample = wx.Button(voice_box, label="Play a Sample")
    sample.SetHelpText(
        "Play a Sample: says a sentence in the voice and at the rate chosen above, "
        "so you can hear them before you press OK. It plays even with a screen "
        "reader running."
    )
    voice_sizer.Add(sample, 0, wx.ALL, 4)

    def chosen_voice() -> str:
        index = voice.GetSelection()
        return ids[index - 1] if 0 < index <= len(ids) else ""

    def sync(_event: Any = None) -> None:
        on = self_voice.MODES[max(0, mode.GetSelection())] != self_voice.NEVER
        for control in (voice, rate, sample):
            control.Enable(on)

    def play_sample(_event: Any = None) -> None:
        # The voice and rate on trial until the window closes, when the saved
        # ones come back (OK has saved the new ones by then; Cancel has not).
        current = self_voice.current()
        self_voice.configure(current.mode, chosen_voice(), rates[max(0, rate.GetSelection())])
        self_voice.speak_sample("This is how QUILL Player sounds in the Windows voice.")

    def closing(event: Any) -> None:
        if event.GetEventObject() is page:
            apply_self_voice()
        event.Skip()

    mode.Bind(wx.EVT_CHOICE, sync)
    sample.Bind(wx.EVT_BUTTON, play_sample)
    page.Bind(wx.EVT_WINDOW_DESTROY, closing)
    sync()

    def keep() -> None:
        save_deck_pref(VERBOSITY_KEY, LEVELS[max(0, level.GetSelection())])
        save_deck_pref(bsl.BRAILLE_STATUS_KEY, "on" if show_line.GetValue() else "off")
        picked = {name for name, check in field_checks.items() if check.GetValue()}
        save_deck_pref(bsl.BRAILLE_FIELDS_KEY, bsl.fields_to_text(picked) or "none")
        save_deck_pref(SELF_VOICE_KEY, self_voice.MODES[max(0, mode.GetSelection())])
        save_deck_pref(SELF_VOICE_VOICE_KEY, chosen_voice())
        save_deck_pref(SELF_VOICE_RATE_KEY, str(rates[max(0, rate.GetSelection())]))
        apply_self_voice()

    return keep


CATEGORY = PlayerCategory(
    SPEECH,
    "Speech and Feedback: what each kind of key says, how much it says, the "
    "braille status line, and when the Windows voice speaks.",
    build_rows,
)
add_category(CATEGORY)
