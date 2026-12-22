"""#2200 rows 27, 32, 35, 36 and N5 by the real handlers and the real windows.

Convert > Process with Auphonic runs on a stand-in host (the mixin over a fake
shell, as in ``test_converter_auphonic``) with the real queue inspection, the
real lifecycle and the real client. The windows are the real ones too, built in
memory: ``_show_modal_dialog`` is a script that works each window's own
controls (Output format, Output bitrate, the Presets and Audition button, the
field list, the Studio Voice question) and answers it. Only ``urlopen`` is
replaced, by :mod:`tests.unit.core.auphonic_fake`, and ffprobe by a function.
No network, no account, no token and no real upload.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import wx

from quill.apps import converter_auphonic
from quill.core.audio import media_probe
from quill.core.audio.media_probe import MediaInfo, StreamInfo
from quill.core.publish import auphonic_history, auphonic_plan
from quill.core.publish.auphonic_fields import OFF, SET, STUDIO_VOICE, USE_PRESET
from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices
from quill.ui import converter_auphonic_consent_dialog as consent_ui
from quill.ui import converter_auphonic_dialog as dialogs
from quill.ui import converter_auphonic_presets_dialog as presets_ui
from quill.ui import converter_auphonic_studio_voice as studio_voice
from tests.unit.apps.test_converter_auphonic import _Host, _NowThread
from tests.unit.core.auphonic_fake import FakeAuphonic, auphonic_fake  # noqa: F401, F811
from tests.wx_session import patch_call_after

#: One step of a script: (field key, source, value or None).
Step = tuple[str, str, object]


@pytest.fixture()
def wx_app(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)  # SetHelpText stores nothing without one
    return wx_session_app


class _Scripted(_Host):
    """The stand-in host, whose modal windows are worked by a script instead of a person."""

    def __init__(self, tmp_path: Path, entries: list[Path]) -> None:
        super().__init__(tmp_path, entries)
        self.titles: list[str] = []
        self.confirmations: list[str] = []
        self.problems: list[str] = []
        #: Work the Process with Auphonic window before its OK.
        self.main: Callable[[dialogs.AuphonicDialog], None] = lambda _d: None
        #: Field choices made in Presets and Fields, in order.
        self.fields: list[Step] = []
        #: The answer to the Studio Voice question, and what the window was like.
        self.studio_voice_answer = wx.ID_CANCEL
        self.studio_voice_seen: list[dict[str, Any]] = []
        self.send = True

    def _show_modal_dialog(self, dialog: wx.Dialog, title: str) -> int:
        self.titles.append(title)
        if title == dialogs.PROCESS_TITLE:
            assert isinstance(dialog, dialogs.AuphonicDialog)
            self.main(dialog)
            if self.fields:
                dialog.edit_presets()  # the Presets and Audition button
            self.problems.append(dialog._problem(dialog.choices(), dialog.token()))
            return wx.ID_CANCEL if self.problems[-1] else wx.ID_OK
        if title == presets_ui.PRESETS_TITLE:
            assert isinstance(dialog, presets_ui.AuphonicPresetsDialog)
            for key, source, value in self.fields:
                _choose(dialog, key, source, value)
            return wx.ID_OK
        if title == studio_voice.STUDIO_VOICE_TITLE:
            assert isinstance(dialog, consent_ui.ConsentDialog)
            self.studio_voice_seen.append({
                "default_is_cancel": dialog.GetDefaultItem() is dialog.FindWindow(wx.ID_CANCEL),
                "text": dialog._body.GetValue(),
                "said_before": list(self.said),
                "ok": dialog.FindWindow(wx.ID_OK).GetLabel(),
            })
            return self.studio_voice_answer
        if title == dialogs.CONFIRM_TITLE:
            self.confirmations.append(dialog._body.GetValue())  # type: ignore[attr-defined]
            return wx.ID_OK if self.send else wx.ID_CANCEL
        raise AssertionError(f"unexpected window: {title}")


def _choose(dialog: presets_ui.AuphonicPresetsDialog, key: str, source: str, value: object) -> None:
    """Pick field *key* in the list, then work This field and Value as a person would."""
    dialog._list.SetSelection(dialog._keys.index(key))
    dialog._show_field()
    dialog._source.SetSelection(dialog._source_keys.index(source))
    dialog._source_changed()
    if source == SET and value is not None:
        item = next(i for i in presets_ui.FIELD_TABLE if i.key == key)
        dialog._value.SetSelection([v for v, _w in item.values].index(value))
        dialog._value_changed()


def _pick(control: wx.Choice, words: str) -> None:
    control.SetSelection(control.GetStrings().index(words))
    event = wx.CommandEvent(wx.wxEVT_CHOICE, control.GetId())
    event.SetEventObject(control)
    control.GetEventHandler().ProcessEvent(event)


@pytest.fixture()
def env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    auphonic_fake: FakeAuphonic,  # noqa: F811
    wx_app: Any,
) -> dict[str, Any]:
    """A host with one queued sound file and the fake Auphonic behind it."""
    talk = tmp_path / "talk.wav"
    talk.write_bytes(b"RIFF....")
    music = tmp_path / "music.wav"
    music.write_bytes(b"RIFF....")

    def probe(path: Path, **_k: Any) -> MediaInfo:
        return MediaInfo(
            path=path, duration_s=600.0, streams=(StreamInfo(kind="audio", codec="x"),)
        )

    monkeypatch.setattr(media_probe, "probe", probe)
    data = tmp_path / "data" / "converter"
    monkeypatch.setattr(auphonic_plan, "pending_path", lambda _d=None: data / "pending.json")
    monkeypatch.setattr(auphonic_history, "history_path", lambda _d=None: data / "history.json")
    monkeypatch.setattr(converter_auphonic, "load_token", lambda: "tok")
    monkeypatch.setattr(converter_auphonic.threading, "Thread", _NowThread)
    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))
    host = _Scripted(tmp_path, [talk])
    return {"host": host, "fake": auphonic_fake, "talk": talk, "music": music}


def _bodies(fake: FakeAuphonic) -> list[dict[str, Any]]:
    return [production.body for production in fake.productions.values()]


def _algorithms(fake: FakeAuphonic) -> dict[str, Any]:
    (body,) = _bodies(fake)
    return dict(body.get("algorithms", {}))


# -- compression method and voice filtering method ----------------------------------------


def test_left_alone_neither_field_is_in_the_request(env) -> None:
    host, fake = env["host"], env["fake"]
    host.process_with_auphonic()
    (body,) = _bodies(fake)
    assert "algorithms" not in body and "output_files" not in body
    assert presets_ui.PRESETS_TITLE not in host.titles


@pytest.mark.parametrize("key", ["compressor", "filter_method"])
def test_a_field_put_back_to_the_presets_value_sends_nothing(env, key: str) -> None:
    host, fake = env["host"], env["fake"]
    first = "soft" if key == "compressor" else "autoeq"
    host.fields = [(key, SET, first), (key, USE_PRESET, None)]
    host.process_with_auphonic()
    (body,) = _bodies(fake)
    assert "algorithms" not in body
    assert "Processing: the preset's own processing, unchanged." in host.confirmations[0]


@pytest.mark.parametrize("value", ["auto", "soft", "medium", "hard"])
def test_a_compression_method_set_reaches_the_request_alone(env, value: str) -> None:
    host, fake = env["host"], env["fake"]
    host.fields = [("compressor", SET, value)]
    host.process_with_auphonic()
    assert _algorithms(fake) == {"compressor": value}
    assert "except compression method, which you set yourself" in host.confirmations[0]


def test_compression_turned_off_reaches_the_request_as_off(env) -> None:
    host, fake = env["host"], env["fake"]
    host.fields = [("compressor", OFF, None)]
    host.process_with_auphonic()
    assert _algorithms(fake) == {"compressor": "off"}


@pytest.mark.parametrize("value", ["hipfilter", "autoeq", "bwe"])
def test_a_voice_filtering_method_set_reaches_the_request_alone(env, value: str) -> None:
    host, fake = env["host"], env["fake"]
    host.fields = [("filter_method", SET, value)]
    host.process_with_auphonic()
    assert _algorithms(fake) == {"filtermethod": value}
    assert studio_voice.STUDIO_VOICE_TITLE not in host.titles  # only Studio Voice asks


def test_voice_filtering_method_has_no_off_and_its_switch_does_that(env, wx_app) -> None:
    host, fake = env["host"], env["fake"]
    seen: list[list[str]] = []

    def look(dialog: dialogs.AuphonicDialog) -> None:
        window = presets_ui.AuphonicPresetsDialog(
            None,
            choices=dialog.choices(),
            files=[env["talk"]],
            token="tok",
            account="",
            announce=host.said.append,
            refuse=host.boxes.append,
            show_modal=None,
        )
        try:
            window._list.SetSelection(window._keys.index("filter_method"))
            window._show_field()
            seen.append(window._source.GetStrings())
        finally:
            window.Destroy()

    host.main = look
    host.fields = [("filtering", OFF, None)]
    host.process_with_auphonic()
    assert seen == [["Use the preset's value", "Set it myself"]]
    assert _algorithms(fake) == {"filtering": False}


def test_a_method_with_its_switch_off_is_refused_and_nothing_is_sent(env) -> None:
    host, fake = env["host"], env["fake"]
    host.fields = [("filtering", OFF, None), ("filter_method", SET, "autoeq")]
    host.process_with_auphonic()
    assert host.problems == ["A voice filtering method needs voice filtering on, not off."]
    assert fake.requests == [] and host.confirmations == []


def test_a_multitrack_production_puts_both_on_every_track(env) -> None:
    host, fake = env["host"], env["fake"]
    host._entries = [(env["talk"], None), (env["music"], None)]

    def multitrack(dialog: dialogs.AuphonicDialog) -> None:
        dialog._mode.SetSelection(1)
        dialog._title.SetValue("Episode 1")

    host.main = multitrack
    host.fields = [("compressor", SET, "medium"), ("filter_method", SET, "hipfilter")]
    host.process_with_auphonic()
    (body,) = _bodies(fake)
    assert body["is_multitrack"] is True
    assert [entry["algorithms"] for entry in body["multi_input_files"]] == [
        {"compressor": "medium", "filtermethod": "hipfilter"},
        {"compressor": "medium", "filtermethod": "hipfilter"},
    ]
    assert "algorithms" not in body


def test_batch_sends_the_fields_with_every_production(env) -> None:
    host, fake = env["host"], env["fake"]
    host._entries = [(env["talk"], None), (env["music"], None)]
    host.fields = [("compressor", SET, "soft")]
    host.process_with_auphonic()
    assert [body["algorithms"] for body in _bodies(fake)] == [{"compressor": "soft"}] * 2


# -- Studio Voice (beta) ------------------------------------------------------------------


def test_studio_voice_asks_first_and_cancel_is_the_default(env) -> None:
    host, fake = env["host"], env["fake"]
    host.fields = [("filter_method", SET, STUDIO_VOICE)]
    host.process_with_auphonic()  # the script answers the question with Cancel
    (seen,) = host.studio_voice_seen
    assert seen["default_is_cancel"]  # Enter declines
    assert seen["ok"] == "Use Studio Voice"
    assert "beta" in seen["text"] and "credit" in seen["text"]
    assert "could not confirm what Auphonic charges" in seen["text"]
    # The words are in the focused read-only box, which the reader reads: nothing
    # was announced about them, so they are heard once (GATE-13).
    assert seen["said_before"] == []
    assert host.said.count(studio_voice.DECLINED) == 1
    # Declined: the field went back to what it was (the first method, not Studio Voice).
    assert _algorithms(fake) == {"filtermethod": "hipfilter"}
    assert "Studio Voice" not in host.confirmations[0]


def test_studio_voice_declined_from_the_presets_value_leaves_the_field_alone(wx_app, tmp_path):
    said: list[str] = []
    asked: list[str] = []

    def modal(_dialog: wx.Dialog, title: str) -> int:
        asked.append(title)
        return wx.ID_CANCEL

    window = presets_ui.AuphonicPresetsDialog(
        None,
        choices=AuphonicChoices(preset_uuid="P1", preset_label="Speech"),
        files=[tmp_path / "a.wav"],
        token="tok",
        account="",
        announce=said.append,
        refuse=said.append,
        show_modal=modal,
    )
    try:
        _choose(window, "filter_method", SET, "bwe")
        assert asked == []
        _choose(window, "filter_method", SET, STUDIO_VOICE)
        assert asked == [studio_voice.STUDIO_VOICE_TITLE]
        assert window.plan().choice("filter_method").value == "bwe"  # as it was
        assert window._value.GetStringSelection() == "Voice AutoEQ with bandwidth extension"
        assert said == [studio_voice.DECLINED]
    finally:
        window.Destroy()


def test_studio_voice_accepted_is_sent_and_named_in_the_confirmation(env) -> None:
    host, fake = env["host"], env["fake"]
    host.studio_voice_answer = wx.ID_OK
    host.fields = [("filter_method", SET, STUDIO_VOICE)]
    host.process_with_auphonic()
    assert _algorithms(fake) == {"filtermethod": STUDIO_VOICE}
    assert host.titles.count(studio_voice.STUDIO_VOICE_TITLE) == 1
    assert studio_voice.DECLINED not in host.said
    assert "(voice filtering by Studio Voice, a beta feature)" in host.confirmations[0]


def test_studio_voice_already_chosen_is_not_asked_about_again(wx_app, tmp_path) -> None:
    asked: list[str] = []

    def modal(_dialog: wx.Dialog, title: str) -> int:
        asked.append(title)
        return wx.ID_OK

    window = presets_ui.AuphonicPresetsDialog(
        None,
        choices=AuphonicChoices(),
        files=[tmp_path / "a.wav"],
        token="tok",
        account="",
        announce=lambda _t: None,
        refuse=lambda _t: None,
        show_modal=modal,
    )
    try:
        _choose(window, "filter_method", SET, STUDIO_VOICE)
        window._value_changed()  # the same value again: no second question
        assert asked == [studio_voice.STUDIO_VOICE_TITLE]
        _choose(window, "filter_method", SET, "autoeq")
        _choose(window, "filter_method", SET, STUDIO_VOICE)  # chosen afresh: asked again
        assert len(asked) == 2
    finally:
        window.Destroy()


def test_the_studio_voice_window_has_help_on_every_control(wx_app) -> None:
    shown: list[wx.Dialog] = []

    def modal(dialog: wx.Dialog, _title: str) -> int:
        shown.append(dialog)
        assert dialog.GetTitle() == studio_voice.STUDIO_VOICE_TITLE
        for control in (dialog._body, dialog.FindWindow(wx.ID_OK), dialog.FindWindow(wx.ID_CANCEL)):
            assert control.GetHelpText().strip()
        assert dialog.FindWindow(wx.ID_CANCEL).GetLabel() == "Cancel"  # no access key
        return wx.ID_CANCEL

    from quill.core.publish.auphonic_fields import FieldChoice, FieldPlan

    said: list[str] = []
    agreed = studio_voice.allowed(
        None, modal, said.append, FieldPlan(), "filter_method", FieldChoice(SET, STUDIO_VOICE)
    )
    assert not agreed and len(shown) == 1 and said == [studio_voice.DECLINED]
    # With no way to ask (no modal runner) the answer is No, never a silent yes.
    assert not studio_voice.allowed(
        None, None, said.append, FieldPlan(), "filter_method", FieldChoice(SET, STUDIO_VOICE)
    )


# -- output formats and bitrate -----------------------------------------------------------


@pytest.mark.parametrize(
    ("words", "sent", "ending"),
    [
        ("MP3", {"format": "mp3"}, ".mp3"),
        ("AAC, in an M4A file", {"format": "aac"}, ".m4a"),
        (
            "AAC, in an MP4 file (sound only, not a video)",
            {"format": "aac", "ending": "mp4"},
            ".mp4",
        ),
        ("Opus", {"format": "opus"}, ".opus"),
        ("FLAC", {"format": "flac"}, ".flac"),
        ("WAV, 16-bit", {"format": "wav"}, ".wav"),
        ("WAV, 24-bit", {"format": "wav-24bit"}, ".wav"),
    ],
)
def test_each_format_reaches_the_request_and_its_file_is_saved(
    env, words: str, sent: dict[str, str], ending: str
) -> None:
    host, fake = env["host"], env["fake"]
    host.main = lambda dialog: _pick(dialog._format, words)
    host.process_with_auphonic()
    (body,) = _bodies(fake)
    assert body["output_files"] == [sent]  # no bitrate: the format's default
    saved = [path for path in host.dest.rglob("*") if path.is_file()]
    assert [path.suffix for path in saved] == [ending]
    assert f"saved as {words} instead of the preset's outputs" in host.confirmations[0]


def test_the_presets_own_outputs_send_no_output_files(env) -> None:
    host, fake = env["host"], env["fake"]
    host.main = lambda dialog: _pick(dialog._format, "Use the preset's outputs")
    host.process_with_auphonic()
    assert "output_files" not in _bodies(fake)[0]
    assert "saved in the formats the preset chooses" in host.confirmations[0]


def test_a_chosen_bitrate_reaches_the_request_and_is_remembered(env) -> None:
    host, fake = env["host"], env["fake"]

    def choose(dialog: dialogs.AuphonicDialog) -> None:
        _pick(dialog._format, "MP3")
        _pick(dialog._bitrate, "96 kbps")

    host.main = choose
    host.process_with_auphonic()
    assert _bodies(fake)[0]["output_files"] == [{"format": "mp3", "bitrate": "96"}]
    assert "saved as MP3 at 96 kbps" in host.confirmations[0]
    assert (host._settings.auphonic_format, host._settings.auphonic_bitrate) == ("mp3", "96")
    # Next time the window opens with the same two choices.
    again = host._auphonic_initial()
    assert (again.output_format, again.bitrate) == ("mp3", "96")


def test_the_format_default_sends_no_bitrate_even_after_one_was_remembered(env) -> None:
    host, fake = env["host"], env["fake"]
    host._settings.auphonic_format, host._settings.auphonic_bitrate = "mp3", "128"

    def choose(dialog: dialogs.AuphonicDialog) -> None:
        assert dialog._bitrate.GetStringSelection() == "128 kbps"  # as remembered
        _pick(dialog._bitrate, "Use the format's default")

    host.main = choose
    host.process_with_auphonic()
    assert _bodies(fake)[0]["output_files"] == [{"format": "mp3"}]
    assert host._settings.auphonic_bitrate == ""


def test_a_remembered_bitrate_the_format_does_not_offer_is_dropped(env) -> None:
    host, fake = env["host"], env["fake"]
    host._settings.auphonic_format, host._settings.auphonic_bitrate = "wav", "128"
    assert host._auphonic_initial().bitrate == ""
    host.process_with_auphonic()
    assert _bodies(fake)[0]["output_files"] == [{"format": "wav"}]
    assert host.problems == [""]


def _window(wx_app: Any, tmp_path: Path, **initial: Any) -> dialogs.AuphonicDialog:
    return dialogs.AuphonicDialog(
        None,
        [tmp_path / "a.wav"],
        skipped=0,
        initial=AuphonicChoices(**initial),
        token="",
        check=lambda _t, _deliver: None,
        announce=lambda _t: None,
    )


def test_the_bitrate_list_follows_the_format_and_is_off_where_there_is_none(wx_app, tmp_path):
    dialog = _window(wx_app, tmp_path)
    try:
        assert not dialog._bitrate.IsEnabled()  # the preset's own outputs
        assert dialog.choices().bitrate == ""
        _pick(dialog._format, "MP3")
        assert dialog._bitrate.IsEnabled()
        assert dialog._bitrate.GetStrings()[0] == "Use the format's default"
        assert dialog._bitrate.GetSelection() == 0
        _pick(dialog._bitrate, "128 kbps")
        _pick(dialog._format, "Opus")  # Opus offers 128 too: the choice is kept
        assert dialog._bitrate.GetStringSelection() == "128 kbps"
        assert dialog.choices().bitrate == "128"
        _pick(dialog._format, "MP3")
        _pick(dialog._bitrate, "320 kbps")
        _pick(dialog._format, "Opus")  # Opus has no 320: back to the format's default
        assert dialog._bitrate.GetSelection() == 0 and dialog.choices().bitrate == ""
        for words in ("WAV, 16-bit", "WAV, 24-bit", "FLAC"):
            _pick(dialog._format, words)
            assert not dialog._bitrate.IsEnabled(), words
            assert dialog.choices().bitrate == ""
    finally:
        dialog.Destroy()


def test_changing_the_format_announces_nothing(wx_app, tmp_path) -> None:
    said: list[str] = []
    dialog = dialogs.AuphonicDialog(
        None,
        [tmp_path / "a.wav"],
        skipped=0,
        initial=AuphonicChoices(),
        token="",
        check=lambda _t, _deliver: None,
        announce=said.append,
    )
    try:
        _pick(dialog._format, "MP3")
        _pick(dialog._bitrate, "96 kbps")
        _pick(dialog._format, "WAV, 24-bit")
        assert said == []  # the reader says each list's value on focus (GATE-13)
    finally:
        dialog.Destroy()


def test_each_output_label_comes_immediately_before_its_list(wx_app, tmp_path) -> None:
    dialog = _window(wx_app, tmp_path)
    try:
        order = list(dialog.GetChildren())
        for control, label in (
            (dialog._format, "Output &format:"),
            (dialog._bitrate, "Output &bitrate:"),
        ):
            before = order[order.index(control) - 1]
            assert isinstance(before, wx.StaticText) and before.GetLabel() == label
            assert control.GetHelpText().strip()
        assert order.index(dialog._bitrate) == order.index(dialog._format) + 2  # Tab order
        assert "sends no bitrate" in dialog._bitrate.GetHelpText()
    finally:
        dialog.Destroy()


def test_no_access_key_is_claimed_twice_in_process_with_auphonic(wx_app, tmp_path) -> None:
    dialog = _window(wx_app, tmp_path, mode=MULTITRACK)
    try:
        keys: list[str] = []
        for child in dialog.GetChildren():
            label = child.GetLabel() if hasattr(child, "GetLabel") else ""
            if isinstance(child, (wx.StaticText, wx.Button, wx.CheckBox, wx.RadioBox)):
                spot = label.replace("&&", "").find("&")
                if spot >= 0:
                    keys.append(label.replace("&&", "")[spot + 1].lower())
        assert "b" in keys and "f" in keys
        assert len(keys) == len(set(keys)), sorted(keys)
    finally:
        dialog.Destroy()


# -- unchanged guards ---------------------------------------------------------------------


def test_safe_mode_and_the_beta_switch_still_decline(env) -> None:
    host, fake = env["host"], env["fake"]
    host.fields = [("compressor", SET, "hard")]
    host._safe_mode = True
    host.process_with_auphonic()
    host._safe_mode = False
    host._settings.auphonic_beta = False
    host.process_with_auphonic()
    assert fake.requests == [] and host.titles == []


def test_saying_no_at_the_confirmation_sends_nothing(env) -> None:
    host, fake = env["host"], env["fake"]
    host.send = False
    host.fields = [("compressor", SET, "hard")]
    host.main = lambda dialog: _pick(dialog._format, "WAV, 24-bit")
    host.process_with_auphonic()
    assert [r for r in fake.requests if r.method != "GET"] == []
    assert host.said[-1] == "Nothing was sent to Auphonic."
