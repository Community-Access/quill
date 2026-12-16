"""QUILL Lite's spelling and document language (#4467).

Before this QUILL Lite had no spell-check language, so the shared fallback in
``docx_open.rich_export_language`` was always en_US and every new rich Word
file it wrote said it was US English. These tests go through the Preferences
control, the app's own re-apply, and a real Word save, and read ``w:lang`` out
of the file that lands on disk.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import wx

pytest.importorskip("docx")


def _languages(path: Path) -> set[str]:
    """Every ``w:lang`` value in the document and its styles."""
    with zipfile.ZipFile(path) as archive:
        xml = "".join(
            archive.read(name).decode("utf-8")
            for name in ("word/document.xml", "word/styles.xml")
            if name in archive.namelist()
        )
    return set(re.findall(r'<w:lang\b[^>]*\bw:val="([^"]+)"', xml))


@pytest.fixture
def french_offered(monkeypatch: pytest.MonkeyPatch) -> None:
    """English installed, French downloadable, and the checker's language restored after."""
    from quill.core import spellcheck

    monkeypatch.setattr(spellcheck, "_ACTIVE_LANGUAGE", spellcheck.active_language())
    monkeypatch.setattr(spellcheck, "installed_languages", lambda: ["en_US"])
    monkeypatch.setattr(spellcheck, "installable_languages", lambda: ["fr_FR"])


def _preferences(settings: Any) -> tuple[Any, Any]:
    from quill.apps.lite_spell_language import SpellLanguagePrefs

    dialog = wx.Dialog(None, title="Preferences")
    return dialog, SpellLanguagePrefs(dialog, wx.BoxSizer(wx.VERTICAL), settings)


def test_french_in_preferences_makes_a_new_word_file_french(
    wx_app, lite_window, french_offered, tmp_path: Path
) -> None:
    from quill.apps.lite import QuillLiteApp
    from quill.core import spellcheck

    win = lite_window("Bonjour tout le monde")
    settings = win.app.settings
    dialog, prefs = _preferences(settings)
    try:
        labels = [prefs.choice.GetString(i) for i in range(prefs.choice.GetCount())]
        assert labels == ["English (United States) - active", "French (France) - download"]
        prefs.choice.SetSelection(1)
        assert prefs.apply() is True
    finally:
        dialog.Destroy()
    assert settings.spellcheck_language == "fr_FR"

    # The app's own re-apply after Preferences, on a stand-in with no windows.
    app = SimpleNamespace(settings=settings, voice=SimpleNamespace(throttle_ms=0), frames=[])
    QuillLiteApp.reapply_settings(app)  # type: ignore[arg-type]
    assert spellcheck.active_language() == "fr_FR"

    target = tmp_path / "lettre.docx"
    win._write_word(target)
    assert _languages(target) == {"fr-FR"}


def test_an_unchanged_choice_reports_no_change(wx_app, french_offered) -> None:
    from quill.core.lite.settings import Settings

    settings = Settings()
    dialog, prefs = _preferences(settings)
    try:
        assert prefs.choice.GetSelection() == 0
        assert prefs.apply() is False
    finally:
        dialog.Destroy()
    assert settings.spellcheck_language == "en_US"


def test_the_label_has_an_access_key_and_the_choice_has_f1_help(wx_app, french_offered) -> None:
    from quill.apps.lite_spell_language import HELP, LABEL
    from quill.core.lite.settings import Settings
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # what the app does at activation; without it help is dropped
    assert LABEL.count("&") == 1
    dialog, prefs = _preferences(Settings())
    try:
        assert prefs.label.GetLabel() == LABEL
        assert prefs.choice.GetHelpText() == HELP
    finally:
        dialog.Destroy()


