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
