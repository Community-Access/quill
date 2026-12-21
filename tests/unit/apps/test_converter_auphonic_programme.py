"""#2182 programme information and show-only-my-presets, through the real windows.

The windows are built in memory and never shown modally; the app-level handlers
(`_auphonic_initial`, `_remember_auphonic`) run on a stand-in host. No network.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import wx

from quill.apps.converter_auphonic import ConverterAuphonicMixin
from quill.core.converter_settings import ConverterSettings
from quill.core.publish.auphonic import Preset
from quill.core.publish.auphonic_plan import AuphonicChoices
from quill.core.publish.auphonic_programme import ProgrammeInfo
from quill.ui import converter_auphonic_dialog as dialogs
from quill.ui import converter_auphonic_options_dialog as options_ui
from tests.wx_session import shared_wx_app


@pytest.fixture()
def wx_app():
    app = shared_wx_app()
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)
    yield app
    app.Destroy()


def _tags(**kwargs: Any) -> Any:
    refused: list[str] = []
    args: dict[str, Any] = {
        "artist": "",
        "album": "",
        "cover": "",
        "chapters": None,
        "source_chapters": (),
        "single": True,
        "pick_cover": lambda _p: "",
        "refuse": refused.append,
    }
    args.update(kwargs)
    dialog = options_ui.AuphonicTagsDialog(None, **args)
    dialog.refused = refused
    return dialog


def test_the_metadata_window_reads_all_six_facts(wx_app) -> None:
    dialog = _tags(artist="Jeff", album="Season 2")
    try:
        dialog._short.SetValue("  About hands ")
        dialog._long.SetValue("Notes\nmore")
        dialog._episode.SetValue("12")
        dialog._website.SetValue("https://example.org")
        assert dialog.values()[:2] == ("Jeff", "Season 2")
        assert dialog.programme() == ProgrammeInfo(
            "  About hands ", "Notes\nmore", "12", "https://example.org"
        )
    finally:
        dialog.Destroy()


def test_ok_with_a_bad_website_stays_open_and_says_why(wx_app) -> None:
    dialog = _tags()
    try:
        dialog._website.SetValue("example.org")
        event = wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_OK)
        skipped: list[bool] = []
        event.Skip = lambda *_a, **_k: skipped.append(True)  # type: ignore[method-assign]
        dialog._on_ok(event)
        assert not skipped and "http://" in dialog.refused[0]
    finally:
        dialog.Destroy()


def test_every_control_in_the_window_has_help_and_a_distinct_access_key(wx_app) -> None:
    dialog = _tags()
    try:
        controls = (
            dialog._artist,
            dialog._album,
            dialog._short,
            dialog._long,
            dialog._episode,
            dialog._website,
        )
        assert all(c.GetHelpText() for c in controls)
        labels = [
            w.GetLabel()
            for w in dialog.GetChildren()
            if isinstance(w, (wx.StaticText, wx.Button, wx.CheckBox))
        ]
        keys = [label.split("&")[1][0].lower() for label in labels if "&" in label]
        assert len(keys) == len(set(keys)), keys
    finally:
        dialog.Destroy()


def test_each_label_comes_immediately_before_its_control(wx_app) -> None:
    dialog = _tags()
    try:
        order = [w for w in dialog.GetChildren() if isinstance(w, (wx.StaticText, wx.TextCtrl))]
        text_before = {
            ctl: order[i - 1].GetLabel()
            for i, ctl in enumerate(order)
            if isinstance(ctl, wx.TextCtrl) and i
        }
        assert text_before[dialog._short] == "&Short description:"
        assert text_before[dialog._long] == "Lo&ng description:"
        assert text_before[dialog._episode] == "&Episode number:"
        assert text_before[dialog._website] == "&Website:"
    finally:
        dialog.Destroy()


def test_the_main_window_keeps_programme_info_from_the_metadata_window(wx_app, tmp_path) -> None:
    def show(dialog: Any, _title: str) -> int:
        dialog._episode.SetValue("7")
        dialog._short.SetValue("Short")
        return wx.ID_OK

    dialog = dialogs.AuphonicDialog(
        None,
        [tmp_path / "a.wav"],
        skipped=0,
        initial=AuphonicChoices(),
        token="tok",
        check=lambda _t, _d: None,
        announce=lambda _text: None,
        show_modal=show,
    )
    try:
        dialog.edit_tags()
        assert dialog.choices().programme == ProgrammeInfo("Short", "", "7", "")
    finally:
        dialog.Destroy()


def test_programme_info_is_not_remembered_for_the_next_production() -> None:
    class _Window(ConverterAuphonicMixin):
        def __init__(self) -> None:
            self._settings = ConverterSettings()

        def _remember(self) -> None:
            pass

    window = _Window()
    window._remember_auphonic(
        AuphonicChoices(artist="Jeff", programme=ProgrammeInfo(episode="9"), only_mine=True)
    )
    again = window._auphonic_initial()
    assert again.programme == ProgrammeInfo() and again.artist == ""
    assert "9" not in repr(window._settings.to_json())


# -- show only my presets ------------------------------------------------------------


def _main(wx_app, tmp_path: Path, **kwargs: Any) -> dialogs.AuphonicDialog:
    said: list[str] = []
    args: dict[str, Any] = {
        "skipped": 0,
        "initial": AuphonicChoices(),
        "token": "tok",
        "check": lambda _t, _d: None,
        "announce": said.append,
    }
    args.update(kwargs)
    dialog = dialogs.AuphonicDialog(None, [tmp_path / "a.wav"], **args)
    dialog.said = said  # type: ignore[attr-defined]
    return dialog


def _labels(dialog: dialogs.AuphonicDialog) -> list[str]:
    return [dialog._preset.GetString(i) for i in range(dialog._preset.GetCount())]


PRESETS = [
    Preset("U1", "Mine", False),
    Preset("U2", "Auphonic Voice", True),
    Preset("U3", "Also mine", False),
]


def test_the_checkbox_filters_the_list_and_says_how_many_remain(wx_app, tmp_path) -> None:
    dialog = _main(wx_app, tmp_path)
    try:
        dialog.account_checked(PRESETS, type("I", (), {"username": "u", "credits": 1.0})(), "")
        assert len(_labels(dialog)) == 4
        dialog._only_mine.SetValue(True)
        dialog.refilter_presets()
        assert _labels(dialog) == [dialogs._DEFAULT_PRESET, "Mine", "Also mine"]
        assert dialog.said[-1] == "2 presets listed. 1 supplied preset hidden."
        assert dialog.choices().only_mine is True
        dialog._only_mine.SetValue(False)
        dialog.refilter_presets()
        assert len(_labels(dialog)) == 4
    finally:
        dialog.Destroy()


def test_a_chosen_supplied_preset_survives_the_filter(wx_app, tmp_path) -> None:
    dialog = _main(wx_app, tmp_path)
    try:
        dialog.account_checked(PRESETS, type("I", (), {"username": "u", "credits": 1.0})(), "")
        dialog._preset.SetSelection(2)  # Auphonic Voice
        dialog._only_mine.SetValue(True)
        dialog.refilter_presets()
        assert dialog.choices().preset_uuid == "U2"
        assert "Auphonic Voice" in _labels(dialog)
        assert "is shown because it is chosen" in dialog.said[-1]
    finally:
        dialog.Destroy()


def test_the_choice_is_remembered_between_runs() -> None:
    class _Window(ConverterAuphonicMixin):
        def __init__(self) -> None:
            self._settings = ConverterSettings()

        def _remember(self) -> None:
            pass

    window = _Window()
    assert window._auphonic_initial().only_mine is False
    window._remember_auphonic(replace(AuphonicChoices(), only_mine=True))
    assert window._settings.auphonic_only_mine is True
    assert window._auphonic_initial().only_mine is True


def test_the_checkbox_has_help_and_a_free_access_key(wx_app, tmp_path) -> None:
    dialog = _main(wx_app, tmp_path)
    try:
        assert dialog._only_mine.GetHelpText()
        assert dialog._only_mine.GetLabel() == "Show onl&y my presets"
        assert dialog._only_mine.GetValue() is False
    finally:
        dialog.Destroy()
