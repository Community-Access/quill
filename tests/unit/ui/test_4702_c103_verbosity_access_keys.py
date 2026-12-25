"""Access keys are unique on each verbosity surface (#4702 C103).

Read off the live controls, not the source: the panel built three of its
labels with ``f"&{name}"``, which is why Speech, Sound and Safe Mode could all
claim S, and Visual and Validation both claim V, without the source-reading
gate seeing any of it. Windows cycles focus between duplicates instead of
pressing either, and nothing announces the loss.
"""

from __future__ import annotations

import re
from collections import Counter
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.verbosity.registry import default_registry  # noqa: E402
from quill.ui.verbosity_prefs import VerbosityPrefsPanel  # noqa: E402
from quill.ui.verbosity_token_editor import VerbosityTokenEditorDialog  # noqa: E402
from quill.ui.voice_reply_dialog import VoiceReplyDialog  # noqa: E402

_MNEMONIC = re.compile(r"&(\w)")


@pytest.fixture
def frame(wx_session_app):
    window = wx.Frame(None)
    yield window
    window.Destroy()


def _walk(window: wx.Window):
    for child in window.GetChildren():
        yield child
        yield from _walk(child)


def _keys(window: wx.Window) -> dict[str, list[str]]:
    """``{letter: [labels claiming it]}`` over every control under ``window``."""
    found: dict[str, list[str]] = {}
    for control in _walk(window):
        labels = [control.GetLabel()]
        if labels[0] and control.GetParent().GetLabel() == labels[0]:
            # A grouped radio box is a group inside a group carrying one
            # caption: one claim on the letter, not two.
            labels = []
        if isinstance(control, wx.RadioBox):
            labels += [control.GetString(i) for i in range(control.GetCount())]
        for label in labels:
            match = _MNEMONIC.search(label.replace("&&", ""))
            if match:
                found.setdefault(match.group(1).lower(), []).append(label)
    return found


def _duplicates(window: wx.Window) -> dict[str, list[str]]:
    return {key: labels for key, labels in _keys(window).items() if len(labels) > 1}


def test_preferences_panel_keys_are_unique(frame) -> None:
    panel = VerbosityPrefsPanel(frame)
    assert _duplicates(panel) == {}


def test_every_panel_button_can_be_reached_by_its_own_key(frame) -> None:
    panel = VerbosityPrefsPanel(frame)
    buttons = [c for c in _walk(panel) if isinstance(c, wx.Button)]
    keys = _keys(panel)
    assert len(buttons) == 9
    for button in buttons:
        match = _MNEMONIC.search(button.GetLabel())
        assert match, f"{button.GetLabel()!r} has no access key"
        assert keys[match.group(1).lower()] == [button.GetLabel()]


def test_the_always_on_visual_channel_takes_no_letter(frame) -> None:
    panel = VerbosityPrefsPanel(frame)
    visual = panel._channels["Visual"]
    assert not visual.IsEnabled()
    assert "&" not in visual.GetLabel()


def test_token_editor_keys_are_unique_and_cancel_has_none(frame) -> None:
    verb = default_registry().all()[0]
    dlg = VerbosityTokenEditorDialog(frame, verb, template=verb.default_template)
    try:
        assert _duplicates(dlg.dialog) == {}
        cancel = dlg.dialog.FindWindowById(wx.ID_CANCEL)
        assert "&" not in cancel.GetLabel()
    finally:
        dlg.dialog.Destroy()


def test_voice_reply_keys_are_unique(frame) -> None:
    settings = SimpleNamespace()
    host = wx.Dialog(frame)
    try:
        VoiceReplyDialog(wx, settings=settings).populate(host)
        counts = Counter({key: len(labels) for key, labels in _keys(host).items()})
        assert [key for key, count in counts.items() if count > 1] == []
        assert len(counts) >= 10  # four answers, five fields, Preview
    finally:
        host.Destroy()