def test_choosing_a_language_to_download_offers_it_through_quills_flow(
    lite_window, french_offered, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.apps.lite_preferences import PreferencesResult

    calls: list[tuple[str, Any]] = []

    def _download(_wx: Any, host: Any, lang: str, *, on_done: Any = None, save: Any = None) -> None:
        calls.append((lang, save))
        assert host.settings is win.app.settings
        assert host.frame is win

    monkeypatch.setattr("quill.ui.spell_language._download_then_apply", _download)
    win = lite_window("hello")

    def _choose_french(*_args: Any, **_kwargs: Any) -> PreferencesResult:
        win.app.settings.spellcheck_language = "fr_FR"
        return PreferencesResult(True, False)

    monkeypatch.setattr("quill.apps.lite_window_view.edit_preferences", _choose_french)
    win.cmd_preferences()
    assert calls == [("fr_FR", win.app.save_settings)]
    assert win.announcements[-1] == "Preferences saved"


def test_an_installed_or_unchanged_language_offers_no_download(
    lite_window, lite_dialogs, french_offered, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.apps.lite_preferences import PreferencesResult

    calls: list[str] = []
    monkeypatch.setattr(
        "quill.ui.spell_language._download_then_apply",
        lambda _wx, _host, lang, **_kwargs: calls.append(lang),
    )
    win = lite_window("hello")
    lite_dialogs.answer("edit_preferences", PreferencesResult(True, False))
    win.cmd_preferences()
    assert calls == []


def test_startup_applies_the_saved_language(french_offered) -> None:
    from quill.apps.lite_spell_language import apply_spell_language
    from quill.core import spellcheck
    from quill.core.lite.settings import Settings

    apply_spell_language(Settings(spellcheck_language="es_ES"))
    assert spellcheck.active_language() == "es_ES"
    apply_spell_language(Settings(spellcheck_language="  "))
    assert spellcheck.active_language() == "en_US"


@pytest.fixture
def headless_choice(monkeypatch: pytest.MonkeyPatch) -> Any:
    """Only the native static label and choice are stand-ins. Run the control's own code."""
    from unittest.mock import Mock

    from quill.apps import lite_spell_language as ui

    class Choice:
        def __init__(self, _parent: object, choices: list[str]) -> None:
            self.labels = choices

        def SetName(self, value: str) -> None:
            self.name = value

        def SetHelpText(self, value: str) -> None:
            self.help = value

        def SetSelection(self, value: int) -> None:
            self.index = value

        def GetSelection(self) -> int:
            return self.index

    controls = SimpleNamespace(StaticText=Mock(), Choice=Choice, LEFT=1, RIGHT=2, TOP=4, EXPAND=8)
    monkeypatch.setattr(ui, "wx", controls)

    def make(settings: Any) -> Any:
        parent, layout = object(), Mock()
        prefs = ui.SpellLanguagePrefs(parent, layout, settings)
        controls.StaticText.assert_called_with(parent, label="Spelling and document &language:")
        assert [call.args[0] for call in layout.Add.call_args_list] == [prefs.label, prefs.choice]
        assert prefs.choice.name == "Spelling and document language"
        assert "new Word files" in prefs.choice.help
        assert "English" in prefs.choice.help
        return prefs

    return make


def test_lite_preferences_decline_persists_language_and_tags_the_word_file(
    lite_window, french_offered, headless_choice, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.apps import lite_spell_language as ui
    from quill.apps.lite import QuillLiteApp
    from quill.apps.lite_preferences import PreferencesResult
    from quill.core import spellcheck
    from quill.core.lite.settings import load, save
    from tests.docx_checks import assert_accessible_docx

    win = lite_window("Bonjour tout le monde")
    settings = win.app.settings
    prefs = headless_choice(settings)
    assert prefs.choice.labels == ["English (United States) - active", "French (France) - download"]
    prefs.choice.SetSelection(1)
    path = tmp_path / "lite.json"
    app = SimpleNamespace(settings=settings, voice=SimpleNamespace(throttle_ms=0), frames=[])
    monkeypatch.setattr(win.app, "reapply_settings", lambda: QuillLiteApp.reapply_settings(app))
    monkeypatch.setattr(win.app, "save_settings", lambda: save(settings, path))
    monkeypatch.setattr(
        "quill.apps.lite_window_view.edit_preferences",
        lambda *_args, **_kw: PreferencesResult(prefs.apply(), True),
    )
    monkeypatch.setattr(ui, "wx", wx)
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    prompts: list[str] = []

    def decline(message: str, _title: str, style: int, parent: object) -> int:
        assert parent is win and style & wx.NO_DEFAULT
        prompts.append(message)
        return wx.NO

    monkeypatch.setattr(ui, "show_message_box", decline)
    monkeypatch.setattr(
        spellcheck, "install_language", lambda *_a, **_kw: pytest.fail("no consent")
    )
    win.cmd_preferences()
    assert win.app.rebuilt_menus == 1
    assert len(prompts) == 1 and "French (France)" in prompts[0]
    assert load(path).spellcheck_language == "fr_FR" == spellcheck.active_language()
    target = tmp_path / "lettre.docx"
    win._write_word(target)
    assert_accessible_docx(target, language="fr-FR")
    assert _languages(target) == {"fr-FR"}
    win._word_language = "de-DE"
    copy = tmp_path / "brief.docx"
    win._write_word(copy)
    assert _languages(copy) == {"de-DE"}
    # Saving over an existing Word file preserves that target's own properties.
    win._write_word(target)
    assert _languages(target) == {"fr-FR"}


def test_missing_or_unselected_language_never_substitutes_the_first_row(
    headless_choice, french_offered
) -> None:
    from quill.core.lite.settings import Settings

    settings = Settings(spellcheck_language="fr_FR")
    prefs = headless_choice(settings)
    assert prefs.choice.labels[1].endswith("selected, download")
    assert prefs.choice.index == 1
    for value in (-1, 2):
        prefs.choice.SetSelection(value)
        assert not prefs.apply()
        assert settings.spellcheck_language == "fr_FR"
    settings.spellcheck_language = "es_ES"
    prefs = headless_choice(settings)
    assert prefs.choice.labels[0].endswith("dictionary unavailable")
    assert not prefs.apply()
    assert settings.spellcheck_language == "es_ES"
    for bad in ("  ", None):
        settings.spellcheck_language = bad
        assert settings.normalized().spellcheck_language == "en_US"


def test_preferences_cancel_never_saves_or_requests_a_dictionary(
    lite_window, lite_dialogs, french_offered, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.apps.lite_preferences import PreferencesResult

    win = lite_window("bonjour")
    monkeypatch.setattr(
        "quill.apps.lite_window_view.offer_dictionary_download",
        lambda *_args: pytest.fail("cancel cannot start a download"),
    )
    lite_dialogs.answer("edit_preferences", PreferencesResult(False, False))
    win.cmd_preferences()
    assert win.app.settings.spellcheck_language == "en_US"
    assert not win.app.reapplied and not win.app.saved_settings


def test_dictionary_safe_mode_makes_no_request(
    lite_window, french_offered, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.apps.lite_spell_language import offer_dictionary_download

    win = lite_window()
    win.app.settings.spellcheck_language = "fr_FR"
    seen: list[str] = []
    monkeypatch.setattr(win, "_announce", seen.append)
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    monkeypatch.setattr(
        "quill.apps.lite_spell_language.show_message_box",
        lambda *_args: pytest.fail("no offer in Safe Mode"),
    )
    offer_dictionary_download(win, "en_US")
    assert seen == ["Safe Mode blocks dictionary downloads."]
    assert win.app.settings.spellcheck_language == "fr_FR"


@pytest.mark.parametrize("ending", ["success", "superseded", "cancel", "error"])
def test_dictionary_result_is_applied_only_while_still_wanted(
    ending: str,
    french_offered,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import Mock

    from quill.core import spellcheck
    from quill.ui import spell_language as ui

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    gui = SimpleNamespace(
        ICON_QUESTION=1, YES_NO=2, NO_DEFAULT=4, YES=8, CallAfter=lambda fn, *a: fn(*a)
    )
    host = Mock()
    host.settings.spellcheck_language = "fr_FR"
    host._show_message_box.return_value = gui.YES
    progress, save = Mock(), Mock()
    monkeypatch.setattr("quill.ui.ai_transcribe_dialog.AIProgressDialog", progress)
    monkeypatch.setattr(
        ui,
        "threading",
        SimpleNamespace(
            Event=ui.threading.Event, Thread=lambda target, daemon: SimpleNamespace(start=target)
        ),
    )

    def install(tag: str, report: Any, *, should_cancel: Any) -> None:
        assert tag == "fr_FR" and not should_cancel()
        report(0.45, "Dictionary")
        report(0.45, "Dictionary")
        if ending == "superseded":
            host.settings.spellcheck_language = "es_ES"
        if ending == "cancel":
            progress.call_args.kwargs["on_cancel"]()
            assert should_cancel()
        if ending == "error":
            raise OSError("checksum mismatch")

    monkeypatch.setattr(spellcheck, "install_language", install)
    ui._download_then_apply(gui, host, "fr_FR", save=save)
    progress.return_value.set_progress.assert_called_once_with(45, "Dictionary 45%")
    progress.return_value.close.assert_called_once_with()
    assert save.call_count == int(ending == "success")
    assert host.settings.spellcheck_language == ("es_ES" if ending == "superseded" else "fr_FR")
    expected = {
        "success": "language set to French",
        "superseded": "newer language choice",
        "cancel": "cancelled",
        "error": "checksum mismatch",
    }
    assert expected[ending] in host._announce.call_args.args[0]


def test_lite_uia_fixture_exercises_preferences_without_downloads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    from quill.core import spellcheck
    from quill.ui.spell_language import language_entries
    from tests.uia import conftest as uia
    from tests.uia.lite_recording_host import run, synthetic_languages

    # A recording-only test must not touch the real corpus or leave a
    # diagnostic trace. Reject an accidental start on a non-test profile.
    monkeypatch.setattr(uia, "_corpus_sample_path", lambda: pytest.fail("unexpected corpus"))
    profile = tmp_path / "profile"
    uia._seed_profile(profile, recording_test=True)
    settings = json.loads((profile / "settings.json").read_text(encoding="utf-8"))
    assert not settings["announcement_trace_enabled"]
    assert not (profile / "audio-studio-recent-audiobooks.json").exists()
    monkeypatch.setenv("QUILL_UIA_TESTS", "1")
    monkeypatch.setenv("QUILL_DEV_BUILD", "1")
    monkeypatch.setenv("QUILL_DATA_DIR", str(profile))
    with pytest.raises(SystemExit, match="isolated UIA profile"):
        run()
    downloader = spellcheck.install_language
    with synthetic_languages():
        assert language_entries() == [("en_US", False), ("fr_FR", True)]
        with pytest.raises(AssertionError, match="dictionary"):
            spellcheck.install_language("fr_FR")
    assert spellcheck.install_language is downloader
