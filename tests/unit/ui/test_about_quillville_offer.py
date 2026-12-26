"""Help > About recommends QuillVille in every app, when it is not installed.

Owner decision 2026-12-25: nobody has to install QuillVille, but every app's
About offers it when this computer lacks it. One line, one **Get QuillVille**
button, nothing once it is installed, nothing in QuillVille's own About --
and one implementation (``quill.ui.about_notices.add_quillville_offer``) that
QUILL, QUILL Lite, QUILL Scan and every app shell reach.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from quill.core import quillville_offer as offer

# --------------------------------------------------------------------------- #
# The decision (wx-free)
# --------------------------------------------------------------------------- #


def _none() -> Path | None:
    return None


def _found() -> Path | None:
    return Path("C:/Program Files/QuillVille/QuillVille.exe")


def test_offered_when_quillville_is_not_installed():
    assert offer.should_offer("radio", find_launcher=_none)
    assert offer.should_offer("quill", find_launcher=_none)
    assert offer.should_offer("quilllite", find_launcher=_none)


def test_not_offered_once_quillville_is_installed():
    assert not offer.should_offer("radio", find_launcher=_found)


def test_quillville_never_recommends_itself():
    assert not offer.should_offer("quillville", find_launcher=_none)


def test_a_registry_that_will_not_answer_shows_no_offer():
    def broken() -> Path | None:
        raise OSError("registry unavailable")

    assert offer.quillville_installed(find_launcher=broken)
    assert not offer.should_offer("radio", find_launcher=broken)


def test_detection_is_the_family_launcher_lookup(monkeypatch):
    """No new probe: the runtime's own ``installed_launcher`` for QuillVille."""
    from quill.core import runtime_apps

    asked: list[str] = []

    def fake(app: Any) -> Path | None:
        asked.append(app.ref_id)
        return None

    monkeypatch.setattr(runtime_apps, "installed_launcher", fake)
    assert not offer.quillville_installed()
    assert asked == ["quillville"]


def test_the_page_opens_through_the_safe_url_gate_and_success_says_nothing():
    opened: list[str] = []
    said: list[str] = []
    assert offer.open_quillville_page(said.append, opener=lambda url: opened.append(url) or True)
    assert opened == [offer.QUILLVILLE_PAGE]
    assert said == []  # the browser taking focus is what the reader says (GATE-13)


def test_a_browser_that_does_not_open_speaks_the_address():
    said: list[str] = []
    assert not offer.open_quillville_page(said.append, opener=lambda _url: False)
    assert said and offer.QUILLVILLE_PAGE in said[0]


def test_a_browser_that_raises_speaks_the_address():
    def boom(_url: str) -> bool:
        raise OSError("no browser")

    said: list[str] = []
    assert not offer.open_quillville_page(said.append, opener=boom)
    assert offer.QUILLVILLE_PAGE in said[0]


def test_the_page_is_https_on_the_quill_site():
    from quill.core.safe_url import is_safe_external_url

    assert offer.QUILLVILLE_PAGE.startswith("https://quillforall.org/quillville/")
    assert is_safe_external_url(offer.QUILLVILLE_PAGE)


def test_the_button_has_one_access_key():
    assert offer.GET_BUTTON_LABEL.count("&") == 1
    assert "&G" in offer.GET_BUTTON_LABEL


# --------------------------------------------------------------------------- #
# The windows
# --------------------------------------------------------------------------- #


def _controls(window: Any) -> list[Any]:
    found: list[Any] = []
    for child in window.GetChildren():
        found.append(child)
        found.extend(_controls(child))
    return found


def _named(window: Any, name: str) -> Any | None:
    return next((c for c in _controls(window) if c.GetName() == name), None)


def _mnemonics(window: Any) -> list[str]:
    keys: list[str] = []
    for control in _controls(window):
        label = control.GetLabel() if hasattr(control, "GetLabel") else ""
        match = re.search(r"&([^&])", label or "")
        if match:
            keys.append(match.group(1).lower())
    return keys


def _press(button: Any) -> None:
    import wx

    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


@pytest.fixture
def not_installed(monkeypatch):
    monkeypatch.setattr(offer, "_find_launcher", _none)


@pytest.fixture
def installed(monkeypatch):
    monkeypatch.setattr(offer, "_find_launcher", _found)


@pytest.fixture
def browser(monkeypatch):
    import webbrowser

    opened: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda url, *a, **k: opened.append(url) or True)
    return opened


def _shared_about(app: str) -> dict[str, Any]:
    from quill.ui.about_notices import show_about_dialog
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # without one, SetHelpText stores nothing

    seen: dict[str, Any] = {}

    def show(dialog: Any, _title: str) -> int:
        seen["button"] = _named(dialog, "about_get_quillville")
        seen["line"] = _named(dialog, "about_quillville_line")
        seen["keys"] = _mnemonics(dialog)
        if seen["button"] is not None:
            seen["help"] = seen["button"].GetHelpText()
            _press(seen["button"])
        return 0

    show_about_dialog(
        None,
        app=app,
        app_name="Quill Radio",
        body="Quill Radio 3.0",
        announce=print,
        show_modal=show,
    )
    return seen


