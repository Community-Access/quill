"""#2200 PR 5 through the real windows: fields one by one, multitrack presets, Save as Preset.

Windows are built in memory and never shown modally; ``show_modal`` is a
stand-in that scripts a window and answers OK or Cancel. Auphonic is never
contacted: reads and saves are injected, or run against the shared fake
(tests/unit/core/auphonic_fake.py). No network, no token, no upload.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import wx

from quill.core.publish import auphonic_preset_model as model
from quill.core.publish.auphonic import Preset
from quill.core.publish.auphonic_fields import OFF, SET, USE_PRESET, FieldChoice, FieldPlan
from quill.core.publish.auphonic_plan import (
    CUSTOM,
    FIELDS,
    MULTITRACK,
    QUICK_CLEANUP,
    AuphonicChoices,
)
from quill.core.publish.auphonic_tracks import (
    MasterSettings,
    MultitrackPlan,
    TrackPlan,
    TrackSettings,
)
from quill.ui import converter_auphonic_consent_dialog as consent_ui
from quill.ui import converter_auphonic_dialog as dialogs
from quill.ui import converter_auphonic_presets_dialog as ui
from tests.unit.core.auphonic_fake import FakeAuphonic, auphonic_fake  # noqa: F401, F811


@pytest.fixture()
def wx_app(wx_session_app):
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)
    return wx_session_app


class _Host:
    def __init__(self) -> None:
        self.said: list[str] = []
        self.refused: list[str] = []
        self.titles: list[str] = []
        self.script: dict[str, Callable[[wx.Dialog], int]] = {}

    def show_modal(self, dialog: wx.Dialog, title: str) -> int:
        self.titles.append(title)
        return self.script.get(title, lambda _d: wx.ID_CANCEL)(dialog)


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 8)
        out.append(path)
    return out


def _hub(wx_app, tmp_path: Path, choices: AuphonicChoices | None = None, **kwargs: Any):
    host = _Host()
    files = _files(tmp_path, "host.wav", "guest.wav")
    args: dict[str, Any] = {
        "choices": choices or AuphonicChoices(preset_uuid="P1", preset_label="Speech"),
        "files": files,
        "token": "tok",
        "account": "fake-user",
        "announce": host.said.append,
        "refuse": host.refused.append,
        "show_modal": host.show_modal,
    }
    args.update(kwargs)
    return ui.AuphonicPresetsDialog(None, **args), host


def _select(dialog: ui.AuphonicPresetsDialog, key: str) -> None:
    dialog._list.SetSelection(dialog._keys.index(key))
    dialog._show_field()


def _set(dialog: ui.AuphonicPresetsDialog, key: str, source: str, value_index: int = 0) -> None:
    _select(dialog, key)
    dialog._source.SetSelection(dialog._source_keys.index(source))
    dialog._value.SetSelection(value_index)
    dialog._source_changed()


# -- the fields --------------------------------------------------------------------------------


def test_every_field_starts_as_the_presets_and_the_value_box_is_off(wx_app, tmp_path) -> None:
    dialog, _host = _hub(wx_app, tmp_path)
    try:
        assert len(dialog._list.GetStrings()) == 13
        assert all("the preset's own setting" in s for s in dialog._list.GetStrings())
        assert not dialog._value.IsEnabled()
        assert dialog.choices().processing == "preset" and dialog.choices().fields.is_default
    finally:
        dialog.Destroy()


def test_setting_one_field_changes_only_it_and_switches_processing(wx_app, tmp_path) -> None:
    dialog, _host = _hub(wx_app, tmp_path)
    try:
        _set(dialog, "loudness", SET, 2)  # the third loudness target, -18
        got = dialog.choices()
        assert got.processing == FIELDS
        assert got.fields.choice("loudness") == FieldChoice(SET, -18)
        assert got.fields.choice("leveler").source == USE_PRESET
        assert dialog._value.IsEnabled()
        assert "Quieter podcast, -18 LUFS, set by you" in dialog._list.GetString(1)
        assert dialog._list.GetString(0).startswith("Even out the levels: the preset's own")
    finally:
        dialog.Destroy()


def test_a_field_with_no_off_never_offers_off(wx_app, tmp_path) -> None:
    dialog, _host = _hub(wx_app, tmp_path)
    try:
        _select(dialog, "max_peak")
        assert dialog._source.GetCount() == 2
        _select(dialog, "leveler")
        assert dialog._source.GetCount() == 3
        assert dialog._source.GetString(2) == "Turn it off"
    finally:
        dialog.Destroy()


def test_turning_a_field_off_and_back_to_the_preset_clears_it(wx_app, tmp_path) -> None:
    dialog, _host = _hub(wx_app, tmp_path)
    try:
        _set(dialog, "filtering", OFF)
        assert dialog.choices().fields.choice("filtering") == FieldChoice(OFF)
        _set(dialog, "filtering", USE_PRESET)
        assert dialog.choices().fields.is_default
        assert dialog.choices().processing == "preset"
    finally:
        dialog.Destroy()


def test_ok_stays_open_and_says_why_while_the_fields_contradict_each_other(
    wx_app, tmp_path
) -> None:
    dialog, host = _hub(wx_app, tmp_path)
    try:
        _set(dialog, "noise", OFF)
        _set(dialog, "noise_method", SET, 1)

        class _Event:
            skipped = False

            def Skip(self) -> None:
                self.skipped = True

        event = _Event()
        dialog._on_ok(event)
        assert not event.skipped
        assert host.refused == ["A noise reduction method needs noise reduction on, not off."]
    finally:
        dialog.Destroy()


def test_the_window_has_no_checkboxes_and_every_control_has_a_name_and_help(
    wx_app, tmp_path
) -> None:
    dialog, _host = _hub(wx_app, tmp_path)
    try:
        for child in dialog.GetChildren():
            assert not isinstance(child, wx.CheckBox)
            if isinstance(child, wx.Button | wx.Choice | wx.ListBox | wx.TextCtrl):
                assert child.GetHelpText(), child.GetName()
    finally:
        dialog.Destroy()


# -- Read Preset Settings ----------------------------------------------------------------------


def test_reading_the_preset_makes_the_words_say_what_each_choice_replaces(wx_app, tmp_path) -> None:
    asked: list[tuple[str, str]] = []

    def read(token: str, uuid: str, deliver: Callable[[Any, str], None]) -> None:
        asked.append((token, uuid))
        deliver(
            {"preset_name": "Speech", "algorithms": {"loudnesstarget": -16, "leveler": True}}, ""
        )

    dialog, host = _hub(wx_app, tmp_path, read=read)
    try:
        _set(dialog, "loudness", SET, 3)  # -19
        dialog.read_preset()
        assert asked == [("tok", "P1")]
        assert "replacing the preset's -16 LUFS" in dialog._list.GetString(1)
        assert dialog._list.GetString(0) == "Even out the levels: the preset's own setting (on)."
        assert host.said[0] == "Reading the preset's settings."
        assert "single-track preset" in host.said[-1]
    finally:
        dialog.Destroy()


def test_the_default_preset_cannot_be_read_and_says_so(wx_app, tmp_path) -> None:
    dialog, host = _hub(wx_app, tmp_path, choices=AuphonicChoices())
    try:
        assert not dialog._read_btn.IsEnabled()
        dialog.read_preset()
        assert "Choose one of your presets" in host.refused[0]
    finally:
        dialog.Destroy()


def test_a_failed_read_is_said_and_changes_nothing(wx_app, tmp_path) -> None:
    dialog, host = _hub(wx_app, tmp_path)
    try:
        dialog.preset_read(None, "Could not reach Auphonic.")
        assert host.refused == ["The preset could not be read: Could not reach Auphonic."]
        assert all("not read yet" in s for s in dialog._list.GetStrings())
    finally:
        dialog.Destroy()


# -- Apply Multitrack Preset -------------------------------------------------------------------


def _multi_choices(*names: str) -> AuphonicChoices:
    plan = MultitrackPlan(tuple(TrackPlan(n) for n in names), MasterSettings(sync_tracks=True))
    return AuphonicChoices(
        mode=MULTITRACK, title="Panel", preset_uuid="P1", preset_label="Interview", tracks=plan
    )


def _saved_preset() -> dict[str, Any]:
    plan = MultitrackPlan(
        (
            TrackPlan("host", TrackSettings(role="foreground", gain=3)),
            TrackPlan("guest", TrackSettings(role="foreground")),
        ),
        MasterSettings(loudness_target=-16, normalize=True),
    )
    return model.to_body(model.from_plan("Interview", plan))


def test_apply_is_off_until_a_multitrack_preset_has_been_read(wx_app, tmp_path) -> None:
    dialog, _host = _hub(wx_app, tmp_path, choices=_multi_choices("host", "guest"))
    try:
        assert not dialog._apply_btn.IsEnabled()
        dialog.preset_read(_saved_preset(), "")
        assert dialog._apply_btn.IsEnabled()
        dialog.preset_read({"preset_name": "Solo", "algorithms": {}}, "")
        assert not dialog._apply_btn.IsEnabled()
    finally:
        dialog.Destroy()


def test_applying_previews_the_name_match_and_applies_only_on_yes(
    wx_app, tmp_path, monkeypatch
) -> None:
    shown: list[str] = []

    def box(text: str, _title: str, _style: int, _parent: Any) -> int:
        shown.append(text)
        return wx.NO if len(shown) == 1 else wx.YES

    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", box)
    dialog, host = _hub(wx_app, tmp_path, choices=_multi_choices("host", "guest 2"))
    try:
        dialog.preset_read(_saved_preset(), "")
        dialog.apply_multitrack()  # No
        assert "guest 2 has no saved settings in this preset" in shown[0]
        assert "a renamed track could be the reason" in shown[0]
        assert host.said[-1] == "The preset was not applied."
        assert dialog.choices().tracks.tracks[0].settings == TrackSettings()  # untouched
        dialog.apply_multitrack()  # Yes
        tracks = dialog.choices().tracks.tracks
        assert tracks[0].settings.role == "foreground" and tracks[0].settings.gain == 3
        assert tracks[1].settings == TrackSettings()  # the renamed one keeps what it had
        assert dialog.choices().tracks.master.loudness_target == -16
        assert host.said[-1] == "Applied the preset to 1 of 2 tracks. 1 kept their own settings."
    finally:
        dialog.Destroy()


def test_applying_clears_field_choices_that_cannot_go_with_track_settings(
    wx_app, tmp_path, monkeypatch
) -> None:
    shown: list[str] = []
    monkeypatch.setattr(
        "quill.ui.dialog_contract.show_message_box",
        lambda text, *_a: shown.append(text) or wx.YES,
    )
    dialog, _host = _hub(wx_app, tmp_path, choices=_multi_choices("host", "guest"))
    try:
        dialog.preset_read(_saved_preset(), "")
        _set(dialog, "loudness", SET, 0)
        dialog.apply_multitrack()
        assert "so those would be cleared" in shown[0]
        assert dialog.choices().fields.is_default
        assert dialog.choices().processing == "preset"
    finally:
        dialog.Destroy()


# -- Save as Preset ----------------------------------------------------------------------------


def _script_save(host: _Host, *, name: str, updating: bool, agree: bool) -> None:
    def name_window(dialog: wx.Dialog) -> int:
        dialog._name.SetValue(name)  # type: ignore[attr-defined]
        if updating:
            dialog._kind.SetSelection(1)  # type: ignore[attr-defined]
        return wx.ID_OK

    host.script[ui.SAVE_TITLE] = name_window
    host.script[ui.SAVE_CONSENT_TITLE] = lambda _d: wx.ID_OK if agree else wx.ID_CANCEL


def test_declining_the_consent_saves_nothing(wx_app, tmp_path) -> None:
    sent: list[Any] = []
    dialog, host = _hub(
        wx_app,
        tmp_path,
        choices=AuphonicChoices(processing=QUICK_CLEANUP, output_format="mp3"),
        save=lambda token, request, deliver: sent.append(request),
    )
    try:
        _script_save(host, name="Mine", updating=False, agree=False)
        dialog.save_preset()
        assert sent == []
        assert host.said == ["Nothing was saved to Auphonic."]
        assert host.titles == [ui.SAVE_TITLE, ui.SAVE_CONSENT_TITLE]
    finally:
        dialog.Destroy()


def test_the_consent_window_defaults_to_cancel_and_says_what_is_stored(wx_app, tmp_path) -> None:
    dialog = consent_ui.ConsentDialog(
        None,
        title=ui.SAVE_CONSENT_TITLE,
        text="body",
        ok_label="Save to Account",
        ok_help="h",
        cancel_help="c",
        name="t",
        body_help="b",
    )
    try:
        assert dialog.GetAffirmativeId() == wx.ID_OK
        default = dialog.FindWindow(wx.ID_CANCEL)
        assert default is not None and default.GetLabel() == "Cancel"
        assert dialog.FindWindow(wx.ID_OK).GetLabel() == "Save to Account"
        assert "&" not in dialog.FindWindow(wx.ID_OK).GetLabel()
    finally:
        dialog.Destroy()


def test_agreeing_creates_the_preset_and_says_where_to_find_it(wx_app, tmp_path) -> None:
    sent: list[Any] = []

    def save(token: str, request: Any, deliver: Callable[[Any, str], None]) -> None:
        sent.append((token, request))
        deliver(Preset("NEW1", request.name), "")

    dialog, host = _hub(
        wx_app,
        tmp_path,
        choices=AuphonicChoices(processing=QUICK_CLEANUP, output_format="mp3"),
        save=save,
    )
    try:
        _script_save(host, name=" Mine ", updating=False, agree=True)
        dialog.save_preset()
        ((token, request),) = sent
        assert token == "tok" and request.kind == "create" and request.name == "Mine"
        assert dialog.saved_preset() == Preset("NEW1", "Mine")
        assert "Saved the preset Mine to your Auphonic account" in host.said[-1]
        assert not dialog._busy
    finally:
        dialog.Destroy()


def test_updating_needs_the_preset_to_have_been_read(wx_app, tmp_path) -> None:
    dialog, host = _hub(wx_app, tmp_path, choices=AuphonicChoices(processing=CUSTOM))
    captured: list[consent_ui.SavePresetDialog] = []

    def name_window(window: wx.Dialog) -> int:
        captured.append(window)  # type: ignore[arg-type]
        assert window._kind.GetCount() == 1  # type: ignore[attr-defined]
        return wx.ID_CANCEL

    host.script[ui.SAVE_TITLE] = name_window
    try:
        dialog.save_preset()
        assert len(captured) == 1
    finally:
        dialog.Destroy()


def test_a_failed_save_is_said_and_nothing_is_remembered(wx_app, tmp_path) -> None:
    dialog, host = _hub(
        wx_app,
        tmp_path,
        choices=AuphonicChoices(processing=QUICK_CLEANUP),
        save=lambda _t, _r, deliver: deliver(None, "Preset name is taken."),
    )
    try:
        _script_save(host, name="Mine", updating=False, agree=True)
        dialog.save_preset()
        assert host.refused == ["The preset was not saved: Preset name is taken."]
        assert dialog.saved_preset() is None
    finally:
        dialog.Destroy()


def test_nothing_chosen_is_refused_before_any_consent(wx_app, tmp_path) -> None:
    dialog, host = _hub(wx_app, tmp_path, choices=AuphonicChoices())
    try:
        _script_save(host, name="Empty", updating=False, agree=True)
        dialog.save_preset()
        assert "nothing to save" in host.refused[0]
        assert host.titles == [ui.SAVE_TITLE]  # never reached the consent
    finally:
        dialog.Destroy()


def test_save_to_the_fake_account_with_the_real_actions(
    wx_app,
    tmp_path,
    monkeypatch,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    from tests.wx_session import patch_call_after

    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))

    class _Now:
        def __init__(self, target: Callable[[], None], **_k: Any) -> None:
            self._target = target

        def start(self) -> None:
            self._target()

    monkeypatch.setattr("quill.ui.converter_auphonic_actions.threading.Thread", _Now)
    dialog, host = _hub(wx_app, tmp_path, choices=AuphonicChoices(processing=QUICK_CLEANUP))
    dialog._save = ui.start_save_preset
    try:
        _script_save(host, name="Cleanup", updating=False, agree=True)
        dialog.save_preset()
        assert {r.method for r in auphonic_fake.requests} == {"POST"}  # a create, nothing else
        assert [name for _uuid, name in auphonic_fake.presets] == ["Cleanup"]
        assert auphonic_fake.deleted == []
    finally:
        dialog.Destroy()


# -- the audition hand-off ---------------------------------------------------------------------


def test_audition_hands_over_the_current_choices_and_the_chosen_file(wx_app, tmp_path) -> None:
    got: list[Any] = []
    dialog, _host = _hub(
        wx_app,
        tmp_path,
        audition=lambda parent, choices, files, token, account: got.append((
            parent,
            choices,
            files,
            token,
            account,
        )),
    )
    try:
        _set(dialog, "loudness", SET, 0)
        dialog._pick.SetSelection(1)
        dialog.run_audition()
        ((parent, choices, files, token, account),) = got
        assert parent is dialog and choices.processing == FIELDS
        assert [p.name for p in files] == ["guest.wav"]
        assert (token, account) == ("tok", "fake-user")
    finally:
        dialog.Destroy()


def test_a_multitrack_audition_uses_every_track_and_disables_the_file_choice(
    wx_app, tmp_path
) -> None:
    got: list[Any] = []
    dialog, _host = _hub(
        wx_app,
        tmp_path,
        choices=_multi_choices("host", "guest"),
        audition=lambda _p, _c, files, _t, _a: got.append(files),
    )
    try:
        assert not dialog._pick.IsEnabled()
        dialog.run_audition()
        assert [p.name for p in got[0]] == ["host.wav", "guest.wav"]
    finally:
        dialog.Destroy()


# -- inside Process with Auphonic --------------------------------------------------------------


def _main(wx_app, files: list[Path], **kwargs: Any) -> dialogs.AuphonicDialog:
    said: list[str] = []
    args: dict[str, Any] = {
        "skipped": 0,
        "initial": AuphonicChoices(preset_uuid="P1", preset_label="Speech"),
        "token": "tok",
        "check": lambda _t, _deliver: None,
        "announce": said.append,
    }
    args.update(kwargs)
    dialog = dialogs.AuphonicDialog(None, files, **args)
    dialog.said = said  # type: ignore[attr-defined]
    return dialog


def test_processing_offers_the_field_by_field_choice_and_reads_it_back(wx_app, tmp_path) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    dialog = _main(wx_app, files)
    try:
        assert dialog._processing.GetCount() == 4
        dialog._processing.SetSelection(3)
        assert dialog.choices().processing == FIELDS
    finally:
        dialog.Destroy()
    again = _main(wx_app, files, initial=AuphonicChoices(processing=FIELDS))
    try:
        assert again._processing.GetSelection() == 3
    finally:
        again.Destroy()


def test_the_presets_button_takes_the_answer_back_and_lists_a_saved_preset(
    wx_app, tmp_path, monkeypatch
) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    dialog = _main(wx_app, files)
    plan = FieldPlan().with_choice("loudness", FieldChoice(SET, -19))

    def fake_edit(_parent: Any, *, choices: AuphonicChoices, **kwargs: Any):
        assert kwargs["token"] == "tok" and kwargs["files"] == files
        from dataclasses import replace

        return replace(choices, processing=FIELDS, fields=plan), Preset("NEW", "Fresh")

    monkeypatch.setattr(ui, "edit_presets", fake_edit)
    try:
        dialog.edit_presets()
        got = dialog.choices()
        assert got.processing == FIELDS and got.fields == plan
        assert dialog._processing.GetSelection() == 3
        labels = [dialog._preset.GetString(i) for i in range(dialog._preset.GetCount())]
        assert "Fresh" in labels
        assert got.preset_uuid == "P1"  # the saved preset is offered, never silently chosen
    finally:
        dialog.Destroy()


def test_the_field_choices_are_for_this_submission_and_not_remembered() -> None:
    from quill.apps.converter_auphonic import ConverterAuphonicMixin
    from quill.core.converter_settings import ConverterSettings

    class _Window(ConverterAuphonicMixin):
        def __init__(self) -> None:
            self._settings = ConverterSettings()
            self.kept = 0

        def _remember(self) -> None:
            self.kept += 1

    window = _Window()
    window._remember_auphonic(AuphonicChoices(processing=FIELDS))
    assert window._settings.auphonic_processing == "preset"
    window._remember_auphonic(AuphonicChoices(processing=QUICK_CLEANUP))
    assert window._settings.auphonic_processing == QUICK_CLEANUP