def test_shared_about_offers_quillville_and_opens_its_page(wx_session_app, not_installed, browser):
    seen = _shared_about("radio")
    assert seen["button"] is not None
    assert seen["line"].GetLabel() == offer.OFFER_LINE
    assert seen["help"]  # F1 answers on the button, inline at its construction
    assert browser == [offer.QUILLVILLE_PAGE]
    assert len(seen["keys"]) == len(set(seen["keys"])), seen["keys"]  # GATE-14


def test_shared_about_shows_nothing_extra_once_installed(wx_session_app, installed):
    seen = _shared_about("radio")
    assert seen["button"] is None and seen["line"] is None


def test_quillvilles_own_about_has_no_offer(wx_session_app, not_installed):
    seen = _shared_about("quillville")
    assert seen["button"] is None


def test_quill_about_offers_quillville(wx_session_app, not_installed, browser):
    import wx

    from quill.core.about_info import gather_about_info
    from quill.ui.info_pages import show_about_quill_native

    seen: dict[str, Any] = {}

    def show(dialog: Any, _title: str) -> int:
        seen["button"] = _named(dialog, "about_get_quillville")
        seen["keys"] = _mnemonics(dialog)
        _press(seen["button"])
        return wx.ID_OK

    show_about_quill_native(None, wx, gather_about_info(), lambda: None, show)
    assert seen["button"] is not None
    assert browser == [offer.QUILLVILLE_PAGE]
    assert len(seen["keys"]) == len(set(seen["keys"])), seen["keys"]


def test_quill_about_shows_nothing_extra_once_installed(wx_session_app, installed):
    import wx

    from quill.core.about_info import gather_about_info
    from quill.ui.info_pages import show_about_quill_native

    seen: dict[str, Any] = {}

    def show(dialog: Any, _title: str) -> int:
        seen["button"] = _named(dialog, "about_get_quillville")
        return wx.ID_OK

    show_about_quill_native(None, wx, gather_about_info(), lambda: None, show)
    assert seen["button"] is None


def test_quill_lite_about_makes_the_same_offer(wx_session_app, not_installed, browser, monkeypatch):
    from quill.apps import lite_dialogs

    seen: dict[str, Any] = {}

    def show(dialog: Any, _title: str) -> int:
        seen["button"] = _named(dialog, "about_get_quillville")
        seen["keys"] = _mnemonics(dialog)
        _press(seen["button"])
        return 0

    monkeypatch.setattr(lite_dialogs, "show_modal_dialog", show)
    lite_dialogs.show_text_window(None, "About QUILL Lite", "QUILL Lite", notices="quilllite")
    assert seen["button"] is not None
    assert browser == [offer.QUILLVILLE_PAGE]
    assert len(seen["keys"]) == len(set(seen["keys"])), seen["keys"]


def test_quill_lite_other_text_windows_make_no_offer(wx_session_app, not_installed, monkeypatch):
    from quill.apps import lite_dialogs

    seen: dict[str, Any] = {}

    def show(dialog: Any, _title: str) -> int:
        seen["button"] = _named(dialog, "about_get_quillville")
        return 0

    monkeypatch.setattr(lite_dialogs, "show_modal_dialog", show)
    lite_dialogs.show_text_window(None, "Keyboard Shortcuts", "Ctrl+S Save")
    assert seen["button"] is None


def test_quill_scan_about_makes_the_same_offer(wx_session_app, not_installed, browser, monkeypatch):
    from quill.apps import scan_about

    seen: dict[str, Any] = {}

    def show(dialog: Any, _title: str) -> int:
        seen["button"] = _named(dialog, "about_get_quillville")
        _press(seen["button"])
        return 0

    monkeypatch.setattr(scan_about, "show_modal_dialog", show)
    scan_about.show_about(None)
    assert seen["button"] is not None
    assert browser == [offer.QUILLVILLE_PAGE]


@pytest.mark.parametrize(
    ("module", "frame_class", "key", "name"),
    [
        ("quill.apps.quillgithub", "QuillGitHubFrame", "quillgithub", "Quill GitHub"),
        ("quill.apps.quillpress", "QuillPressFrame", "quillpress", "QuillPress"),
    ],
)
def test_workbench_abouts_use_the_family_about(monkeypatch, module, frame_class, key, name):
    """Quill GitHub and QuillPress had a message box, with no room for the offer."""
    import importlib

    from quill.ui import about_notices

    shown: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(
        about_notices, "show_app_about", lambda _host, body, **kw: shown.append((body, kw))
    )
    cls = getattr(importlib.import_module(module), frame_class)
    cls.show_about(object())
    assert shown and shown[0][1] == {"app": key, "app_name": name}
    assert "Version" in shown[0][0]
